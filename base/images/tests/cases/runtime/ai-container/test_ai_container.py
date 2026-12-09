# SPDX-License-Identifier: MIT
"""Validate the ai-container GPU runtime and development base image on CPU."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from python_on_whales import DockerClient
    from utils.container_runtime import ExecShell


def test_ai_container_image_config(podman_client: DockerClient, container_image_ref: str) -> None:
    """Verify default command and required GPU/runtime container environment variables."""
    config = podman_client.image.inspect(container_image_ref).config
    assert config.cmd == ["/bin/bash"], f"unexpected Config.Cmd: {config.cmd!r}"
    env = dict(entry.split("=", 1) for entry in (config.env or []) if "=" in entry)
    assert env.get("DOTNET_ROLL_FORWARD") == "Major"
    assert env.get("NVIDIA_VISIBLE_DEVICES") == "all"
    assert env.get("NVIDIA_DRIVER_CAPABILITIES") == "compute,graphics,utility,video"


def test_ai_container_headers_and_python(container_exec_shell: ExecShell) -> None:
    """Verify Python 3.14, venv support, and CUDA/cuDNN/TensorRT headers."""
    script = (
        "python -B -c '"
        "import os, pathlib, sys, venv; "
        "assert sys.version_info[:2] == (3, 14); "
        'assert pathlib.Path("/usr/bin/python").exists(); '
        'assert os.environ.get("DOTNET_ROLL_FORWARD") == "Major"; '
        "assert any(pathlib.Path(p).is_file() for p in ("
        '"/usr/local/cuda/include/cublas_v2.h", '
        '"/usr/local/cuda/targets/x86_64-linux/include/cublas_v2.h"'
        ")); "
        'assert pathlib.Path("/usr/include/cudnn.h").is_file(); '
        'assert pathlib.Path("/usr/include/NvInfer.h").is_file()'
        "'"
    )
    result = container_exec_shell(script)
    assert result.exit_code == 0, f"AI GPU base header/Python check failed: {result.output}"


def test_ai_container_cli_and_mpi_tools(container_exec_shell: ExecShell) -> None:
    """Verify CUDA compiler, TensorRT CLI, gosu, CUDA-aware UCX/OpenMPI, and build tools."""
    cmd = (
        "nvcc --version >/dev/null"
        " && cmake --version >/dev/null"
        " && make --version >/dev/null"
        " && trtexec --help >/dev/null"
        " && gosu nobody id -u >/dev/null"
        " && dotnet --list-sdks | grep -q '^10\\.'"
        " && dnf5 --version >/dev/null"
        " && mpirun --version >/dev/null"
        " && ucx_info -b | grep -Eq '^#define HAVE_CUDA[[:space:]]+1$'"
        " && ompi_info --parsable --all | grep -q 'cuda_support:value:true'"
    )
    result = container_exec_shell(cmd)
    assert result.exit_code == 0, f"AI GPU base CLI/MPI check failed: {result.output}"
