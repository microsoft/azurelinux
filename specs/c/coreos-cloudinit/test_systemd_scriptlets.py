# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.
# ruff: noqa: INP001 -- Executed directly by RPM %check, not imported as a package.
"""Exercise expanded RPM lifecycle hooks without calling the host systemd."""

from __future__ import annotations

import os
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SPEC = Path(sys.argv.pop(1)).read_text()
UNIT_DIR = Path(sys.argv.pop(1))


class SystemdScriptletTests(unittest.TestCase):
    """Check erase hooks stop watchers without disrupting package upgrades."""

    def run_scriptlet(self, section: str, count: int, *, running: bool = True) -> list[list[str]]:
        """Replace only the service manager interfaces and runtime marker."""
        script = SPEC.split(f"\n%{section}\n", 1)[1].split("\n%", 1)[0]
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            marker = root / "systemd-running"
            if running:
                marker.mkdir()
            commands = root / "commands"
            commands.mkdir()
            for name in ("systemctl", "systemd-update-helper"):
                command = commands / name
                command.write_text(f'#!/bin/sh\nprintf "%s\\n" "{name} $*" >> "$UNIT_CALLS"\n')
                command.chmod(0o755)
            script = script.replace("/usr/lib/systemd/systemd-update-helper", str(commands / "systemd-update-helper"))
            script = script.replace("/run/systemd/system", str(marker))
            (root / "scriptlet").write_text(script)
            log = root / "calls"
            result = subprocess.run(
                ["sh", str(root / "scriptlet"), str(count)],
                env={**os.environ, "PATH": f"{commands}:" + os.environ["PATH"], "UNIT_CALLS": str(log)},
                capture_output=True,
                text=True,
                check=False,
            )
            assert result.returncode == 0, result.stderr
            return [shlex.split(line) for line in log.read_text().splitlines()] if log.exists() else []

    def test_install_manages_only_shipped_units(self) -> None:
        """The initial-install helper receives units actually present in the RPM."""
        calls = self.run_scriptlet("post", 1)
        assert calls
        for command, action, *units in calls:
            assert command == "systemd-update-helper"
            assert action == "install-system-units"
            assert units
            for unit in units:
                assert (UNIT_DIR / unit).is_file(), f"Lifecycle hook targets an unshipped unit: {unit}"

    def test_erase_stops_watchers_before_services(self) -> None:
        """Final erase stops loaded path and service instances before removing units."""
        calls = self.run_scriptlet("preun", 0)
        stops = [call for call in calls if call[:2] == ["systemctl", "stop"]]
        assert stops[0] == ["systemctl", "stop", "user-cloudinit@*.path"]
        assert {"user-cloudinit@*.service", "system-cloudinit@*.service"} <= set(stops[1][2:])
        for pattern in (unit for call in stops for unit in call[2:]):
            assert (UNIT_DIR / pattern.replace("@*", "@")).is_file(), pattern
        helpers = [call for call in calls if call[0] == "systemd-update-helper"]
        assert helpers
        for _, action, *units in helpers:
            assert action == "remove-system-units"
            for unit in units:
                assert (UNIT_DIR / unit).is_file(), unit

    def test_upgrade_does_not_stop_units(self) -> None:
        """Upgrade's old-package preun must not stop provisioning or its watchers."""
        assert self.run_scriptlet("preun", 1) == []

    def test_offline_erase_does_not_contact_running_units(self) -> None:
        """Image construction can erase packages without a running system manager."""
        calls = self.run_scriptlet("preun", 0, running=False)
        assert all(call[0] != "systemctl" for call in calls)


if __name__ == "__main__":
    unittest.main(verbosity=2)
