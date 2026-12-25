# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.
"""Shared mechanics for Control Tower package-build entry points."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import TYPE_CHECKING

import client as ct

if TYPE_CHECKING:
    from pathlib import Path

type ScenarioPayload = ct.JsonObject


@dataclass(frozen=True, slots=True)
class ScenarioRequest:
    """Describe one caller-selected Control Tower scenario request."""

    context: str
    path: str
    payload: ScenarioPayload


def _accept_submission(
    response: ct.JsonObject,
    request: ScenarioRequest,
    *,
    base_url: str,
) -> str:
    """Validate a submission response and return its pollable job ID."""
    if request.path != ct.PR_VALIDATION_PATH:
        print(f"{request.context} response:")
        print(json.dumps(response, indent=2, default=str))
        job_id = response.get("jobId")
        if isinstance(job_id, str) and job_id:
            return job_id
        raise RuntimeError(
            f"Control Tower '{request.context}' response did not include a 'jobId'. Cannot confirm job acceptance."
        )

    workflow = response.get("workflow")
    raw_job_id = workflow.get("jobId") if isinstance(workflow, dict) else None
    if not isinstance(raw_job_id, str) or not re.fullmatch(
        r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", raw_job_id, re.IGNORECASE
    ):
        raise RuntimeError(
            "Control Tower 'pr-validation' returned malformed workflow.jobId; expected a canonical UUID."
        )

    expected_path = f"/workflow/{raw_job_id}"
    workflow_link = response.get("workflowLink")
    if workflow_link != expected_path:
        print(
            "##[warning]Control Tower 'pr-validation' returned an unexpected "
            f"'workflowLink'; using the canonical route {expected_path!r}.",
            flush=True,
        )
    print(f"Control Tower workflow: {base_url}{expected_path}", flush=True)
    return raw_job_id


def load_build_components(path: Path) -> list[str]:
    """Load components that were added or changed from an azldev change-set."""
    known_change_types = {"added", "changed", "unchanged", "deleted"}
    build_change_types = {"added", "changed"}

    try:
        raw = path.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"##[error]Failed to read --changed-components-file {path!s}: {exc}")
        raise SystemExit(1) from exc

    try:
        entries = json.loads(raw)
    except json.JSONDecodeError as exc:
        print(f"##[error]--changed-components-file {path!s} is not valid JSON: {exc}")
        raise SystemExit(1) from exc

    if not isinstance(entries, list):
        print(
            f"##[error]--changed-components-file {path!s} top-level value "
            f"must be a JSON array (got {type(entries).__name__})."
        )
        raise SystemExit(1)

    components: list[str] = []
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            print(
                f"##[error]--changed-components-file {path!s} entry {index} "
                f"must be a JSON object (got {type(entry).__name__})."
            )
            raise SystemExit(1)

        change_type = entry.get("changeType")
        if change_type not in known_change_types:
            print(
                f"##[error]--changed-components-file {path!s} has an unrecognized "
                f"changeType {change_type!r} (known: {sorted(known_change_types)}); "
                "refusing to guess the build set."
            )
            raise SystemExit(1)
        if change_type in build_change_types:
            component = entry.get("component")
            if not isinstance(component, str) or not component:
                print(
                    f"##[error]--changed-components-file {path!s} entry {index} "
                    f"must contain a non-empty string 'component' for changeType {change_type!r}."
                )
                raise SystemExit(1)
            components.append(component)

    return sorted(set(components))


def _monitor_pr_validation(
    request_context: ct.RequestContext,
    job_id: str,
    poll_timeout_seconds: int,
) -> None:
    """Wait for and enforce the bounded PR-validation verdict."""
    final, timed_out = ct.poll_pr_validation_until_terminal(
        request_context,
        job_id,
        poll_timeout_seconds,
    )
    if timed_out:
        print(
            f"##[error]PR validation job {job_id} did not reach a verdict within "
            f"{poll_timeout_seconds}s -- failing the check."
        )
        raise SystemExit(1)

    state = final.get("state")
    if state == "passed":
        print(f"Control Tower PR validation job {job_id} passed.")
        return
    if state == "failed":
        print(f"##[error]Control Tower PR validation job {job_id} failed its build or test checks.")
    else:
        print(
            f"##[error]Control Tower PR validation job {job_id} failed because of an infrastructure or workflow error."
        )
    raise SystemExit(1)


def submit_and_monitor(
    *,
    api_audience: str,
    api_base_url: str,
    request: ScenarioRequest,
    poll_timeout_seconds: int,
    wait_for_completion: bool,
) -> None:
    """Submit one package-build scenario and monitor its initial status."""
    if poll_timeout_seconds <= 0:
        print("##[error]--poll-timeout-seconds must be a positive integer.")
        raise SystemExit(2)

    print(f"Calling Control Tower '{request.context}' endpoint...")
    print("Payload:")
    print(json.dumps(request.payload, indent=2))

    base_url = api_base_url.rstrip("/")
    request_context = ct.make_request_context(base_url, api_audience)

    try:
        build_response = ct.post_scenario(
            request_context,
            request.path,
            request.payload,
            context=request.context,
        )
        job_id = _accept_submission(build_response, request, base_url=base_url)
        print(f"Polling job {job_id} for up to {poll_timeout_seconds}s for a terminal status...")
        if request.path == ct.PR_VALIDATION_PATH:
            _monitor_pr_validation(request_context, job_id, poll_timeout_seconds)
            return
        final, timed_out = ct.poll_until_terminal(
            request_context,
            job_id,
            poll_timeout_seconds,
        )
    except RuntimeError as exc:
        print(f"##[error]{exc}")
        raise SystemExit(1) from exc

    if timed_out:
        last_status = final.get("status", "Unknown")
        if wait_for_completion:
            print(
                f"##[error]Job {job_id} did not reach a terminal state within "
                f"{poll_timeout_seconds}s (last status '{last_status}') -- failing the check."
            )
            raise SystemExit(1)
        print(
            f"Job {job_id} still in non-terminal status '{last_status}' "
            f"after {poll_timeout_seconds}s -- build accepted. "
            "Monitor progress in the Control Tower UI."
        )
        return

    ct.print_final_status(final)

    if final.get("status") == ct.SUCCESS_STATUS:
        print(f"Control Tower build job {job_id} completed successfully.")
        return

    ct.report_failure(final)
    raise SystemExit(1)
