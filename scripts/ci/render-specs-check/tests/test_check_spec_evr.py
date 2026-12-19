# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.
"""Exercise the release gate against committed specs and real RPM queries."""

from __future__ import annotations

import subprocess
from contextlib import contextmanager, nullcontext
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from check_spec_evr import EVR, advances_evr, check_specs, main, mock_environment, query_spec

if TYPE_CHECKING:
    from collections.abc import Iterator


def commit_spec(path: Path, *, version: str = "1.0", release: str = "9", epoch: int = 0, preamble: str = "") -> str:
    """Commit a minimal valid package spec."""
    path.parent.mkdir(parents=True, exist_ok=True)
    render_note = "# Re-rendered\n" if path.exists() else ""
    path.write_text(
        f"{preamble}Name: sample\nEpoch: {epoch}\nVersion: {version}\nRelease: {release}\n"
        f"Summary: Test package\nLicense: MIT\n%description\nTest package\n{render_note}",
        encoding="utf-8",
    )
    subprocess.run(["git", "add", "."], check=True, capture_output=True)
    subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "commit", "-qm", "test"], check=True, capture_output=True)
    return subprocess.run(["git", "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Create isolated Git history and an in-repository scratch directory."""
    monkeypatch.chdir(tmp_path)
    subprocess.run(["git", "init", "-q"], check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "Test"], check=True)
    subprocess.run(["git", "config", "user.email", "test@example.invalid"], check=True)
    (tmp_path / "work").mkdir()
    return tmp_path


@pytest.fixture(scope="session")
def target_mock(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory) -> Iterator[list[str]]:
    """Reuse one isolated target buildroot for the opt-in integration cases."""
    config = request.config.getoption("--mock-config")
    if config is None:
        pytest.skip("Pass --mock-config to exercise target RPM and macro providers")
    with mock_environment(config, tmp_path_factory.mktemp("target-mock")) as command:
        yield command


@pytest.mark.parametrize(
    ("version", "release", "epoch", "expected"),
    [
        ("1.0", "9", 0, 1),
        ("1.0", "8", 0, 1),
        ("1.0", "10", 0, 0),
        ("1.1", "1", 0, 0),
        ("0.9", "10", 0, 1),
        ("0.9", "1", 1, 0),
        ("1.0", "%autorelease", 0, 0),
        ("1.0", "%{autorelease}", 0, 0),
        ("1.0", "%{?autorelease}", 0, 0),
        ("1.0", "%{?autorelease}%{!?autorelease:1%{?dist}}", 0, 0),
    ],
)
def test_changed_spec_evr(repository: Path, version: str, release: str, epoch: int, expected: int) -> None:
    """Reject unchanged/lower EVRs but allow RPM-ordered upgrades and autorelease."""
    spec = Path("specs/s/sample/sample.spec")
    base = commit_spec(spec)
    head = commit_spec(spec, version=version, release=release, epoch=epoch)
    assert check_specs(base, head, Path("specs"), repository / "work") == expected


def test_nonadvancing_manual_release_explains_recovery(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A rebuild-counter bump alone cannot advance a manually maintained release macro."""
    spec = Path("specs/s/sample/sample.spec")
    preamble = "%global azl_pkgrelease 9\n"
    base = commit_spec(spec, release="%{azl_pkgrelease}%{?dist}", preamble=preamble)
    head = commit_spec(spec, release="%{azl_pkgrelease}%{?dist}", preamble=preamble)
    assert check_specs(base, head, Path("specs"), repository / "work") == 1
    diagnostic = capsys.readouterr().err
    assert "changed without advancing EVR" in diagnostic
    assert 'release.calculation = "manual", also advance the release in the component source/config' in diagnostic
    assert "Then run azldev comp render" in diagnostic


@pytest.mark.parametrize("change", ["none", "non-spec", "autorelease", "autorelease-to-static"])
def test_cli_skips_mock_for_ineligible_changes(repository: Path, monkeypatch: pytest.MonkeyPatch, change: str) -> None:
    """No-op checks succeed without even resolving the Mock config."""
    spec = Path("specs/s/sample/sample.spec")
    base = commit_spec(spec, release="%autorelease" if change == "autorelease-to-static" else "9")
    if change == "none":
        head = base
    elif change == "non-spec":
        Path("notes.txt").write_text("Documentation change\n", encoding="utf-8")
        subprocess.run(["git", "add", "."], check=True, capture_output=True)
        subprocess.run(
            ["git", "-c", "core.hooksPath=/dev/null", "commit", "-qm", "notes"], check=True, capture_output=True
        )
        head = "HEAD"
    else:
        head = commit_spec(spec, release="%autorelease" if change == "autorelease" else "1")
    monkeypatch.setattr(
        "sys.argv",
        [
            "check_spec_evr.py",
            "--base",
            base,
            "--head",
            head,
            "--specs-dir",
            "specs",
            "--work-dir",
            str(repository / "work"),
            "--mock-config",
            str(repository / "missing.cfg"),
        ],
    )
    assert main() == 0


@pytest.mark.parametrize("failure", ["none", "init", "query"])
def test_lazy_mock_lifecycle(repository: Path, monkeypatch: pytest.MonkeyPatch, failure: str) -> None:
    """Initialize once for multiple specs, clean up, and never retry failed initialization."""
    first = Path("specs/a/alpha/alpha.spec")
    second = Path("specs/b/beta/beta.spec")
    commit_spec(first)
    base = commit_spec(second)
    commit_spec(first, release="10")
    head = commit_spec(second, release="10")
    events: list[str] = []

    @contextmanager
    def environment() -> Iterator[list[str]]:
        events.append("init")
        try:
            if failure == "init":
                raise OSError("Mock initialization failed")
            yield ["mock"]
        finally:
            events.append("cleanup")

    def query(ref: str, path: Path, work_dir: Path, mock: list[str] | None = None) -> tuple[str, EVR]:
        assert mock == ["mock"]
        events.append("query")
        if failure == "query":
            raise ValueError("Invalid spec")
        return query_spec(ref, path, work_dir)

    def compare(proposed: EVR, previous: EVR, mock: list[str] | None = None) -> bool:
        assert mock == ["mock"]
        return advances_evr(proposed, previous)

    monkeypatch.setattr("check_spec_evr.query_spec", query)
    monkeypatch.setattr("check_spec_evr.advances_evr", compare)
    assert check_specs(base, head, Path("specs"), repository / "work", environment()) == int(failure != "none")
    queries = {"none": 4, "init": 0, "query": 2}[failure]
    assert events == ["init", *(["query"] * queries), "cleanup"]


@pytest.mark.parametrize(
    "extra_tags",
    [
        "BuildSystem: pyproject\nSource0: https://example.invalid/sample-%{version}.tar.gz\n",
        "%global goipath github.com/coreos/ignition\n%gometa\nURL: %{gourl}\nSource0: %{gosource}\n",
    ],
    ids=["buildsystem", "gometa"],
)
@pytest.mark.parametrize("release_case", [("9", 1), ("10", 0)])
def test_target_spec_evr(
    repository: Path,
    target_mock: list[str],
    extra_tags: str,
    release_case: tuple[str, int],
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Parse modern tags and target macro invocations before enforcing EVR ordering."""
    release, expected = release_case
    spec = Path("specs/s/sample/sample.spec")
    base = commit_spec(spec, release=f"9\n{extra_tags}")
    head = commit_spec(spec, release=f"{release}\n{extra_tags}")
    assert check_specs(base, head, Path("specs"), repository / "work", nullcontext(target_mock)) == expected
    if expected:
        assert "changed without advancing EVR" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("preamble", "release", "expected"),
    [
        ("%define autorelease(e:s:pb:n) 2%{?dist}\n", "%autorelease", 0),
        ("%define autorelease(e:s:pb:n) 2%{?dist}\n", "%{autorelease}", 0),
        ("%define autorelease(e:s:pb:n) 2%{?dist}\n", "%{?autorelease}", 0),
        ("%define autorelease(e:s:pb:n) 2%{?dist}\n", "9", 1),
        ("%define autorelease_suffix 9\n", "%{autorelease_suffix}", 1),
        ("# Release: %autorelease\n", "9", 1),
    ],
)
def test_autorelease_detection_uses_release_tags(repository: Path, preamble: str, release: str, expected: int) -> None:
    """Skip generated autoreleases, but not static specs mentioning the macro elsewhere."""
    spec = Path("specs/s/sample/sample.spec")
    base = commit_spec(spec)
    head = commit_spec(spec, preamble=preamble, release=release)
    assert check_specs(base, head, Path("specs"), repository / "work") == expected


@pytest.mark.parametrize("condition", [0, 1])
@pytest.mark.parametrize(("release", "expected"), [("%autorelease", 0), ("9", 1)])
def test_conditional_releases(repository: Path, condition: int, release: str, expected: int) -> None:
    """Skip even inactive autoreleases, but still check static-only conditional releases."""
    spec = Path("specs/s/sample/sample.spec")
    base = commit_spec(spec)
    content = spec.read_text(encoding="utf-8").replace(
        "Release: 9",
        f"%if {condition}\nRelease: {release}\n%else\nRelease: 9\n%endif",
    )
    spec.write_text(content, encoding="utf-8")
    subprocess.run(["git", "add", "."], check=True, capture_output=True)
    subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "commit", "-qm", "test"], check=True, capture_output=True)
    assert check_specs(base, "HEAD", Path("specs"), repository / "work") == expected


