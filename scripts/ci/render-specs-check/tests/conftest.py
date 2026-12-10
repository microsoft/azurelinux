# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.
"""Configure imports for render-specs-check tests."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def pytest_addoption(parser: pytest.Parser) -> None:
    """Allow explicit target-root integration tests without requiring Mock on Ubuntu."""
    parser.addoption("--mock-config", type=Path, help="Run target RPM integration tests with this Mock config")
