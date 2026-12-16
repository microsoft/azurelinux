# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.
"""Container runtime orchestration using python-on-whales.

Provides utilities for creating running containers with exec access
for runtime integration testing. Uses python-on-whales to drive the
Podman CLI directly.
"""

from __future__ import annotations

import logging
import os
import subprocess
import time
import uuid
from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple, Protocol, cast

from python_on_whales import DockerClient
from python_on_whales.exceptions import DockerException, NoSuchContainer, NoSuchImage

from .tools import NativeTool

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence

logger = logging.getLogger(__name__)

# Register podman as a required native tool for container testing.
PODMAN = NativeTool(
    name="podman",
    package_hint="podman",
    reason="container runtime for live container tests",
    when="container",
)

_loaded_image_refs: set[str] = set()
_built_image_cache: dict[tuple[Path, str, Path | None, str], str] = {}

_SLEEP_INFINITY = ("sleep", "infinity")


class ContainerExecResult(NamedTuple):
    """Result of executing a command inside a container.

    *stdout* and *stderr* hold the per-stream output. *output* is the
    two streams concatenated, kept for convenience.
    """
    exit_code: int
    stdout: str
    stderr: str
    output: str


class ExecCommand(Protocol):
    """Run command arguments inside a test container."""

    def __call__(
        self,
        command: list[str],
        *,
        command_for_log: list[str] | None = None,
    ) -> ContainerExecResult:
        """Execute the original arguments, logging only the supplied display copy."""
        ...


class ExecShell(Protocol):
    """Run a shell command string inside a test container."""

    def __call__(
        self,
        command: str,
        *,
        shell: str = "bash",
        command_for_log: str | None = None,
    ) -> ContainerExecResult:
        """Execute the original shell command, logging only the supplied display copy."""
        ...


class WriteFile(Protocol):
    """Write file content into a test container (trailing newline normalized)."""

    def __call__(self, path: str, content: str) -> ContainerExecResult:
        """Write content to the container path."""
        ...


class WaitForHttp(Protocol):
    """Poll an in-container HTTP endpoint until it responds, or raise on timeout."""

    def __call__(
        self,
        url: str,
        *,
        retries: int = 5,
        delay: float = 1.0,
        connect_timeout: float = 2.0,
        max_time: float = 5.0,
    ) -> ContainerExecResult:
        """Wait for the URL to return a successful response."""
        ...


class AssertHttpServer(Protocol):
    """Start an HTTP server in the container, wait for it, and assert the response body."""

    def __call__(
        self,
        start_command: str,
        url: str,
        expected: str,
        *,
        retries: int = 5,
        delay: float = 1.0,
    ) -> ContainerExecResult:
        """Start the server and verify its response body."""
        ...


class ContainerInstance(NamedTuple):
    """A running container managed by the test framework."""
    container_id: str
    container_name: str
    image_ref: str


class ContainerRuntimeError(Exception):
    """Container runtime operation failed."""


def get_podman_client() -> DockerClient:
    """Create a python-on-whales client configured for the Podman CLI."""
    client = DockerClient(client_call=["podman"], client_type="podman")
    try:
        client.version()
    except DockerException as exc:
        raise ContainerRuntimeError(
            f"Cannot run podman through python-on-whales: {exc}"
        ) from exc
    return client


def resolve_image_reference(
    client: DockerClient,
    *,
    image_path: Path | None = None,
    image_ref: str | None = None,
) -> str:
    """Resolve to a Podman-usable image reference.

    Exactly one of *image_path* or *image_ref* must be provided.

    - **image_path**: a local archive file (``.tar``, ``.tar.xz``, etc.)
      is loaded via ``podman load`` and the resulting image ID is returned.
    - **image_ref**: an image reference (e.g. ``mcr.microsoft.com/azurelinux/base/core:4.0``
      or ``localhost/container-base:latest``). Pulled from the registry
      if not already present locally.

    Returns:
        Image ID (for archives) or the image reference string.
    """
    if image_path and image_ref:
        raise ContainerRuntimeError(
            "image_path and image_ref are mutually exclusive"
        )
    if not image_path and not image_ref:
        raise ContainerRuntimeError(
            "Either image_path or image_ref must be provided"
        )

    if image_ref:
        # Ensure the image is available locally; pull if needed.
        if client.image.exists(image_ref):
            logger.info("Image already present locally: %s", image_ref)
        else:
            logger.info("Pulling image: %s", image_ref)
            client.image.pull(image_ref)
        return image_ref

    # Load from archive file.
    assert image_path is not None
    logger.info("Loading image archive: %s", image_path)
    image_refs = client.image.load(image_path)

    if not image_refs:
        raise ContainerRuntimeError(
            f"podman load returned no images for {image_path}"
        )

    image_ref = image_refs[0]
    if image_ref is None:
        raise ContainerRuntimeError(
            f"podman load returned an empty image reference for {image_path}"
        )
    image_ref = str(image_ref)
    logger.info("Loaded image: %s", image_ref)
    _loaded_image_refs.add(image_ref)
    return image_ref


