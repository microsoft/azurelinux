#!/usr/bin/env python3
# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.

"""Disposable live-pipeline probe; not part of PR 20574."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import textwrap


ROOT = Path(__file__).resolve().parents[2]
FIX = "8405b841629150dd01c7dffc82a7dd0f9a570972"
BASELINE = "90b770603095b8d27eb24e584e069c4f50fc1161"
TEMPLATE = ".pipelines/templates/PackageBuild.yml"
HELPER = "toolkit/scripts/redact_env_values.py"


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], text=True)


def redaction_script(template):
    lines = template.splitlines()
    end = next(
        i for i, line in enumerate(lines)
        if line.strip() == 'displayName: "Redact forwarded check variables from logs"'
    )
    start = max(
        i for i, line in enumerate(lines[:end])
        if line.strip() == "- bash: |"
    )
    stop = next(
        i for i in range(start + 1, end)
        if lines[i].strip() and not lines[i].startswith(" " * 10)
    )
    return textwrap.dedent("\n".join(lines[start + 1:stop])) + "\n"


def run_case(script, names, values, content):
    with tempfile.TemporaryDirectory(prefix="optional-check-env-") as directory:
        root = Path(directory)
        helper = root / HELPER
        helper.parent.mkdir(parents=True)
        shutil.copyfile(ROOT / HELPER, helper)
        logs = [
            root / "build/logs/fixture.log",
            root / "build/pkg_artifacts/fixture.log",
        ]
        for log in logs:
            log.parent.mkdir(parents=True)
            log.write_text(content, encoding="utf-8")
        rendered = script.replace(
            "${{ join(' ', parameters.checkEnvPassthrough) }}", " ".join(names)
        ).replace("${{ parameters.buildRepoRoot }}", str(root))
        path = root / "redact.sh"
        path.write_text(rendered, encoding="utf-8")
        environment = dict(os.environ)
        for name in ("PIP_INDEX_URL", "FOO", "BAR", "EMPTY"):
            environment.pop(name, None)
        environment.update(values)
        result = subprocess.run(
            ["bash", "--noprofile", "--norc", str(path)],
            env=environment, capture_output=True, text=True, check=True,
        )
        return result.stdout + result.stderr, [
            log.read_text(encoding="utf-8") for log in logs
        ]


def main():
    paths = [TEMPLATE, HELPER, ".pipelines/templates/PipAuthenticateCheckFeed.yml"]
    assert not git("diff", FIX, "HEAD", "--", *paths), "Production files differ from PR fix"
    assert os.environ["FOO"] == "$(FOO)", "ADO must supply an unresolved optional macro"
    index = os.environ["PIP_INDEX_URL"]
    assert index == "https://fixture:synthetic-password-not-a-credential@example.invalid/simple/"
    content = f"url={index}\npassword=synthetic-password-not-a-credential\n"
    scrubbed = "url=***\npassword=***\n"
    fixed = redaction_script((ROOT / TEMPLATE).read_text(encoding="utf-8"))
    baseline = redaction_script(git("show", f"{BASELINE}:{TEMPLATE}"))
    evidence = []

    output, logs = run_case(
        baseline, ["PIP_INDEX_URL", "FOO"],
        {"PIP_INDEX_URL": index, "FOO": os.environ["FOO"]}, content,
    )
    assert all(log == content for log in logs)
    assert "cannot redact" in output and "FOO" in output
    evidence.append({"case": "baseline reproduces blocked redaction", "passed": True})

    for label, missing in (
        ("unresolved", {"FOO": os.environ["FOO"]}),
        ("empty", {"FOO": ""}),
        ("unset", {}),
    ):
        output, logs = run_case(
            fixed, ["PIP_INDEX_URL", "FOO"], {"PIP_INDEX_URL": index, **missing}, content,
        )
        assert all(log == scrubbed for log in logs), label
        assert "cannot redact" not in output and index not in output
        evidence.append({"case": f"valid index plus {label} FOO", "passed": True})

    output, logs = run_case(
        fixed, ["PIP_INDEX_URL", "BAR"],
        {"PIP_INDEX_URL": "$(PIP_INDEX_URL)", "BAR": index}, content,
    )
    assert all(log == scrubbed for log in logs)
    evidence.append({"case": "missing index plus available generic variable", "passed": True})

    for names, values in (
        (["FOO", "EMPTY"], {"FOO": os.environ["FOO"], "EMPTY": ""}),
        ([], {}),
    ):
        output, logs = run_case(fixed, names, values, "ordinary build output\n")
        assert logs == ["ordinary build output\n"] * 2
        assert "Redacted forwarded" not in output and "cannot redact" not in output
        evidence.append({"case": f"no available values: {names}", "passed": True})

    output, logs = run_case(fixed, ["PIP_INDEX_URL"], {"PIP_INDEX_URL": index}, content)
    assert all(log == scrubbed for log in logs)
    evidence.append({"case": "available index only", "passed": True})
    destination = Path(os.environ["VALIDATION_OUTPUT"])
    destination.mkdir(parents=True, exist_ok=True)
    report = {
        "production_commit": FIX,
        "baseline_commit": BASELINE,
        "validation_commit": git("rev-parse", "HEAD").strip(),
        "production_files_unchanged": True,
        "real_ado_unresolved_macro": True,
        "real_sudo_and_redactor": True,
        "cases": evidence,
    }
    (destination / "validation.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (destination / "scrubbed-fixture.log").write_text(scrubbed, encoding="utf-8")
    for case in evidence:
        print(f"PASS: {case['case']}")
    print(f"PASS: {len(evidence)} cases; both log directories checked; no real credentials used.")


if __name__ == "__main__":
    main()
