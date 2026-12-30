# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.
"""Shared mechanics for Control Tower package-build entry points."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import TYPE_CHECKING

import client as ct
import package_result
import requests
from azure.core.exceptions import AzureError

if TYPE_CHECKING:
    from pathlib import Path

type ScenarioPayload = ct.JsonObject


@dataclass(frozen=True, slots=True)
class ScenarioRequest:
    """Describe one caller-selected Control Tower scenario request."""

    context: str
    path: str
    payload: ScenarioPayload
    status_path: str = ct.DEFAULT_STATUS_PATH
    result_file: Path | None = None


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


def _submit(context: ct.RequestContext, request: ScenarioRequest) -> tuple[str, ct.JsonObject]:
    print(f"Calling Control Tower '{request.context}' endpoint...")
    if request.result_file is None:
        print("Payload:")
        print(json.dumps(request.payload, indent=2))

    build_response = ct.post_scenario(context, request.path, request.payload, context=request.context)
    if request.result_file is None:
        print(f"{request.context} response:")
        print(json.dumps(build_response, indent=2, default=str))
    job_id = build_response.get("jobId")
    if not isinstance(job_id, str) or not job_id:
        raise RuntimeError(
            f"Control Tower '{request.context}' response did not include a valid 'jobId'. "
            "Cannot confirm job acceptance."
        )
    return job_id, build_response


def submit_and_monitor(
    *,
    api_audience: str,
    api_base_url: str,
    request: ScenarioRequest,
    poll_timeout_seconds: int,
    wait_for_completion: bool,
) -> None:
    """Submit and poll once, then report inline or hand off to the final pipeline step."""
    if poll_timeout_seconds <= 0:
        print("##[error]--poll-timeout-seconds must be a positive integer.")
        raise SystemExit(2)

    base_url = api_base_url.rstrip("/")
    request_context = ct.make_request_context(base_url, api_audience)
    result_file = request.result_file
    try:
        job_id, build_response = _submit(request_context, request)
    except RuntimeError as exc:
        if result_file and isinstance(exc, ct.SubmissionRejectedError):
            package_result.write(result_file, "rejected", [str(exc)])
            return
        print(f"##[error]{exc}")
        raise SystemExit(1) from exc

    if result_file:
        workflow = package_result.workflow_link(base_url, job_id, build_response)
        package_result.write(result_file, "pending", [workflow])
        print(workflow, flush=True)
    print(f"Polling job {job_id} for up to {poll_timeout_seconds}s for a terminal status...")
    try:
        final, timed_out = ct.poll_until_terminal(
            request_context,
            job_id,
            poll_timeout_seconds,
            status_path=request.status_path,
        )
    except (RuntimeError, requests.RequestException, AzureError) as exc:
        if result_file:
            reason = f"Polling failed: {str(exc) or type(exc).__name__}"
            package_result.failure(result_file, request_context, job_id, build_response, reason)
            return
        print(f"##[error]{exc}")
        raise SystemExit(1) from exc

    if result_file:
        if not timed_out and final.get("status") == ct.SUCCESS_STATUS:
            package_result.write(result_file, "passed")
        else:
            reason = f"Timed out after {poll_timeout_seconds}s" if timed_out else str(final.get("status") or "Unknown")
            package_result.failure(result_file, request_context, job_id, build_response | final, reason)
        return

    _report_inline(job_id, final, poll_timeout_seconds, timed_out=timed_out, wait_for_completion=wait_for_completion)


def _report_inline(
    job_id: str, final: ct.JsonObject, poll_timeout_seconds: int, *, timed_out: bool, wait_for_completion: bool
) -> None:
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