def _local_test_repo() -> tuple[Path | None, str]:
    repo_path = os.environ.get("AZL_TEST_REPO_PATH", "")
    if not repo_path:
        return None, ""
    try:
        repo = Path(repo_path).expanduser().resolve(strict=True)
        revision = sha256((repo / "repodata/repomd.xml").read_bytes()).hexdigest()
    except (OSError, RuntimeError) as exc:
        raise ContainerRuntimeError(
            f"AZL_TEST_REPO_PATH must contain readable repodata/repomd.xml: {repo_path}"
        ) from exc
    if ":" in str(repo):
        raise ContainerRuntimeError("AZL_TEST_REPO_PATH cannot contain ':' in a Podman volume source")
    return repo, revision


def build_image(
    client: DockerClient,
    dockerfile_path: Path,
    base_image_ref: str,
) -> str:
    """Build a container image from a Dockerfile.

    Injects the image-under-test as ``BASE_IMAGE``. If ``AZL_TEST_REPO_PATH``
    is set, mounts that repository read-only at ``/run/azl-test-repo``, with
    shared SELinux labelling, and supplies ``AZL_TEST_REPO_REVISION``.
    Dockerfiles opt in to configuring DNF for this build-only mount.
    Cache identity includes the repository path and repomd.xml checksum.
    """
    repo, revision = _local_test_repo()
    cache_key = (dockerfile_path.resolve(), base_image_ref, repo, revision)
    if cache_key in _built_image_cache:
        cached = _built_image_cache[cache_key]
        logger.info("Using cached build for %s: %s", dockerfile_path.name, cached)
        return cached

    context_dir = dockerfile_path.parent
    image_tag = f"localhost/azl-test-{uuid.uuid4().hex[:12]}:latest"
    logger.info(
        "Building image from %s (base: %s, context: %s)",
        dockerfile_path, base_image_ref, context_dir,
    )

    if repo is None:
        client.legacy_build(
            context_path=context_dir,
            file=dockerfile_path,
            build_args={"BASE_IMAGE": base_image_ref},
            tags=image_tag,
            quiet=True,
        )
    else:
        # python-on-whales legacy_build does not expose Podman's build volumes.
        command = [
            *client.client_config.client_call, "build",
            "--file", str(dockerfile_path), "--tag", image_tag, "--quiet",
            "--volume", f"{repo}:/run/azl-test-repo:ro,z",
            "--build-arg", f"BASE_IMAGE={base_image_ref}",
            "--build-arg", f"AZL_TEST_REPO_REVISION={revision}",
            str(context_dir),
        ]
        try:
            subprocess.run(command, check=True, capture_output=True, text=True)
        except subprocess.CalledProcessError as exc:
            raise ContainerRuntimeError(f"Test image build failed: {exc.stdout}{exc.stderr}") from exc

    logger.info("Built image: %s", image_tag)
    _built_image_cache[cache_key] = image_tag
    return image_tag


def cleanup_test_images(client: DockerClient) -> None:
    """Remove test-created images (best-effort, never raises)."""
    image_ref_groups = (
        ("built", sorted(set(_built_image_cache.values()))),
        ("loaded", sorted(_loaded_image_refs)),
    )
    _built_image_cache.clear()
    _loaded_image_refs.clear()

    for image_source, image_refs in image_ref_groups:
        for image_ref in image_refs:
            logger.info("Removing %s test image %s", image_source, image_ref)
            try:
                client.image.remove(image_ref, force=True)
            except (NoSuchImage, DockerException) as exc:
                logger.debug("Image remove skipped (%s): %s", image_ref, exc)


