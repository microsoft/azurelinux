# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.
"""Submit PR package validation to Control Tower and wait for its verdict."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import client as ct
import package_build
import package_result


def build_request(
    environment: str,
    components: list[str],
    *,
    commit_sha: str,
    result_file: Path | None = None,
) -> package_build.ScenarioRequest:
    """Build the PR-validation package scenario request."""
    if not re.fullmatch(r"[0-9a-fA-F]{40}", commit_sha):
        raise ValueError("commit_sha must be exactly 40 hexadecimal characters")

    payload: package_build.ScenarioPayload = {
        "environment": environment,
        "packages": components,
        "commitSha": commit_sha,
    }

    return package_build.ScenarioRequest(
        context="pr-validation",
        path=ct.PR_VALIDATION_PATH,
        payload=payload,
        status_path=ct.PR_VALIDATION_PATH,
        result_file=result_file,
    )


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Submit a PR-validation package-build job to the Control Tower service.",
    )
    parser.add_argument(
        "--api-audience",
        required=True,
        help="Entra ID audience URI (e.g. api://<client-id>)",
    )
    parser.add_argument(
        "--api-base-url",
        required=True,
        help="Base URL of the Control Tower service",
    )
    parser.add_argument(
        "--changed-components-file",
        required=True,
        type=Path,
        help="Path to the raw JSON output of 'azldev component changed -a -O json'.",
    )
    parser.add_argument(
        "--environment",
        required=True,
        help="Distro-config RPM build-environment name (e.g. '4.0').",
    )
    parser.add_argument(
        "--commit-sha",
        required=True,
        help="Pinned source commit to build and test.",
    )
    parser.add_argument(
        "--defer-result",
        action="store_true",
        help="Defer the verdict to the pipeline's PR check failures step.",
    )
    parser.add_argument(
        "--poll-timeout-seconds",
        type=int,
        default=600,
        help="Maximum time to wait for the job to reach a terminal status (default: 600).",
    )
    return parser.parse_args()


def main() -> None:
    """Submit a PR-validation package build for the changed components."""
    args = _parse_args()
    result_file = package_result.result_path() if args.defer_result else None
    components = package_build.load_build_components(args.changed_components_file)
    if not components:
        print("No components need a rebuild -- skipping PR-validation submission.")
        if result_file:
            package_result.write(result_file, "no-work")
        return

    package_build.submit_and_monitor(
        api_audience=args.api_audience,
        api_base_url=args.api_base_url,
        request=build_request(
            args.environment,
            components,
            commit_sha=args.commit_sha,
            result_file=result_file,
        ),
        poll_timeout_seconds=args.poll_timeout_seconds,
        wait_for_completion=True,
    )


if __name__ == "__main__":
    main()
