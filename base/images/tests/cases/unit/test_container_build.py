# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.
"""Check build-only local repository access and cache invalidation."""

from __future__ import annotations

import subprocess
from hashlib import sha256
from typing import TYPE_CHECKING, cast
from unittest.mock import Mock

import pytest
from utils import container_runtime

if TYPE_CHECKING:
    from pathlib import Path

    from python_on_whales import DockerClient


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> Mock:
    """Isolate builds from the container engine, environment and shared cache."""
    monkeypatch.setattr(container_runtime, "_built_image_cache", {})
    monkeypatch.delenv("AZL_TEST_REPO_PATH", raising=False)
    mock = Mock()
    mock.client_config.client_call = ["podman"]
    return mock


@pytest.fixture
def native_build(monkeypatch: pytest.MonkeyPatch) -> Mock:
    """Intercept the native Podman invocation for builds with local mounts."""
    mock = Mock()
    monkeypatch.setattr(container_runtime.subprocess, "run", mock)
    return mock


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """Create a local repository fixture, including a space in its path."""
    root = tmp_path / "local repo"
    (root / "repodata").mkdir(parents=True)
    (root / "repodata/repomd.xml").write_text("first metadata")
    return root


@pytest.mark.parametrize("repo_path", [None, ""])
def test_build_without_repo(
    client: Mock, native_build: Mock, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, repo_path: str | None,
) -> None:
    """Unset and empty overrides preserve the original build invocation."""
    if repo_path is not None:
        monkeypatch.setenv("AZL_TEST_REPO_PATH", repo_path)
    dockerfile = tmp_path / "Dockerfile"

    image = container_runtime.build_image(cast("DockerClient", client), dockerfile, "base-image")

    client.legacy_build.assert_called_once_with(
        context_path=tmp_path, file=dockerfile,
        build_args={"BASE_IMAGE": "base-image"}, tags=image, quiet=True,
    )
    native_build.assert_not_called()


@pytest.mark.parametrize("state", ["missing", "no-metadata", "metadata-is-directory"])
def test_invalid_repo(
    client: Mock, native_build: Mock, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, state: str,
) -> None:
    """Reject invalid repository paths before invoking the container engine."""
    repo = tmp_path / "invalid"
    if state != "missing":
        repo.mkdir()
    if state == "metadata-is-directory":
        (repo / "repodata/repomd.xml").mkdir(parents=True)
    monkeypatch.setenv("AZL_TEST_REPO_PATH", str(repo))

    with pytest.raises(container_runtime.ContainerRuntimeError, match=r"repodata/repomd\.xml"):
        container_runtime.build_image(cast("DockerClient", client), tmp_path / "Dockerfile", "base-image")

    client.legacy_build.assert_not_called()
    native_build.assert_not_called()


def test_build_with_repo(
    client: Mock, native_build: Mock, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, repo: Path,
) -> None:
    """Resolve relative paths and mount them read-only with a metadata revision."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("AZL_TEST_REPO_PATH", repo.name)
    dockerfile = tmp_path / "Dockerfile"
    revision = sha256(b"first metadata").hexdigest()

    image = container_runtime.build_image(cast("DockerClient", client), dockerfile, "base-image")

    native_build.assert_called_once_with(
        [
            "podman", "build", "--file", str(dockerfile), "--tag", image, "--quiet",
            "--volume", f"{repo}:/run/azl-test-repo:ro,z",
            "--build-arg", "BASE_IMAGE=base-image",
            "--build-arg", f"AZL_TEST_REPO_REVISION={revision}", str(tmp_path),
        ],
        check=True, capture_output=True, text=True,
    )
    client.legacy_build.assert_not_called()


def test_build_cache_tracks_repo(
    client: Mock, native_build: Mock, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, repo: Path,
) -> None:
    """Invalidate both cache keys when repository metadata changes in place."""
    dockerfile = tmp_path / "Dockerfile"
    build_client = cast("DockerClient", client)
    original = container_runtime.build_image(build_client, dockerfile, "base-image")

    monkeypatch.setenv("AZL_TEST_REPO_PATH", str(repo))
    first = container_runtime.build_image(build_client, dockerfile, "base-image")
    repeated = container_runtime.build_image(build_client, dockerfile, "base-image")
    (repo / "repodata/repomd.xml").write_text("changed metadata")
    changed = container_runtime.build_image(build_client, dockerfile, "base-image")

    other_repo = tmp_path / "other"
    (other_repo / "repodata").mkdir(parents=True)
    (other_repo / "repodata/repomd.xml").write_text("changed metadata")
    monkeypatch.setenv("AZL_TEST_REPO_PATH", str(other_repo))
    other = container_runtime.build_image(build_client, dockerfile, "base-image")
    monkeypatch.delenv("AZL_TEST_REPO_PATH")
    restored = container_runtime.build_image(build_client, dockerfile, "base-image")

    assert first == repeated
    assert original == restored
    distinct_local_builds = [first, changed, other]
    assert original not in distinct_local_builds
    assert len(set(distinct_local_builds)) == len(distinct_local_builds)
    assert native_build.call_count == len(distinct_local_builds)
    first_args = native_build.call_args_list[0].args[0]
    changed_args = native_build.call_args_list[1].args[0]
    assert f"AZL_TEST_REPO_REVISION={sha256(b'first metadata').hexdigest()}" in first_args
    assert f"AZL_TEST_REPO_REVISION={sha256(b'changed metadata').hexdigest()}" in changed_args
    client.legacy_build.assert_called_once()


def test_local_build_failure(
    client: Mock, native_build: Mock, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, repo: Path,
) -> None:
    """Preserve the build diagnostic and do not cache a failed native build."""
    monkeypatch.setenv("AZL_TEST_REPO_PATH", str(repo))
    native_build.side_effect = subprocess.CalledProcessError(1, ["podman", "build"], stderr="missing matching RPM")

    with pytest.raises(container_runtime.ContainerRuntimeError, match="missing matching RPM"):
        container_runtime.build_image(cast("DockerClient", client), tmp_path / "Dockerfile", "base-image")

    native_build.reset_mock(side_effect=True)
    container_runtime.build_image(cast("DockerClient", client), tmp_path / "Dockerfile", "base-image")
    native_build.assert_called_once()
