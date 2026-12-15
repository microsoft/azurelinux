# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.
"""Detect new NVIDIA driver and DOCA OFED releases for the GPU stack.

Reads the pinned versions from ``base/comps/kernel/kernel.spec``, looks for newer
releases, and prints ``key=value`` records for the calling workflow. A Markdown
description for a tracking pull request is written to ``--body-file``. The script
never modifies the repository; diagnostics go to stderr.
"""

from __future__ import annotations

import argparse
import http.client
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlunsplit

NVIDIA_TAGS_REPO = "NVIDIA/open-gpu-kernel-modules"
GITLAB_HOST = "gitlab.com"
GITLAB_BRANCH_PATH = "/api/v4/projects/nvidia%2Fpackages%2Fazure%2Fnvidia-driver/repository/branches/"
GITLAB_TREE_PATH = "/nvidia/packages/azure/nvidia-driver/-/tree/"
DOCA_HOST = "linux.mellanox.com"
DOCA_ROOT_PATH = "/public/repo/doca/"
HTTP_TIMEOUT_SECONDS = 30
HTTP_OK = 200

NVIDIA_VERSION_RE = re.compile(r"\d+\.\d+(?:\.\d+)?")
DOCA_VERSION_RE = re.compile(r"\d+\.\d+\.\d+")
BRANCH_RE = re.compile(r"bot/gpu-stack-[0-9a-z.-]+")
TITLE_RE = re.compile(r"[0-9A-Za-z .,()/:-]+")

Version = tuple[int, ...]


class ReleaseWatchError(RuntimeError):
    """Raised when current pins or upstream releases cannot be determined."""


@dataclass(frozen=True, slots=True)
class Pins:
    """Versions currently pinned in the kernel spec."""

    nvidia: str
    doca: str


@dataclass(frozen=True, slots=True)
class Update:
    """A newer release of one stack."""

    stack: str
    current: str
    new: str
    risk: str


def _log(message: str) -> None:
    """Print a diagnostic without contaminating machine-readable stdout."""
    print(message, file=sys.stderr)


def parse_version(value: str) -> Version:
    """Return a comparable version tuple."""
    return tuple(int(part) for part in value.split("."))


def read_pins(spec: Path) -> Pins:
    """Read the NVIDIA driver and DOCA versions pinned in ``kernel.spec``."""
    text = spec.read_text(encoding="utf-8")
    nvidia = re.search(r"^%define\s+nvidia_open_version\s+(\S+)\s*$", text, re.MULTILINE)
    bundle = re.search(r"^%define\s+ofa_bundle_dir\s+MLNX_OFED_SRC-(\d+\.\d+\.\d+)-\S+\s*$", text, re.MULTILINE)
    if nvidia is None or bundle is None:
        message = f"could not find nvidia_open_version and ofa_bundle_dir in {spec}"
        raise ReleaseWatchError(message)
    if not NVIDIA_VERSION_RE.fullmatch(nvidia.group(1)):
        message = f"unexpected nvidia_open_version {nvidia.group(1)!r}"
        raise ReleaseWatchError(message)
    return Pins(nvidia=nvidia.group(1), doca=bundle.group(1))


def _https_get(host: str, path: str) -> tuple[int, str]:
    """Return the status and body of an HTTPS GET to a fixed host."""
    connection = http.client.HTTPSConnection(host, timeout=HTTP_TIMEOUT_SECONDS)
    try:
        connection.request("GET", path, headers={"User-Agent": "azurelinux-gpu-stack-release-watch"})
        response = connection.getresponse()
        return response.status, response.read().decode("utf-8", errors="replace")
    except (OSError, http.client.HTTPException) as exc:
        message = f"GET {host}{path} failed: {exc}"
        raise ReleaseWatchError(message) from exc
    finally:
        connection.close()