def create_container(  # noqa: PLR0913 - explicit keyword-only options define the test API
    client: DockerClient,
    image_ref: str,
    container_name: str | None = None,
    *,
    networks: list[str] | None = None,
    command: Sequence[str] | None = _SLEEP_INFINITY,
    envs: dict[str, str] | None = None,
    volumes: list[tuple[str, str, str]] | None = None,
) -> ContainerInstance:
    """Create and start a container with exec access.

    The container runs ``sleep infinity`` to stay alive for the duration
    of the test, allowing repeated ``exec`` calls. Pass ``command=None``
    to run the image's own default command instead.

    Args:
        client: Active python-on-whales Podman client.
        image_ref: Image ID or reference to run.
        container_name: Optional name; auto-generated if None.
        networks: Optional networks to attach the container to.
        command: Command override; ``None`` uses the image's default command.
        envs: Optional environment variables for the container.
        volumes: Optional ``(source, destination, options)`` volume mounts.

    Returns:
        A ContainerInstance with the container's ID, name, and image ref.
    """
    if container_name is None:
        container_name = f"azl-test-{uuid.uuid4().hex[:12]}"

    logger.info("Creating container %s from image %s", container_name, image_ref)

    container = client.container.run(
        image_ref,
        command=command if command is not None else (),
        name=container_name,
        detach=True,
        envs=envs or {},
        networks=networks or [],
        volumes=volumes or [],
    )

    # Keep readiness failures inside this boundary so every startup failure
    # removes the container before propagating to the caller.
    try:
        container.reload()
        if container.state.status != "running":
            raise ContainerRuntimeError(  # noqa: TRY301 - cleanup boundary catches readiness failures
                f"Container {container_name} is not running "
                f"(status: {container.state.status})"
            )

        result = exec_in_container(client, container_name, ["echo", "ready"])
        if result.exit_code != 0:
            raise ContainerRuntimeError(  # noqa: TRY301 - cleanup boundary catches readiness failures
                f"Container exec readiness check failed for {container_name} "
                f"(exit_code={result.exit_code}, output={result.output!r})"
            )
    except BaseException:
        # Clean up on any failure (including KeyboardInterrupt).
        logger.warning("Readiness check failed; removing container %s", container_name)
        try:
            container.remove(force=True)
        except (DockerException, OSError) as cleanup_exc:
            logger.warning("Failed to clean up container %s: %s", container_name, cleanup_exc)
        raise

    logger.info("Container ready: %s (ID: %s)", container_name, container.id[:12])
    return ContainerInstance(
        container_id=container.id,
        container_name=container_name,
        image_ref=image_ref,
    )


def exec_in_container(
    client: DockerClient,
    container_name: str,
    command: list[str],
    *,
    command_for_log: list[str] | None = None,
) -> ContainerExecResult:
    """Execute a command inside a running container.

    Args:
        client: Active python-on-whales Podman client.
        container_name: Name of the running container.
        command: Command argv to execute.
        command_for_log: Optional credential-free display arguments, built
            independently of secrets. Never derive them by sanitizing the
            executed command. None omits command text from diagnostics.

    Returns:
        ContainerExecResult with exit_code, per-stream stdout/stderr, and a
        combined ``output`` for convenience.
    """
    logger.debug(
        "Container exec [%s]: %s",
        container_name,
        command_for_log if command_for_log is not None else "<command omitted>",
    )
    stdout_parts: list[str] = []
    stderr_parts: list[str] = []

    try:
        # stream=True yields (stream_name, chunk) tuples so we can keep
        # stdout and stderr separate; stream=False would merge them.
        output = client.container.execute(
            container_name,
            command,
            stream=True,
        )
        if output is None:
            raise ContainerRuntimeError(
                f"podman exec returned no output stream for {container_name}"
            )

        for stream_name, chunk in cast("Iterator[tuple[str, bytes]]", output):
            parts = stderr_parts if stream_name == "stderr" else stdout_parts
            parts.append(chunk.decode("utf-8", errors="replace"))
        return _make_exec_result(0, stdout_parts, stderr_parts)
    except DockerException as exc:
        # If the exception streamed nothing through, fall back to the
        # output captured on the exception itself.
        if not stdout_parts and exc.stdout:
            stdout_parts.append(exc.stdout)
        if not stderr_parts and exc.stderr:
            stderr_parts.append(exc.stderr)
        return _make_exec_result(exc.return_code, stdout_parts, stderr_parts)


def _make_exec_result(
    exit_code: int,
    stdout_parts: list[str],
    stderr_parts: list[str],
) -> ContainerExecResult:
    stdout = "".join(stdout_parts)
    stderr = "".join(stderr_parts)
    return ContainerExecResult(
        exit_code=exit_code,
        stdout=stdout,
        stderr=stderr,
        output=stdout + stderr,
    )


def wait_until_service_ready(  # noqa: PLR0913 - explicit keyword-only options define the test API
    exec_shell: ExecShell,
    command: str,
    *,
    contains: str = "",
    attempts: int = 10,
    delay: float = 1.0,
    command_for_log: str | None = None,
) -> ContainerExecResult:
    """Poll ``command`` until it exits 0 and its output contains ``contains``.

    Forward an optional credential-free ``command_for_log`` to the executor
    and include it in timeout errors. Build it independently of secrets.
    Raw commands and captured output are never included in timeout errors.
    """
    last_exit_code: int | None = None
    for attempt in range(attempts):
        if attempt:
            time.sleep(delay)
        result = (
            exec_shell(command)
            if command_for_log is None
            else exec_shell(command, command_for_log=command_for_log)
        )
        if result.exit_code == 0 and contains in result.output:
            return result
        last_exit_code = result.exit_code
    raise AssertionError(
        f"Service never became ready (attempts={attempts}, last_exit_code={last_exit_code}): "
        f"{command_for_log if command_for_log is not None else '<command omitted>'}"
    )


def destroy_container(client: DockerClient, container_name: str) -> None:
    """Kill and remove a container (best-effort, never raises)."""
    logger.info("Destroying container %s", container_name)
    try:
        client.container.remove(container_name, force=True)
    except (NoSuchContainer, DockerException) as exc:
        logger.debug("Container remove skipped (%s): %s", container_name, exc)
