# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.
"""Tests for GPU stack release detection."""

from __future__ import annotations

from typing import TYPE_CHECKING

import check_releases as cr
import pytest

if TYPE_CHECKING:
    from pathlib import Path

TAGS = ["620.70.10", "620.85.02", "620.9.1", "621.73.04", "610.43.02"]


def test_read_pins(tmp_path: Path) -> None:
    """Pins are parsed from the kernel spec."""
    spec = tmp_path / "kernel.spec"
    spec.write_text("%define nvidia_open_version 620.70.10\n%define ofa_bundle_dir MLNX_OFED_SRC-3.6.0-070000\n")
    assert cr.read_pins(spec) == cr.Pins(nvidia="620.70.10", doca="3.6.0")


def test_read_pins_missing(tmp_path: Path) -> None:
    """A spec without pins is rejected."""
    spec = tmp_path / "kernel.spec"
    spec.write_text("Name: kernel\n")
    with pytest.raises(cr.ReleaseWatchError):
        cr.read_pins(spec)


def test_pick_nvidia_same_major() -> None:
    """The newest release in the current major is chosen and a newer major is reported."""
    assert cr.pick_nvidia("620.70.10", TAGS, allow_major=False) == ("620.85.02", "621.73.04")


def test_pick_nvidia_allow_major() -> None:
    """A newer major is chosen when allowed."""
    assert cr.pick_nvidia("620.70.10", TAGS, allow_major=True) == ("621.73.04", None)


def test_pick_nvidia_up_to_date() -> None:
    """Nothing is chosen when the pin is the newest."""
    assert cr.pick_nvidia("621.73.04", TAGS, allow_major=False) == (None, None)


@pytest.mark.parametrize(
    ("current", "new", "prefix"),
    [("3.6.0", "3.6.1", "Low"), ("3.6.0", "3.7.0", "Medium"), ("3.6.0", "4.0.0", "High")],
)
def test_doca_risk(current: str, new: str, prefix: str) -> None:
    """DOCA risk follows the semantic version delta."""
    assert cr.doca_risk(current, new).startswith(prefix)


def test_names_and_body() -> None:
    """Branch, title and body reflect the updates."""
    updates = [
        cr.Update("NVIDIA driver", "620.70.10", "620.85.02", cr.nvidia_risk("620.70.10", "620.85.02")),
        cr.Update("DOCA OFED", "3.6.0", "3.6.1", cr.doca_risk("3.6.0", "3.6.1")),
    ]
    branch = cr.branch_name(updates)
    assert branch == "bot/gpu-stack-nvidia-620.85.02-doca-3.6.1"
    assert cr.BRANCH_RE.fullmatch(branch)
    assert cr.TITLE_RE.fullmatch(cr.title(updates))
    body = cr.build_body(updates, "621.73.04", packaging_branch=True)
    assert "| NVIDIA driver | 620.70.10 | 620.85.02 |" in body
    assert "azl-nvidia-gpu-stack-upgrade" in body
    assert "621.73.04" in body
