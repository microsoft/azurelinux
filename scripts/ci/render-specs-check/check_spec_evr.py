#!/usr/bin/env python3
# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.
"""Require higher EVRs for modified existing non-autorelease rendered specs.

Run inside the render container, before rendering, against committed snapshots.
New, deleted, and renamed specs, RPM Name changes, and autorelease-to-static
transitions are outside this check's scope.
Requires Git and Mock. The CLI queries and compares EVRs in an isolated target
buildroot, reusing its RPM tooling and SRPM macro providers for both snapshots.
"""

from __future__ import annotations

import argparse
import io
import re
import subprocess
import sys
import tarfile
import tempfile
import uuid
from contextlib import ExitStack, contextmanager
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator
    from contextlib import AbstractContextManager

EVR = tuple[str, str, str]


def error(message: str) -> None:
    """Report untrusted spec details without creating extra workflow annotations."""
    escaped = message.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    print(f"::error::{escaped}", file=sys.stderr)


def git(*args: str) -> bytes:
    """Run Git inside the unprivileged render container."""
    return subprocess.run(["git", "--literal-pathspecs", *args], check=True, capture_output=True).stdout


def uses_autorelease(ref: str, path: Path) -> bool:
    """Detect autorelease from committed, unexpanded Release declarations."""
    spec = git("show", f"{ref}:{path.as_posix()}").decode("utf-8")
    # Limitation: RPM conditionals are not evaluated. An inactive
    # Release: %autorelease branch can cause a static-release spec to be skipped.
    return (
        re.search(
            r"^[ \t]*Release[ \t]*:[^\r\n]*%(?:autorelease\b|\{\??autorelease(?=[ \t}:]))",
            spec,
            re.IGNORECASE | re.MULTILINE,
        )
        is not None
    )


@contextmanager
def mock_environment(config: Path, work_dir: Path) -> Iterator[list[str]]:
    """Create one isolated target buildroot and clean it up after the check."""
    config = config.resolve(strict=True)
    command = [
        "mock",
        "--quiet",
        "--configdir",
        str(config.parent),
        "--root",
        str(config),
        "--uniqueext",
        f"spec-evr-{uuid.uuid4().hex[:12]}",
        "--disable-plugin=yum_cache",
        "--disable-plugin=root_cache",
        "--resultdir",
        str(work_dir.resolve() / "mock-results"),
    ]
    try:
        subprocess.run([*command, "--init"], check=True, capture_output=True, text=True)
        yield command
    finally:
        subprocess.run([*command, "--scrub=all"], check=True, capture_output=True, text=True)


def query_spec(ref: str, path: Path, work_dir: Path, mock: list[str] | None = None) -> tuple[str, EVR]:
    """Query committed packaging in the target root, or with local RPM in unit tests."""
    with tempfile.TemporaryDirectory(prefix="spec-evr-", dir=work_dir) as temporary:
        root = Path(temporary).resolve()
        archive = git("archive", ref, "--", path.parent.as_posix())
        with tarfile.open(fileobj=io.BytesIO(archive)) as tree:
            tree.extractall(root, filter="data")
        spec = root / path
        if spec.is_symlink() or not spec.is_file():
            raise ValueError(f"{path} must be a regular spec file")
        if mock is not None:
            subprocess.run([*mock, "--copyin", str(root), "/builddir/"], check=True, capture_output=True, text=True)
            spec = Path("/builddir") / root.name / path
        command = [
            "rpmspec",
            "--query",
            "--srpm",
            "--queryformat",
            "%{NAME}\t%{EPOCHNUM}\t%{VERSION}\t%{RELEASE}\n",
            "--define",
            "dist .azl4",
            "--define",
            f"_sourcedir {spec.parent}",
            "--define",
            f"_specdir {spec.parent}",
            "--define",
            "autochangelog %{nil}",
            str(spec),
        ]
        if mock is not None:
            command = [*mock, "--cwd", str(spec.parent), "--unpriv", "--chroot", "--", *command]
        result = subprocess.run(
            command,
            cwd=root / path.parent,
            check=True,
            capture_output=True,
            text=True,
        )
        name, epoch, version, release = result.stdout.strip().split("\t")
        if any(not value or "%" in value for value in (name, epoch, version, release)):
            raise ValueError(f"{path}: unresolved or empty package identity: {result.stdout!r}")
        return name, (epoch, version, release)


def format_evr(evr: EVR) -> str:
    """Format the identity accepted by RPM's version comparator."""
    epoch, version, release = evr
    return f"{epoch}:{version}-{release}"