def test_new_and_deleted_specs_are_out_of_scope(repository: Path) -> None:
    """Do not query newly added or deleted specs."""
    spec = Path("specs/s/sample/sample.spec")
    base = commit_spec(spec)
    spec.unlink()
    replacement = Path("specs/o/other/other.spec")
    head = commit_spec(replacement, release="1")
    assert check_specs(base, head, Path("specs"), repository / "work") == 0


def test_invalid_spec_fails_closed(repository: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """An RPM parsing error is a failed check, not an exemption."""
    spec = Path("specs/s/sample/sample.spec")
    base = commit_spec(spec)
    head = commit_spec(spec, release="%{undefined_release}")
    assert check_specs(base, head, Path("specs"), repository / "work") == 1
    assert "Cannot validate EVR" in capsys.readouterr().err


@pytest.mark.parametrize("preamble", ["", "%define autorelease(e:s:pb:n) 2%{?dist}\n"])
@pytest.mark.parametrize("release", ["%autorelease", "%{autorelease}", "%{?autorelease}"])
def test_autorelease_to_static_is_out_of_scope(
    repository: Path, capsys: pytest.CaptureFixture[str], preamble: str, release: str
) -> None:
    """Skip transitions without treating a generated release as a static baseline."""
    spec = Path("specs/s/sample/sample.spec")
    base = commit_spec(spec, release=release, preamble=preamble)
    head = commit_spec(spec, release="1")
    assert check_specs(base, head, Path("specs"), repository / "work") == 0
    captured = capsys.readouterr()
    assert "autorelease-to-static transition" in captured.out
    assert not captured.err


@pytest.mark.parametrize("release", ["1", "9", "10"])
def test_package_name_change_is_out_of_scope(
    repository: Path, capsys: pytest.CaptureFixture[str], release: str
) -> None:
    """Skip RPM Name changes even when the spec path stays the same."""
    spec = Path("specs/s/sample/sample.spec")
    base = commit_spec(spec)
    commit_spec(spec, release=release)
    spec.write_text(spec.read_text(encoding="utf-8").replace("Name: sample", "Name: renamed"), encoding="utf-8")
    subprocess.run(["git", "add", "."], check=True, capture_output=True)
    subprocess.run(
        ["git", "-c", "core.hooksPath=/dev/null", "commit", "-qm", "rename"], check=True, capture_output=True
    )
    assert check_specs(base, "HEAD", Path("specs"), repository / "work") == 0
    captured = capsys.readouterr()
    assert "RPM Name changed from 'sample' to 'renamed'" in captured.out
    assert not captured.err


def test_target_only_changes_are_not_pr_changes(repository: Path) -> None:
    """Do not reject an older PR head for changes made only on the target branch."""
    spec = Path("specs/s/sample/sample.spec")
    ancestor = commit_spec(spec)
    target = commit_spec(spec, release="10")
    subprocess.run(["git", "checkout", "--detach", ancestor], check=True, capture_output=True)
    head = commit_spec(Path("specs/o/other/other.spec"))
    assert check_specs(target, head, Path("specs"), repository / "work") == 0


def test_identical_target_spec_needs_no_bump(repository: Path) -> None:
    """A PR change already present on the target does not change the final spec."""
    spec = Path("specs/s/sample/sample.spec")
    ancestor = commit_spec(spec)
    target = commit_spec(spec, release="10")
    subprocess.run(["git", "checkout", "--detach", ancestor], check=True, capture_output=True)
    head = commit_spec(spec, release="10")
    assert check_specs(target, head, Path("specs"), repository / "work") == 0


def test_query_uses_committed_sidecars(repository: Path) -> None:
    """Evaluate each revision's macros rather than working-tree sidecars."""
    spec = Path("specs/s/sample/sample.spec")
    commit_spec(spec)
    macros = spec.with_name("macros")
    macros.write_text("%package_release 10\n", encoding="utf-8")
    content = spec.read_text(encoding="utf-8").replace("Release: 9", "Release: %{package_release}")
    spec.write_text(
        "%{load:%{_sourcedir}/macros}\n" + content,
        encoding="utf-8",
    )
    subprocess.run(["git", "add", "."], check=True)
    subprocess.run(
        ["git", "-c", "core.hooksPath=/dev/null", "commit", "-qm", "macros"], check=True, capture_output=True
    )
    ref = subprocess.run(["git", "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()
    macros.write_text("%package_release 99\n", encoding="utf-8")
    assert query_spec(ref, spec, repository / "work") == ("sample", ("0", "1.0", "10"))
