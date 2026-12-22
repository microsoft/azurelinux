# Copyright (c) Microsoft Corporation.
# Licensed under the MIT License.
"""Contract tests for Control Tower package-build entry points."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import package_build
import package_result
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
    monkeypatch.setattr(package_build.ct, "post_scenario", post_scenario)
    monkeypatch.setattr(package_build.ct, "print_final_status", print_final_status)
    monkeypatch.setattr(package_build.ct, "report_failure", report_failure)

    return post_scenario, poll_until_terminal, print_final_status, report_failure


def _submit(
    *,
    wait_for_completion: bool = False,
    path: str = "/api/Scenario/packages",
    status_path: str = package_build.ct.DEFAULT_STATUS_PATH,
    result_file: Path | None = None,
) -> None:
    """Call the shared lifecycle with stable test inputs."""
    package_build.submit_and_monitor(
        api_audience="api://control-tower",
        api_base_url="https://control-tower.example/",
        request=package_build.ScenarioRequest(
            context="package-build-test",
            path=path,
            payload={"environment": "4.0", "packages": ["bash"]},
            status_path=status_path,
            result_file=result_file,
        ),
        poll_timeout_seconds=10,
        wait_for_completion=wait_for_completion,
    )


class TestPackageBuildLifecycle:
    """Verify shared submission and polling behavior."""

    @pytest.mark.parametrize("status", ["Failed", "Cancelled", "Running", "Completed"])
    def test_deferred_gate(
        self,
        lifecycle_mocks: tuple[Mock, Mock, Mock, Mock],
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        status: str,
    ) -> None:
        """Only the summary step reports job failures and timeouts."""
        result = tmp_path / "verdict.json"
        _, poll, _, report_failure = lifecycle_mocks
        poll.return_value = ({"status": status, "errorMessage": "tmt/unit-tests: 2 failed"}, status == "Running")
        details = Mock(side_effect=RuntimeError("unavailable"))
        monkeypatch.setattr(package_build.ct, "get_failure_details", details)
        _submit(result_file=result, wait_for_completion=True)
        report_failure.assert_not_called()
        assert "##[error]" not in capsys.readouterr().out
        if status == "Completed":
            assert package_result.report(result) == 0
            details.assert_not_called()
        else:
            assert package_result.report(result) == 1
            output = capsys.readouterr().out
            assert "https://control-tower.example/workflow/job-id" in output
            assert ("Timed out" if status == "Running" else "tmt/unit-tests: 2 failed") in output

    @pytest.mark.parametrize("with_urls", [True, False])
    def test_deferred_issue_links(
        self,
        *,
        with_urls: bool,
        lifecycle_mocks: tuple[Mock, Mock, Mock, Mock],
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """Show failed tasks and completed runs with failing suites; keep service text inert."""
        result = tmp_path / "verdict.json"
        post, poll, _, _ = lifecycle_mocks
        post.return_value = {"jobId": "job-id"}
        poll.return_value = ({"status": "Failed", "errorMessage": "bad\n##vso[task.complete result=Succeeded]"}, False)
        koji = {
            "kojiTaskNumber": 42,
            "kojiTaskStatus": "Failed",
            "componentName": "bash",
        }
        if with_urls:
            post.return_value["workflowUrl"] = "https://ct.example/ui/123"
            koji["kojiTaskUrl"] = "hTTps://koji.example/task/42"
        run = {"runId": "run1", "componentId": "comp1", "executionArchitecture": "aarch64", "runStatus": "Completed"}
        details = Mock(
            side_effect=[
                {"buildTasks": [{"kojiInfo": koji}, {"kojiInfo": {"kojiTaskNumber": 43, "kojiTaskStatus": "Closed"}}]},
                [
                    run,
                    {**run, "runId": "run2", "componentName": "hostname", "failureSummary": "unit\nfailed"},
                    {**run, "runId": "run3", "componentId": "comp2", "runStatus": "Error"},
                ],
            ]
        )
        monkeypatch.setattr(package_build.ct, "get_failure_details", details)
        _submit(result_file=result, wait_for_completion=True)
        capsys.readouterr()
        assert package_result.report(result) == 1
        output = capsys.readouterr().out
        url = "https://ct.example/ui/123" if with_urls else "https://control-tower.example/workflow/job-id"
        task_link = "hTTps://koji.example/task/42" if with_urls else url
        assert f"Control Tower workflow job-id: {url}" in output
        assert f"Koji task 42 (bash) Failed: {task_link}" in output
        assert f"Validation run run2 (hostname, aarch64) failed: unit failed: {url}" in output
        assert f"Validation run run3 (comp2, aarch64) failed: Error: {url}" in output
        assert "run1" not in output
        assert "task 43" not in output
        assert "##vso[task.complete" not in output
        assert all(line.startswith("##vso[task.logissue type=error]") for line in output.splitlines())

    def test_summary_without_site_packages(self, tmp_path: Path) -> None:
        """The always-run summary must explain a missing result even if pip failed."""
        summary = subprocess.run(
            [sys.executable, "-I", "-S", package_result.__file__],
            env={"AGENT_TEMPDIRECTORY": str(tmp_path), "SYSTEM_JOBID": "job-id", "SYSTEM_JOBATTEMPT": "1"},
            capture_output=True,
            text=True,
            check=False,
        )
        assert summary.returncode == 1
        assert "Missing or invalid package result" in summary.stdout

    def test_deferred_poll_error_preserves_diagnostics(
        self,
        lifecycle_mocks: tuple[Mock, Mock, Mock, Mock],
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """Report the failed HTTP request and service message as a single ADO issue."""
        result = tmp_path / "verdict.json"
        _, poll, _, _ = lifecycle_mocks
        url = "https://control-tower.example/api/Scenario/pr-validation/job-id"
        poll.side_effect = RuntimeError(
            f"HTTP 404 Not Found from GET {url}\nmessage: unknown job\n##vso[task.complete]"
        )
        monkeypatch.setattr(package_build.ct, "get_failure_details", Mock(return_value=None))
        _submit(result_file=result, wait_for_completion=True)
        capsys.readouterr()
        assert package_result.report(result) == 1
        output = capsys.readouterr().out
        assert f"Polling failed: HTTP 404 Not Found from GET {url} message: unknown job" in output
        assert "##vso[task.complete" not in output

    def test_incomplete_handoff_fails_closed(self, tmp_path: Path) -> None:
        """Absent, corrupt and interrupted results are not successful validation."""
        result = tmp_path / "verdict.json"
        assert package_result.report(result) == 1
        result.write_text("{", encoding="utf-8")
        assert package_result.report(result) == 1
        package_result.write(result, "pending", ["job-id"])
        assert package_result.report(result) == 1
        package_result.write(result, "no-work")
        assert package_result.report(result) == 0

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

    @pytest.mark.parametrize(
        ("path", "status_path"),
        [
            ("/api/Scenario/packages", package_build.ct.DEFAULT_STATUS_PATH),
            (package_build.ct.PR_VALIDATION_PATH, package_build.ct.PR_VALIDATION_PATH),
        ],
    )
    def test_reuses_request_context_for_submission_and_polling(
        self,
        monkeypatch: pytest.MonkeyPatch,
        lifecycle_mocks: tuple[Mock, Mock, Mock, Mock],
        path: str,
        status_path: str,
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

        _submit(path=path, status_path=status_path)

        make_request_context.assert_called_once_with(
            "https://control-tower.example",
            "api://control-tower",
        )
        assert post_scenario.call_args.args[0] is request_context
        assert poll_until_terminal.call_args.args[0] is request_context
        assert poll_until_terminal.call_args.kwargs["status_path"] == status_path

    def test_deferred_failed_tasks_and_opaque_id(
        self,
        lifecycle_mocks: tuple[Mock, Mock, Mock, Mock],
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """Keep opaque IDs intact and report failed workflow tasks before optional diagnostics."""
        result = tmp_path / "verdict.json"
        post, poll, _, _ = lifecycle_mocks
        post.return_value = {"jobId": "job/1?x"}
        poll.return_value = (
            {
                "status": "Failed",
                "errorMessage": "Setup failed",
                "tasks": [
                    {"status": "Failed", "taskName": "create-side-tag\n##vso[task.complete]"},
                    {"status": "Failed", "taskId": "task-2"},
                    {"status": "TimedOut", "taskName": "build"},
                    {"status": "CancelledByAdmin", "taskName": "publish"},
                    {"status": "Cancelled", "taskName": "test"},
                    {"status": "Unknown", "taskId": "task-6"},
                    {"status": "Completed", "taskName": "not-failed"},
                ],
            },
            False,
        )
        details = Mock(side_effect=package_build.requests.HTTPError("private", response=Mock(status_code=403)))
        monkeypatch.setattr(package_build.ct, "get_failure_details", details)
        _submit(result_file=result, wait_for_completion=True)
        assert poll.call_args.args[1] == "job/1?x"
        assert [c.args[1] for c in details.call_args_list] == [
            "/api/Results/jobs/job%2F1%3Fx/koji",
            "/api/Artifacts/validation-runs?workflowJobId=job%2F1%3Fx",
        ]
        warnings = capsys.readouterr().out
        assert "HTTP 403" in warnings
        assert "private" not in warnings
        assert "/workflow/job%2F1%3Fx" in json.loads(result.read_text(encoding="utf-8"))["issues"][0]
        assert package_result.report(result) == 1
        output = capsys.readouterr().out
        assert output.index("Control Tower workflow") < output.index("Setup failed") < output.index("create-side-tag")
        assert "Task task-2: Failed" in output
        assert "Task build: TimedOut" in output
        assert "Task publish: CancelledByAdmin" in output
        assert "Task test: Cancelled" in output
        assert "Task task-6: Unknown" in output
        assert "not-failed" not in output
        assert "##vso[task.complete" not in output

    def test_deferred_submission_errors(
        self, lifecycle_mocks: tuple[Mock, Mock, Mock, Mock], tmp_path: Path, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """Only known rejections defer failure to the summary."""
        post, poll, _, _ = lifecycle_mocks
        post.side_effect = RuntimeError("Unavailable")
        result = tmp_path / "verdict.json"
        with pytest.raises(SystemExit) as exc:
            _submit(result_file=result)
        assert exc.value.code == 1
        assert not result.exists()
        post.side_effect = package_build.ct.SubmissionRejectedError("Invalid package")
        _submit(result_file=result)
        poll.assert_not_called()
        capsys.readouterr()
        assert package_result.report(result) == 1
        assert "Invalid package" in capsys.readouterr().out

    @pytest.mark.parametrize("job_id", [None, "", 123])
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

    def test_main_defers_empty_change_set(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Write a successful handoff even when there is nothing to submit."""
        changes = tmp_path / "changes.json"
        changes.write_text("[]", encoding="utf-8")
        monkeypatch.setenv("AGENT_TEMPDIRECTORY", str(tmp_path))
        monkeypatch.setenv("SYSTEM_JOBID", "job-id")
        monkeypatch.setenv("SYSTEM_JOBATTEMPT", "1")
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "run_scratch_package_build.py",
                "--api-audience=api://ct",
                "--api-base-url=https://ct.example",
                f"--changed-components-file={changes}",
                "--environment=4.0",
                f"--commit-sha={'a' * 40}",
                "--defer-result",
            ],
        )
        submit = Mock()
        monkeypatch.setattr(package_build, "submit_and_monitor", submit)
        run_scratch_package_build.main()
        submit.assert_not_called()
        assert package_result.report(package_result.result_path()) == 0

    def test_pr_check_waits_for_validation_verdict(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        """Generic workflow completion means tests were submitted, not that they passed."""
        base = "https://control-tower.example"
        generic = f"{base}/api/Workflow/jobs/status/job-id"
        validation = f"{base}/api/Scenario/pr-validation/job-id"
        verdicts = iter([{"status": "Running"}, {"status": "Failed", "errorMessage": "tmt/smoke failed"}])
        requested: list[str] = []

        def get(method: str, url: str, **_kwargs: object) -> Mock:
            assert method == "GET"
            requested.append(url)
            response = Mock(ok=True, status_code=200)
            response.json.return_value = {"status": "Completed"} if url == generic else next(verdicts)
            return response

        context = Mock(base_url=base)
        context.session.request.side_effect = get
        ct = package_build.ct
        monkeypatch.setattr(ct, "make_request_context", Mock(return_value=context))
        monkeypatch.setattr(ct, "post_scenario", Mock(return_value={"jobId": "job-id"}))
        monkeypatch.setattr(ct, "get_koji_task_numbers", Mock(return_value=(set(), True)))
        monkeypatch.setattr(ct, "get_failure_details", Mock(return_value=None))
        monkeypatch.setattr(ct.time, "sleep", Mock())

        result = tmp_path / "verdict.json"
        package_build.submit_and_monitor(
            api_audience="api://control-tower",
            api_base_url=base,
            request=run_scratch_package_build.build_request("4.0", ["bash"], commit_sha="a" * 40, result_file=result),
            poll_timeout_seconds=60,
            wait_for_completion=True,
        )

        assert generic not in requested
        assert requested == [validation, validation]
        verdict = json.loads(result.read_text(encoding="utf-8"))
        assert verdict["outcome"] == "failed"
        assert "Failed: tmt/smoke failed" in verdict["issues"]
        assert package_result.report(result) != 0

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
            status_path="/api/Scenario/pr-validation",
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
