# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.
# ruff: noqa: INP001 -- Executed directly by RPM %check, not imported as a package.
"""Exercise reset staging without touching host boot or reset state."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RESET = Path(sys.argv.pop(1)).read_text()


class ResetTests(unittest.TestCase):
    """Check reset markers are published only after restoring the UKI addon."""

    def run_reset(
        self,
        *,
        uki: bool = True,
        template: bool = True,
        copy_fails: bool = False,
        stop: bool = False,
        options: tuple[str, ...] = (),
    ) -> tuple[subprocess.CompletedProcess[str], dict[str, str]]:
        """Redirect mutable paths and bypass only the root identity guard."""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            addon_dir = root / "boot/EFI/Linux/vmlinuz-test-kernel.efi.extra.d"
            first_boot = root / "boot/flatcar/first_boot"
            first_boot.parent.mkdir(parents=True)
            if options:
                oem = root / "oem"
                oem.mkdir()
                (oem / "grub.cfg").write_text("original grub\n")
                (oem / "config.ign").write_text("original config\n")
                backup = root / "flatcar-backup"
                backup.mkdir()
                (backup / "sentinel").write_text("original backup\n")
                (root / "machine-id").write_text("0123456789abcdef0123456789abcdef\n")
            if uki:
                addon_dir.mkdir(parents=True)
            if template:
                source = root / "boot/acl/uki-addons/firstboot.addon.efi"
                source.parent.mkdir(parents=True)
                source.write_text("test addon")
            commands = root / "commands"
            commands.mkdir()
            (commands / "uname").write_text("#!/bin/sh\nprintf '%s\\n' test-kernel\n")
            (commands / "uname").chmod(0o755)
            (commands / "unshare").write_text("#!/bin/sh\necho 'unexpected namespace operation' >&2\nexit 1\n")
            (commands / "unshare").chmod(0o755)
            if copy_fails:
                (commands / "cp").write_text("#!/bin/sh\necho 'test copy failure' >&2\nexit 1\n")
                (commands / "cp").chmod(0o755)
            if stop:
                (root / "selective-os-reset").write_text("previous reset")
                first_boot.touch()
                (addon_dir / "firstboot.addon.efi").write_text("previous addon")

            script = RESET.replace('"$EUID" = "0"', '"0" = "0"')
            for path in ("/selective-os-reset", "/boot/", "/oem/", "/flatcar-backup"):
                script = script.replace(path, f"{root}{path}")
            script = script.replace("/etc/machine-id", str(root / "machine-id"))
            (root / "reset").write_text(script)
            result = subprocess.run(
                ["bash", str(root / "reset"), *options, *(["--stop"] if stop else [])],
                env={**os.environ, "PATH": f"{commands}:" + os.environ["PATH"]},
                capture_output=True,
                text=True,
                check=False,
            )
            state = {
                name: path.read_text()
                for name, path in {
                    "reset": root / "selective-os-reset",
                    "first_boot": first_boot,
                    "addon": addon_dir / "firstboot.addon.efi",
                    "grub": root / "oem/grub.cfg",
                    "config": root / "oem/config.ign",
                    "backup": root / "flatcar-backup/sentinel",
                }.items()
                if path.is_file()
            }
            return result, state

    def test_failed_addon_restore_does_not_stage_reset(self) -> None:
        """Missing templates and failed copies leave no reset markers."""
        for template, copy_fails, error in (
            (False, False, "Firstboot addon template not found"),
            (True, True, "test copy failure"),
        ):
            with self.subTest(template=template, copy_fails=copy_fails):
                result, state = self.run_reset(template=template, copy_fails=copy_fails)
                assert result.returncode != 0
                assert error in result.stderr
                assert state == {}
                assert "Staged OS reset" not in result.stdout

    def test_successful_reset_stages_expected_state(self) -> None:
        """UKI restores its addon; legacy boot still stages without one."""
        for uki in (False, True):
            with self.subTest(uki=uki):
                result, state = self.run_reset(uki=uki, template=uki)
                assert result.returncode == 0, result.stderr
                assert "reset" in state
                assert "first_boot" in state
                assert state.get("addon") == ("test addon" if uki else None)

    def test_stop_removes_reset_markers_and_addon(self) -> None:
        """Stopping a pending reset removes its UKI addon as well."""
        result, state = self.run_reset(stop=True)
        assert result.returncode == 0, result.stderr
        assert state == {}

    def test_uki_rejects_grub_options_before_changing_state(self) -> None:
        """Unsupported options preserve existing provisioning and backup files."""
        for option in (("--ignition-url", "https://example.invalid/config.ign"), ("--keep-machine-id",)):
            for backup in ((), ("--backup",)):
                with self.subTest(option=option, backup=backup):
                    result, state = self.run_reset(options=(*backup, *option))
                    assert result.returncode != 0
                    assert "not supported in UKI mode" in result.stderr
                    assert state == {
                        "grub": "original grub\n",
                        "config": "original config\n",
                        "backup": "original backup\n",
                    }

    def test_legacy_boot_still_accepts_grub_options(self) -> None:
        """GRUB reset options continue to set the requested kernel parameters."""
        for option, parameter in (
            (("--ignition-url", "https://example.invalid/config.ign"), "ignition.config.url=https://example.invalid/"),
            (("--keep-machine-id",), "systemd.machine_id=0123456789abcdef0123456789abcdef"),
        ):
            with self.subTest(option=option):
                result, state = self.run_reset(uki=False, template=False, options=option)
                assert result.returncode == 0, result.stderr
                assert parameter in state["grub"]
                assert "reset" in state
                assert "first_boot" in state
                assert state["backup"] == "original backup\n"


if __name__ == "__main__":
    unittest.main(verbosity=2)