def fetch_nvidia_tags() -> list[str]:
    """List release tags of the NVIDIA open GPU kernel modules repository."""
    command = ["gh", "api", "--paginate", f"repos/{NVIDIA_TAGS_REPO}/tags?per_page=100", "--jq", ".[].name"]
    try:
        result = subprocess.run(command, capture_output=True, text=True, check=True, timeout=120)
    except (OSError, subprocess.SubprocessError) as exc:
        message = f"could not list {NVIDIA_TAGS_REPO} tags: {exc}"
        raise ReleaseWatchError(message) from exc
    return [line for line in result.stdout.splitlines() if NVIDIA_VERSION_RE.fullmatch(line)]


def gitlab_branch_exists(major: int) -> bool:
    """Return whether NVIDIA's packaging repository has a branch for a driver major."""
    status, _ = _https_get(GITLAB_HOST, f"{GITLAB_BRANCH_PATH}{major}")
    return status == HTTP_OK


def fetch_doca_versions() -> list[str]:
    """List DOCA release directories."""
    status, body = _https_get(DOCA_HOST, DOCA_ROOT_PATH)
    if status != HTTP_OK:
        message = f"DOCA release listing returned HTTP {status}"
        raise ReleaseWatchError(message)
    return sorted(set(re.findall(r'href="(\d+\.\d+\.\d+)/"', body)), key=parse_version)


def doca_has_source_bundle(version: str) -> bool:
    """Return whether a DOCA release publishes the OFED source bundle."""
    status, body = _https_get(DOCA_HOST, f"{DOCA_ROOT_PATH}{version}/SOURCES/mlnx_ofed/")
    return status == HTTP_OK and re.search(rf"MLNX_OFED_SRC-{re.escape(version)}-\d+\.tgz", body) is not None


def pick_nvidia(current: str, tags: list[str], *, allow_major: bool) -> tuple[str | None, str | None]:
    """Return the newest driver in the current major, and the newest in a later major."""
    current_version = parse_version(current)
    newer = sorted((tag for tag in tags if parse_version(tag) > current_version), key=parse_version)
    same_major = [tag for tag in newer if parse_version(tag)[0] == current_version[0]]
    later_major = [tag for tag in newer if parse_version(tag)[0] > current_version[0]]
    newest_later = later_major[-1] if later_major else None
    if allow_major and newest_later is not None:
        return newest_later, None
    return (same_major[-1] if same_major else None), newest_later


def nvidia_risk(current: str, new: str) -> str:
    """Describe the risk of a driver change."""
    if parse_version(new)[0] != parse_version(current)[0]:
        return "High: new driver branch, maintainer approval required"
    return "Medium: same driver branch"


def doca_risk(current: str, new: str) -> str:
    """Describe the risk of a DOCA change."""
    old_parts, new_parts = parse_version(current), parse_version(new)
    if new_parts[0] != old_parts[0]:
        return "High: DOCA major release, maintainer approval required"
    if new_parts[1] != old_parts[1]:
        return "Medium: DOCA minor release, maintainer approval required"
    return "Low: DOCA patch release"


def find_updates(pins: Pins, *, allow_major: bool) -> tuple[list[Update], str | None]:
    """Return the available updates and a newer driver major that was not selected."""
    updates: list[Update] = []
    target, skipped_major = pick_nvidia(pins.nvidia, fetch_nvidia_tags(), allow_major=allow_major)
    if target is not None:
        updates.append(Update("NVIDIA driver", pins.nvidia, target, nvidia_risk(pins.nvidia, target)))
    current_doca = parse_version(pins.doca)
    for version in reversed(fetch_doca_versions()):
        if parse_version(version) <= current_doca:
            break
        if doca_has_source_bundle(version):
            updates.append(Update("DOCA OFED", pins.doca, version, doca_risk(pins.doca, version)))
            break
    return updates, skipped_major


def branch_name(updates: list[Update]) -> str:
    """Return the tracking branch name for a set of updates."""
    parts = []
    for update in updates:
        prefix = "nvidia" if update.stack == "NVIDIA driver" else "doca"
        parts.append(f"{prefix}-{update.new}")
    return "bot/gpu-stack-" + "-".join(parts)


