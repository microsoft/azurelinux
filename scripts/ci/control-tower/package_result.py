# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.
"""Hand off a package verdict to the final, uncredentialed Azure Pipelines step."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import quote

# Only the polling step needs CT. The standalone summary also runs if pip failed.
if TYPE_CHECKING or __name__ != "__main__":
    import client as ct
    import requests
    from azure.core.exceptions import AzureError


def result_path() -> Path:
    """Scope the handoff to this job attempt, including retries on the same agent."""
    name = f"pr-check-{os.environ['SYSTEM_JOBID']}-{os.environ['SYSTEM_JOBATTEMPT']}.json"
    return Path(os.environ["AGENT_TEMPDIRECTORY"]) / name


def write(path: Path, outcome: str, issues: list[str] | None = None) -> None:
    """Replace the last complete checkpoint without exposing a partial write."""
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps({"outcome": outcome, "issues": issues or []}), encoding="utf-8")
    temp.replace(path)


def _url(value: object) -> str:
    if (
        isinstance(value, str)
        and re.fullmatch(r"(?i:https)://[A-Za-z0-9.-]+(?::[0-9]+)?/[^\s\\]*", value)
        and "##" not in value
    ):
        return value
    return ""


def _workflow_url(base_url: str, job_id: str, response: ct.JsonObject) -> str:
    """Prefer the service's UI link; earlier deployments only provide the job ID."""
    return _url(response.get("workflowUrl")) or f"{base_url}/workflow/{quote(job_id, safe='')}"


def workflow_link(base_url: str, job_id: str, response: ct.JsonObject) -> str:
    """Label the workflow once in the summary header."""
    return f"Control Tower workflow {job_id}: {_workflow_url(base_url, job_id, response)}"


def _details(context: ct.RequestContext, path: str) -> object:
    try:
        return ct.get_failure_details(context, path)
    except (requests.RequestException, AzureError, RuntimeError, ValueError) as exc:
        print(f"##[warning]Could not read {path}: {ct.lookup_error(exc)}")
        return None


def failure(path: Path, context: ct.RequestContext, job_id: str, status: ct.JsonObject, reason: str) -> None:
    """Record the failure before attempting optional, independent diagnostic reads."""
    workflow_url = _workflow_url(context.base_url, job_id, status)
    issues = [
        workflow_link(context.base_url, job_id, status),
        f"{reason}: {status.get('errorMessage') or 'See workflow logs'}",
    ]
    issues.extend(
        f"Task {task.get('taskName') or task.get('taskId')}: {task.get('status')}" for task in ct.failed_tasks(status)
    )
    write(path, "failed", issues)

    koji = _details(context, ct.koji_results_path(job_id))
    tasks = koji.get("buildTasks") if isinstance(koji, dict) else None
    if isinstance(tasks, list):
        for task in tasks:
            info = task.get("kojiInfo") if isinstance(task, dict) else None
            if not isinstance(info, dict) or str(info.get("kojiTaskStatus")).lower() not in (
                "failed",
                "canceled",
                "cancelled",
            ):
                continue
            issues.append(
                f"Koji task {info.get('kojiTaskNumber')} ({info.get('componentName') or 'Build'}) "
                f"{info['kojiTaskStatus']}: {_url(info.get('kojiTaskUrl')) or workflow_url}"
            )

    runs = _details(context, f"/api/Artifacts/validation-runs?workflowJobId={quote(job_id, safe='')}")
    if isinstance(runs, list):
        for run in runs:
            if not isinstance(run, dict):
                continue
            summary = str(run.get("failureSummary") or "").strip()
            if not summary and str(run.get("runStatus")).lower() not in (
                "failed",
                "error",
                "cancelled",
                "canceled",
                "timedout",
            ):
                continue
            package = run.get("componentName") or run.get("componentId")
            issues.append(
                f"Validation run {run.get('runId')} ({package}, {run.get('executionArchitecture')}) "
                f"failed: {summary[:240] or run.get('runStatus')}: {workflow_url}"
            )
    write(path, "failed", issues)


def report(path: Path) -> int:
    """Only explicit success and an empty build set may pass the deferred gate."""
    try:
        result = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        result = None

    match result:
        case {"outcome": "passed" | "no-work", "issues": []}:
            print("No package validation failures.")
            return 0
        case {"outcome": "failed" | "rejected" | "pending", "issues": [_, *_] as issues}:
            if result["outcome"] == "pending":
                issues = [*issues, "Package validation stopped before reporting a verdict."]
        case _:
            issues = ["Missing or invalid package result. Check the preceding setup, source and validation steps."]

    for issue in issues:
        # CT diagnostics can include text from the PR. Keep each issue a single ADO command.
        line = " ".join(str(issue).split())
        line = re.sub(r"[\x00-\x1f\x7f]", "", line).replace("##", "# # ").replace("%", "%AZP25")
        print(f"##vso[task.logissue type=error]{line[:2000]}")
    return 1


if __name__ == "__main__":
    raise SystemExit(report(result_path()))
