"""Regression checks for the shared image and component pytest environment."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
from azl_component_tests import pytest_plugin as component_plugin

BASE_DIRECTORY = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    "arguments",
    [
        ["comps/tests/cases", "-m", "rpm_artifact"],
        ["comps/tests/cases", "-m", "rmdepcheck"],
        ["-m", "rpm_artifact"],
    ],
)
def test_component_collection_needs_no_image(arguments: list[str]) -> None:
    """Collect RPM checks without activating image preflight."""
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", *arguments],
        cwd=BASE_DIRECTORY,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "test_rpm_" in result.stdout or "reverse_dependency" in result.stdout


def test_image_collection_requires_image_input() -> None:
    """Reject selected image checks when their artifact input is missing."""
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "images/tests/cases/static"],
        cwd=BASE_DIRECTORY,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == pytest.ExitCode.USAGE_ERROR, result.stdout + result.stderr
    assert "--image-path or --image-ref is required" in result.stderr


@pytest.mark.parametrize(
    "suite_path",
    [
        "comps/tests/cases",
        "comps/tests/cases/test_rpm_artifacts.py::test_rpm_metadata_is_queryable[package-information]",
        "images/tests/cases/static",
    ],
)
def test_container_routes_only_component_paths(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, suite_path: str
) -> None:
    """Translate component paths and reject image paths before building a runner."""
    monkeypatch.chdir(BASE_DIRECTORY)
    monkeypatch.delenv(component_plugin.CONTAINER_ENVIRONMENT_FLAG, raising=False)
    candidate = tmp_path / "candidate.rpm"
    candidate.touch()
    config = pytest.Config.fromdictargs(
        {},
        [
            suite_path,
            "--container-image",
            "test-base",
            "--rpm-path",
            str(candidate),
        ],
    )
    build = Mock(return_value="runner-id")
    execute = Mock(return_value=subprocess.CompletedProcess([], 0))
    monkeypatch.setattr(component_plugin, "_require_container_base_image", Mock())
    monkeypatch.setattr(component_plugin, "_run_container_build", build)
    monkeypatch.setattr(component_plugin.subprocess, "run", execute)
    if suite_path.startswith("images/"):
        with pytest.raises(pytest.UsageError, match="only component test paths"):
            component_plugin.pytest_cmdline_main(config)
        build.assert_not_called()
        execute.assert_not_called()
    else:
        assert component_plugin.pytest_cmdline_main(config) == 0
        assert suite_path.removeprefix("comps/tests/") in execute.call_args.args[0]
        assert suite_path not in execute.call_args.args[0]


@pytest.mark.parametrize("suite", ["images", "comps"])
def test_legacy_working_directory_uses_shared_project(suite: str) -> None:
    """Discover the same project and both plugins from either old suite directory."""
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "--help"],
        cwd=BASE_DIRECTORY / suite / "tests",
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "--image-ref" in result.stdout
    assert "--rpm-path" in result.stdout


def test_container_build_uses_shared_project_context(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep the Docker COPY paths relative to the common Python project."""
    test_directory = BASE_DIRECTORY / "comps" / "tests"
    dockerfile = test_directory / "container" / "Dockerfile"
    commands: list[list[str]] = []

    def build(command: list[str], *, check: bool) -> subprocess.CompletedProcess[str]:
        assert not check
        commands.append(command)
        iid_path = Path(command[command.index("--iidfile") + 1])
        assert iid_path.parent == BASE_DIRECTORY / "build" / "work" / "scratch"
        iid_path.write_text("sha256:runner-id\n")
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(component_plugin.subprocess, "run", build)
    image_id = component_plugin._run_container_build(dockerfile, test_directory, "test-base")  # noqa: SLF001
    assert image_id == "sha256:runner-id"
    assert commands[0][-1] == str(BASE_DIRECTORY)