def advances_evr(proposed: EVR, previous: EVR, mock: list[str] | None = None) -> bool:
    """Use librpm's EVR ordering through its built-in Lua bindings."""
    command = [
        "env",
        f"SPEC_EVR_PROPOSED={format_evr(proposed)}",
        f"SPEC_EVR_PREVIOUS={format_evr(previous)}",
        "rpm",
        "--eval",
        '%{lua:print(rpm.ver(os.getenv("SPEC_EVR_PROPOSED")) > rpm.ver(os.getenv("SPEC_EVR_PREVIOUS")))}',
    ]
    if mock is not None:
        command = [*mock, "--unpriv", "--chroot", "--", *command]
    result = subprocess.run(
        command,
        check=True,
        capture_output=True,
        text=True,
    )
    answer = result.stdout.strip()
    if answer not in ("true", "false"):
        raise ValueError(f"RPM returned an invalid EVR comparison: {answer!r}")
    return answer == "true"


def needs_evr_check(base: str, head: str, path: Path) -> bool:
    """Filter exclusions that can be identified without target RPM tooling."""
    if path.suffix != ".spec" or not git("diff", "--name-only", base, head, "--", path.as_posix()):
        return False
    if uses_autorelease(head, path):
        return False
    if uses_autorelease(base, path):
        print(f"Skipping {str(path)!r}: autorelease-to-static transition has no comparable release baseline.")
        return False
    return True


def check_specs(
    base: str,
    head: str,
    specs_dir: Path,
    work_dir: Path,
    environment: AbstractContextManager[list[str]] | None = None,
) -> int:
    """Compare changed existing specs using RPM's Epoch-Version-Release ordering."""
    paths = git(
        "diff",
        "--merge-base",
        "--name-only",
        "-z",
        "--find-renames",
        "--diff-filter=M",
        base,
        head,
        "--",
        specs_dir.as_posix(),
    )
    with ExitStack() as stack:
        mock = None
        failed = False
        for raw_path in paths.split(b"\0"):
            if not raw_path:
                continue
            path = Path(raw_path.decode("utf-8"))
            try:
                if not needs_evr_check(base, head, path):
                    continue
                if mock is None and environment is not None:
                    try:
                        mock = stack.enter_context(environment)
                    except (OSError, subprocess.CalledProcessError) as exc:
                        detail = (
                            (exc.stderr or exc.stdout or str(exc))
                            if isinstance(exc, subprocess.CalledProcessError)
                            else str(exc)
                        )
                        error(f"Cannot initialize target EVR validation: {detail!r}")
                        return 1
                name, proposed = query_spec(head, path, work_dir, mock)
                old_name, previous = query_spec(base, path, work_dir, mock)
                if old_name != name:
                    print(f"Skipping {str(path)!r}: RPM Name changed from {old_name!r} to {name!r}.")
                    continue
                if advances_evr(proposed, previous, mock):
                    continue
                error(
                    f"{str(path)!r} changed without advancing EVR: "
                    f"target={format_evr(previous)}, proposed={format_evr(proposed)}. "
                    f"Run azldev comp update --bump -p {path.parent.name!r}, "
                    'and for release.calculation = "manual", also advance the release in the component source/config. '
                    f"Then run azldev comp render -p {path.parent.name!r} and commit the lock and rendered output."
                )
            except (ValueError, OSError, tarfile.TarError, subprocess.CalledProcessError) as exc:
                detail = (
                    (exc.stderr or exc.stdout or str(exc))
                    if isinstance(exc, subprocess.CalledProcessError)
                    else str(exc)
                )
                error(f"Cannot validate EVR for {str(path)!r}: {detail!r}")
            failed = True
        return int(failed)


def main() -> int:
    """Validate committed spec changes without using mutable render output."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--specs-dir", required=True, type=Path)
    parser.add_argument("--work-dir", required=True, type=Path)
    parser.add_argument("--mock-config", required=True, type=Path)
    args = parser.parse_args()
    root = Path.cwd()
    specs_dir = args.specs_dir.absolute().relative_to(root)
    args.work_dir.mkdir(parents=True, exist_ok=True)
    try:
        return check_specs(
            args.base, args.head, specs_dir, args.work_dir, mock_environment(args.mock_config, args.work_dir)
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        detail = (exc.stderr or exc.stdout or str(exc)) if isinstance(exc, subprocess.CalledProcessError) else str(exc)
        error(f"Cannot run target EVR validation: {detail!r}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
