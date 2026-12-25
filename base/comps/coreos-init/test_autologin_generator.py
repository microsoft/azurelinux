# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.
# ruff: noqa: INP001 -- Executed directly by RPM %check, not imported as a package.
"""Exercise the packaged autologin generator with isolated host inputs."""

from __future__ import annotations

import os
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

GENERATOR = Path(sys.argv.pop(1)).read_text()


class AutologinGeneratorTests(unittest.TestCase):
    """Check user selection, opt-in behavior, and error propagation."""

    def run_generator(
        self, core_shell: str | None, users: str | None, cmdline: str
    ) -> tuple[subprocess.CompletedProcess[str], dict[str, str]]:
        """Run the complete generator against a temporary passwd and console."""
        core = f"core:x:500:500::/:{core_shell}" if core_shell else ""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            if users is not None:
                (root / "passwd").write_text((core + "\n" if core else "") + users)
            (root / "cmdline").write_text(cmdline + "\n")
            (root / "active").write_text("ttyS0\n")
            (root / "getent").write_text(
                "#!/bin/sh\n" + ("printf '%s\\n' " + shlex.quote(core) if core else "exit 2") + "\n"
            )
            (root / "getent").chmod(0o755)
            # Redirect host inputs only; execute the complete packaged generator.
            script = GENERATOR.replace("/etc/passwd", str(root / "passwd"))
            script = script.replace("/proc/cmdline", str(root / "cmdline"))
            script = script.replace("/sys/class/tty/console/active", str(root / "active"))
            (root / "generator").write_text(script)
            output = root / "output"
            output.mkdir()
            result = subprocess.run(
                ["bash", str(root / "generator"), str(output), str(output), str(output)],
                env={**os.environ, "PATH": f"{root}:" + os.environ["PATH"]},
                capture_output=True,
                text=True,
                check=False,
            )
            overrides = {str(path.relative_to(output)): path.read_text() for path in output.rglob("*.conf")}
            return result, overrides

    def test_no_eligible_user_exits_successfully(self) -> None:
        """A passwd file with only disabled users produces no overrides."""
        for core_shell in (None, "/sbin/nologin"):
            for cmdline in ("quiet", "flatcar.autologin"):
                with self.subTest(core_shell=core_shell, cmdline=cmdline):
                    result, overrides = self.run_generator(core_shell, "disabled:x:1000:1000::/:/bin/false\n", cmdline)
                    assert result.returncode == 0, result.stderr
                    assert overrides == {}

    def test_empty_user_search_exits_successfully(self) -> None:
        """An empty passwd file is a successful no-op."""
        for cmdline in ("quiet", "flatcar.autologin"):
            with self.subTest(cmdline=cmdline):
                result, overrides = self.run_generator(None, "", cmdline)
                assert result.returncode == 0, result.stderr
                assert overrides == {}

    def test_missing_passwd_file_reports_failure(self) -> None:
        """A failed passwd file open remains a visible error."""
        for core_shell in (None, "/sbin/nologin"):
            for cmdline in ("quiet", "flatcar.autologin"):
                with self.subTest(core_shell=core_shell, cmdline=cmdline):
                    result, overrides = self.run_generator(core_shell, None, cmdline)
                    assert result.returncode != 0
                    assert "passwd" in result.stderr
                    assert "No such file or directory" in result.stderr
                    assert overrides == {}

    def test_existing_user_selection_is_preserved(self) -> None:
        """Core retains priority, with provisioned users as a fallback."""
        users = "disabled:x:1000:1000::/:/bin/false\nalice:x:1001:1001::/:/bin/bash\n"
        for core_shell, expected in (
            ("/bin/bash", "core"),
            ("/sbin/nologin", "alice"),
            (None, "alice"),
        ):
            with self.subTest(core_shell=core_shell):
                result, overrides = self.run_generator(core_shell, users, "flatcar.autologin")
                assert result.returncode == 0, result.stderr
                assert set(overrides) == {
                    "getty@.service.d/10-autologin.conf",
                    "serial-getty@.service.d/10-autologin.conf",
                    "emergency.service.d/10-autologin.conf",
                }
                for unit in ("getty@.service", "serial-getty@.service"):
                    contents = overrides[f"{unit}.d/10-autologin.conf"]
                    assert f"--autologin {expected} " in contents
                    assert "$TERM" in contents
                assert "login -f root" in overrides["emergency.service.d/10-autologin.conf"]

    def test_eligible_user_without_opt_in_emits_no_overrides(self) -> None:
        """An eligible user alone does not enable autologin."""
        result, overrides = self.run_generator("/sbin/nologin", "alice:x:1000:1000::/:/bin/bash\n", "quiet")
        assert result.returncode == 0, result.stderr
        assert overrides == {}


if __name__ == "__main__":
    unittest.main(verbosity=2)
