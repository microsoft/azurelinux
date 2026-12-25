# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.
"""Contract tests for Control Tower package-build entry points."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import Mock

import package_build
import pytest
import run_official_package_build
import run_scratch_package_build


@pytest.fixture
def lifecycle_mocks(monkeypatch: pytest.MonkeyPatch) -> tuple[Mock, Mock, Mock, Mock]:
    """Replace package-build authentication and transport dependencies."""
    post_scenario = Mock(return_value={"jobId": "job-id"})
    poll_until_terminal = Mock(return_value=({"status": package_build.ct.SUCCESS_STATUS}, False))
    print_final_status = Mock()
    report_failure = Mock()

    monkeypatch.setattr(package_build.ct, "make_credential", Mock(return_value=object()), raising=False)
    monkeypatch.setattr(package_build.ct, "get_token", Mock(return_value="token"))
    monkeypatch.setattr(package_build.ct, "make_session", Mock(return_value=object()))
    monkeypatch.setattr(package_build.ct, "poll_until_terminal", poll_until_terminal)
    monkeypatch.setattr(
        package_build.ct,
        "poll_pr_validation_until_terminal",
        poll_until_terminal,
    )
    monkeypatch.setattr(package_build.ct, "post_scenario", post_scenario)
    monkeypatch.setattr(package_build.ct, "print_final_status", print_final_status)
    monkeypatch.setattr(package_build.ct, "report_failure", report_failure)

    return post_scenario, poll_until_terminal, print_final_status, report_failure


def _submit(*, wait_for_completion: bool = False) -> None:
    """Call the shared lifecycle with stable test inputs."""
    package_build.submit_and_monitor(
        api_audience="api://control-tower",
        api_base_url="https://control-tower.example/",
        request=package_build.ScenarioRequest(
            context="package-build-test",
            path="/api/Scenario/packages",
            payload={"environment": "4.0", "packages": ["bash"]},
        ),
        poll_timeout_seconds=10,
        wait_for_completion=wait_for_completion,
    )


class TestPackageBuildLifecycle:
    """Verify shared submission and polling behavior."""

    @pytest.mark.usefixtures("lifecycle_mocks")
    def test_uses_pipeline_service_connection(
        self,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """Use the identity authenticated by the enclosing AzureCLI task."""
        make_credential = Mock(return_value=object())
        monkeypatch.setattr(package_build.ct, "make_credential", make_credential)

        _submit()

        make_credential.assert_called_once_with()

    def test_reuses_request_context_for_submission_and_polling(
        self,
        monkeypatch: pytest.MonkeyPatch,
        lifecycle_mocks: tuple[Mock, Mock, Mock, Mock],
    ) -> None:
        """Pass one normalized request context through the full lifecycle."""
        post_scenario, poll_until_terminal, _, _ = lifecycle_mocks
        request_context = object()
        make_request_context = Mock(return_value=request_context)
        monkeypatch.setattr(
            package_build.ct,
            "make_request_context",
            make_request_context,
        )

        _submit()

        make_request_context.assert_called_once_with(
            "https://control-tower.example",
            "api://control-tower",
        )
        assert post_scenario.call_args.args[0] is request_context
        assert poll_until_terminal.call_args.args[0] is request_context

    @pytest.mark.parametrize("job_id", [None, 123])
    def test_missing_or_non_string_job_id_fails(
        self,
        lifecycle_mocks: tuple[Mock, Mock, Mock, Mock],
        job_id: object,
    ) -> None:
        """Reject responses that cannot identify a job to poll."""
        post_scenario, poll_until_terminal, _, _ = lifecycle_mocks
        post_scenario.return_value = {"jobId": job_id}

        with pytest.raises(SystemExit) as exc_info:
            _submit()

        if exc_info.value.code != 1 or poll_until_terminal.called:
            pytest.fail("Invalid job IDs must fail before polling")

    def test_submission_error_fails(self, lifecycle_mocks: tuple[Mock, Mock, Mock, Mock]) -> None:
        """Convert Control Tower submission errors into a failed pipeline step."""
        post_scenario, poll_until_terminal, _, _ = lifecycle_mocks
        post_scenario.side_effect = RuntimeError("submission failed")

        with pytest.raises(SystemExit) as exc_info:
            _submit()

        if exc_info.value.code != 1 or poll_until_terminal.called:
            pytest.fail("Submission errors must fail before polling")

    def test_poll_error_fails(self, lifecycle_mocks: tuple[Mock, Mock, Mock, Mock]) -> None:
        """Convert Control Tower polling errors into a failed pipeline step."""
        _, poll_until_terminal, _, _ = lifecycle_mocks
        poll_until_terminal.side_effect = RuntimeError("poll failed")

        with pytest.raises(SystemExit) as exc_info:
            _submit()

        if exc_info.value.code != 1:
            pytest.fail(f"Unexpected polling-error exit code: {exc_info.value.code!r}")

    def test_terminal_success_returns(self, lifecycle_mocks: tuple[Mock, Mock, Mock, Mock]) -> None:
        """Return successfully after Control Tower reports completion."""
        _, _, print_final_status, report_failure = lifecycle_mocks

        _submit()

        if print_final_status.call_count != 1 or report_failure.called:
            pytest.fail("A successful job must print its status without reporting failure")

    def test_terminal_failure_reports_and_exits(self, lifecycle_mocks: tuple[Mock, Mock, Mock, Mock]) -> None:
        """Report terminal Control Tower failures and fail the pipeline step."""
        _, poll_until_terminal, _, report_failure = lifecycle_mocks
        poll_until_terminal.return_value = ({"status": "Failed"}, False)

        with pytest.raises(SystemExit) as exc_info:
            _submit()

        if exc_info.value.code != 1 or report_failure.call_count != 1:
            pytest.fail("A terminal failure must be reported exactly once")

    @pytest.mark.parametrize(("wait_for_completion", "should_fail"), [(False, False), (True, True)])
    def test_timeout_behavior_depends_on_completion_mode(
        self,
        lifecycle_mocks: tuple[Mock, Mock, Mock, Mock],
        *,
        wait_for_completion: bool,
        should_fail: bool,
    ) -> None:
        """Accept async timeouts but reject completion-gate timeouts."""
        _, poll_until_terminal, _, _ = lifecycle_mocks
        poll_until_terminal.return_value = ({"status": "Running"}, True)

        if should_fail:
            with pytest.raises(SystemExit) as exc_info:
                _submit(wait_for_completion=wait_for_completion)
            if exc_info.value.code != 1:
                pytest.fail(f"Unexpected timeout exit code: {exc_info.value.code!r}")
            return

        _submit(wait_for_completion=wait_for_completion)


class TestBuildComponentLoading:
    """Verify changed-component input validation."""

    @pytest.mark.parametrize("entry", ["bash", {"changeType": "changed"}])
    def test_malformed_build_entry_fails_cleanly(
        self,
        monkeypatch: pytest.MonkeyPatch,
        entry: object,
    ) -> None:
        """Report malformed entries without leaking AttributeError or KeyError."""

        def _read_text(_path: Path, *, encoding: str) -> str:
            if encoding != "utf-8":
                pytest.fail(f"Unexpected changed-components encoding: {encoding}")
            return json.dumps([entry])

        monkeypatch.setattr(Path, "read_text", _read_text)

        with pytest.raises(SystemExit) as exc_info:
            package_build.load_build_components(Path("changed-components.json"))

        if exc_info.value.code != 1:
            pytest.fail(f"Unexpected malformed-entry exit code: {exc_info.value.code!r}")


class TestOfficialPackageBuildRequest:
    """Verify the official package scenario contract."""

    def test_request_uses_official_endpoint_and_minimal_payload(self) -> None:
        """Keep PR-validation controls out of official requests."""
        request = run_official_package_build.build_request("4.0", ["bash", "curl"])
        expected = package_build.ScenarioRequest(
            context="official-package-build",
            path="/api/Scenario/official/packages",
            payload={
                "environment": "4.0",
                "packages": ["bash", "curl"],
            },
        )

        if request != expected:
            pytest.fail(f"Unexpected official package-build request: {request!r}")

    def test_pull_request_build_is_rejected(self) -> None:
        """Prevent unmerged code from producing official artifacts."""
        with pytest.raises(SystemExit) as exc_info:
            run_official_package_build.validate_build_reason("PullRequest")

        if exc_info.value.code != 1:
            pytest.fail(f"Unexpected official PR rejection exit code: {exc_info.value.code!r}")


class TestPrValidationPackageBuildRequest:
    """Verify the PR-validation package scenario contract."""

    @pytest.mark.parametrize("workflow_link", [None, "/workflow/other"])
    def test_nested_job_id_and_canonical_workflow_link_are_used(
        self,
        lifecycle_mocks: tuple[Mock, Mock, Mock, Mock],
        capsys: pytest.CaptureFixture[str],
        workflow_link: str | None,
    ) -> None:
        """Accept the nested UUID and use a canonical CT route for display."""
        job = "e78e829b-80bd-4359-911f-084d434fa976"
        post, poll, _, _ = lifecycle_mocks
        post.return_value = {
            "workflow": {"jobId": job},
            "workflowLink": workflow_link or f"/workflow/{job}",
        }
        poll.return_value = (
            {
                "jobId": job,
                "workflowLink": f"/workflow/{job}",
                "state": "passed",
            },
            False,
        )
        package_build.submit_and_monitor(
            api_audience="api://control-tower",
            api_base_url="https://ct.example/",
            request=run_scratch_package_build.build_request("4.0", ["bash"], commit_sha="a" * 40),
            poll_timeout_seconds=10,
            wait_for_completion=True,
        )

        poll.assert_called_once_with(post.call_args.args[0], job, 10)
        output = capsys.readouterr().out
        assert f"Control Tower workflow: https://ct.example/workflow/{job}" in output
        assert f"PR validation job {job} passed" in output
        assert '"workflow":' not in output
        assert ("##[warning]" in output) is (workflow_link is not None)

    @pytest.mark.parametrize("job_id", ["not-a-uuid", "e78e829b80bd4359911f084d434fa976", ""])
    def test_malformed_nested_job_id_fails_before_polling(
        self,
        lifecycle_mocks: tuple[Mock, Mock, Mock, Mock],
        capsys: pytest.CaptureFixture[str],
        job_id: str,
    ) -> None:
        """Reject missing and malformed PR-validation workflow job IDs clearly."""
        post_scenario, poll_until_terminal, _, _ = lifecycle_mocks
        post_scenario.return_value = {
            "workflow": {"jobId": job_id},
            "workflowLink": f"/workflow/{job_id}",
        }

        with pytest.raises(SystemExit) as exc_info:
            package_build.submit_and_monitor(
                api_audience="api://control-tower",
                api_base_url="https://ct.example/",
                request=run_scratch_package_build.build_request(
                    "4.0",
                    ["bash"],
                    commit_sha="a" * 40,
                ),
                poll_timeout_seconds=10,
                wait_for_completion=True,
            )

        assert exc_info.value.code == 1
        assert "malformed workflow.jobId; expected a canonical UUID" in capsys.readouterr().out
        poll_until_terminal.assert_not_called()

    @pytest.mark.parametrize("environment", ["4.0", "other-environment"])
    def test_request_pins_pr_head_and_changed_packages(self, environment: str) -> None:
        """Send only the configured environment, PR commit and changed packages."""
        request = run_scratch_package_build.build_request(
            environment,
            ["bash", "curl"],
            commit_sha="0123456789abcdef0123456789abcdef01234567",
        )
        expected = package_build.ScenarioRequest(
            context="pr-validation",
            path="/api/Scenario/pr-validation",
            payload={
                "environment": environment,
                "packages": ["bash", "curl"],
                "commitSha": "0123456789abcdef0123456789abcdef01234567",
            },
        )

        assert request == expected

    @pytest.mark.parametrize("commit_sha", ["a" * 39, "a" * 41, "g" * 40, "a" * 40 + "\n"])
    def test_request_rejects_non_40_hex_commit_sha(self, commit_sha: str) -> None:
        """Reject source revisions that do not match the authoritative API contract."""
        with pytest.raises(ValueError, match="40 hexadecimal"):
            run_scratch_package_build.build_request("4.0", ["bash"], commit_sha=commit_sha)

    @pytest.mark.parametrize(
        ("state", "message"),
        [
            ("failed", "failed its build or test checks"),
            ("error", "infrastructure or workflow error"),
        ],
    )
    def test_terminal_pr_validation_failures_exit(
        self,
        lifecycle_mocks: tuple[Mock, Mock, Mock, Mock],
        capsys: pytest.CaptureFixture[str],
        state: str,
        message: str,
    ) -> None:
        """Map failed and error verdicts to different blocking failures."""
        job_id = "e78e829b-80bd-4359-911f-084d434fa976"
        post_scenario, poll_until_terminal, print_final_status, report_failure = lifecycle_mocks
        post_scenario.return_value = {
            "workflow": {"jobId": job_id},
            "workflowLink": f"/workflow/{job_id}",
        }
        poll_until_terminal.return_value = (
            {
                "jobId": job_id,
                "workflowLink": f"/workflow/{job_id}",
                "state": state,
                "reason": "untrusted service detail",
            },
            False,
        )

        with pytest.raises(SystemExit, match="1"):
            package_build.submit_and_monitor(
                api_audience="api://control-tower",
                api_base_url="https://ct.example/",
                request=run_scratch_package_build.build_request(
                    "4.0",
                    ["bash"],
                    commit_sha="a" * 40,
                ),
                poll_timeout_seconds=10,
                wait_for_completion=True,
            )

        output = capsys.readouterr().out
        assert message in output
        assert "untrusted service detail" not in output
        print_final_status.assert_not_called()
        report_failure.assert_not_called()

    def test_pr_validation_timeout_always_exits(
        self,
        lifecycle_mocks: tuple[Mock, Mock, Mock, Mock],
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """A PR verdict gate cannot accept a timeout as an asynchronous pass."""
        job_id = "e78e829b-80bd-4359-911f-084d434fa976"
        post_scenario, poll_until_terminal, _, _ = lifecycle_mocks
        post_scenario.return_value = {
            "workflow": {"jobId": job_id},
            "workflowLink": f"/workflow/{job_id}",
        }
        poll_until_terminal.return_value = (
            {
                "jobId": job_id,
                "workflowLink": f"/workflow/{job_id}",
                "state": "running",
            },
            True,
        )

        with pytest.raises(SystemExit, match="1"):
            package_build.submit_and_monitor(
                api_audience="api://control-tower",
                api_base_url="https://ct.example/",
                request=run_scratch_package_build.build_request(
                    "4.0",
                    ["bash"],
                    commit_sha="a" * 40,
                ),
                poll_timeout_seconds=10,
                wait_for_completion=False,
            )

        assert "did not reach a verdict" in capsys.readouterr().out