def title(updates: list[Update]) -> str:
    """Return the pull request title for a set of updates."""
    names = {"NVIDIA driver": "NVIDIA driver", "DOCA OFED": "DOCA"}
    return "chore(gpu-stack): track " + " and ".join(f"{names[u.stack]} {u.new}" for u in updates) + " releases"


def build_body(updates: list[Update], skipped_major: str | None, *, packaging_branch: bool) -> str:
    """Build the pull request description."""
    lines = [
        "This draft pull request was opened automatically because newer GPU stack releases are available.",
        "It contains no file changes yet.",
        "",
        "| Stack | Pinned | Available | Risk |",
        "| --- | --- | --- | --- |",
    ]
    lines += [f"| {u.stack} | {u.current} | {u.new} | {u.risk} |" for u in updates]
    nvidia = next((u for u in updates if u.stack == "NVIDIA driver"), None)
    doca = next((u for u in updates if u.stack == "DOCA OFED"), None)
    lines += ["", "## Release sources", ""]
    if nvidia is not None:
        major = parse_version(nvidia.new)[0]
        lines.append(f"- NVIDIA kernel modules: tag `{nvidia.new}` of `{NVIDIA_TAGS_REPO}`.")
        if packaging_branch:
            url = urlunsplit(("https", GITLAB_HOST, f"{GITLAB_TREE_PATH}{major}", "ref_type=heads", ""))
            lines.append(f"- NVIDIA packaging branch for user space: {url}")
        else:
            lines.append(f"- NVIDIA packaging branch `{major}` was **not found** on GitLab; check before upgrading.")
    if doca is not None:
        url = urlunsplit(("https", DOCA_HOST, f"{DOCA_ROOT_PATH}{doca.new}/SOURCES/mlnx_ofed/", "", ""))
        lines.append(f"- DOCA OFED source bundle: {url}")
    if skipped_major is not None:
        lines += ["", f"A newer driver branch is also available (`{skipped_major}`). It is not selected by this run."]
    prompt = "Upgrade the GPU stack: " + " and ".join(f"{u.stack} from {u.current} to {u.new}" for u in updates)
    lines += [
        "",
        "## Next steps",
        "",
        "1. Run the `azl-nvidia-gpu-stack-upgrade` agent with a prompt such as:",
        "",
        "   ```text",
        f"   {prompt}",
        "   ```",
        "",
        "2. Push the agent's commits to this branch, refresh locks and rendered specs, and mark it ready.",
        "3. Driver-branch and DOCA minor or major changes need explicit maintainer approval before merging.",
        "",
        "Do not merge this pull request while it is empty.",
    ]
    return "\n".join(lines) + "\n"


def _validated(value: str, pattern: re.Pattern[str], what: str) -> str:
    """Return a value that matches a strict pattern."""
    if not pattern.fullmatch(value):
        message = f"generated {what} {value!r} contains unexpected characters"
        raise ReleaseWatchError(message)
    return value


def main() -> int:
    """Detect updates and report them."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path())
    parser.add_argument("--body-file", type=Path, required=True)
    parser.add_argument("--allow-major", action="store_true", help="Track a newer NVIDIA driver major release")
    args = parser.parse_args()

    pins = read_pins(args.repo_root / "base/comps/kernel/kernel.spec")
    _log(f"pinned: NVIDIA {pins.nvidia}, DOCA {pins.doca}")
    updates, skipped_major = find_updates(pins, allow_major=args.allow_major)
    if not updates:
        _log("no newer release found")
        print("has-update=false")
        return 0

    nvidia = next((u for u in updates if u.stack == "NVIDIA driver"), None)
    packaging_branch = True if nvidia is None else gitlab_branch_exists(parse_version(nvidia.new)[0])
    args.body_file.write_text(build_body(updates, skipped_major, packaging_branch=packaging_branch), encoding="utf-8")
    print("has-update=true")
    print(f"branch={_validated(branch_name(updates), BRANCH_RE, 'branch name')}")
    print(f"title={_validated(title(updates), TITLE_RE, 'title')}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ReleaseWatchError as error:
        _log(f"error: {error}")
        sys.exit(1)
