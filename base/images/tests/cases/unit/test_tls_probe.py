# SPDX-License-Identifier: MIT
# ruff: noqa: SLF001
"""Check failure attribution and diagnostic containment without live TLS."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING
from unittest.mock import Mock

import pytest
from scapy.layers.tls.extensions import TLS_Ext_SignatureAlgorithms
from scapy.layers.tls.handshake import TLS13ServerHello, TLSCertificateVerify, TLSClientHello, TLSServerKeyExchange
from scapy.layers.tls.keyexchange import ServerECDHNamedCurveParams, _TLSSignature

if TYPE_CHECKING:
    from types import ModuleType


@pytest.fixture(scope="module")
def tls_modules(pytestconfig: pytest.Config) -> tuple[ModuleType, ModuleType]:
    """Load the direct-execution helper and its assertion code without packaging them."""
    for marker in ("dockerfile", "require_capability"):
        pytestconfig.addinivalue_line("markers", f"{marker}: runtime marker used by the imported test module")
    directory = Path(__file__).resolve().parents[1] / "runtime/container-base/test_tls_groups"
    modules = []
    for filename in ("tls_probe", "test_tls_groups"):
        name = f"unit_{filename}"
        spec = importlib.util.spec_from_file_location(name, directory / f"{filename}.py")
        assert spec is not None
        assert spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
        modules.append(module)
    return modules[0], modules[1]


def test_case_matrix_can_be_expanded_repeatedly(tls_modules: tuple[ModuleType, ModuleType]) -> None:
    """Collection and helper checks must each receive the same reusable matrix."""
    _, cases = tls_modules
    first = cases._cases()
    assert first
    assert cases._cases() == first


@pytest.mark.parametrize("tls12", [False, True])
def test_negotiated_algorithms_are_sanitized(tls_modules: tuple[ModuleType, ModuleType], *, tls12: bool) -> None:
    """Decode negotiated identifiers, never signature bytes or raw diagnostics."""
    probe, _ = tls_modules
    sentinel = b"NONSECRET_SIGNATURE_SENTINEL"
    cipher = 0xC030 if tls12 else 0x1302
    scheme = 0x0805
    signature = _TLSSignature(sig_alg=scheme, sig_val=sentinel)
    messages = [
        ("ClientHello", TLSClientHello(ciphers=[0x1301, cipher],
                                      ext=[TLS_Ext_SignatureAlgorithms(sig_algs=[0x0804, 0x0805])])),
        ("ServerHello", TLS13ServerHello(cipher=cipher, extlen=0)),
        ("ServerKeyExchange", TLSServerKeyExchange(
            params=ServerECDHNamedCurveParams(named_curve=24, point=b"x"), sig=signature,
        )) if tls12 else ("CertificateVerify", TLSCertificateVerify(sig=signature)),
    ]
    output = "".join(f"<<< TLS 1.2, Handshake, {name}\n    {bytes(message).hex(' ')}\n"
                     for name, message in messages)
    result = probe._observations(output, 0)
    assert result["selected_cipher"] == cipher
    assert result["selected_signature"] == scheme
    assert result["offered_ciphers"] == [0x1301, cipher]
    assert result["offered_signatures"] == [0x0804, 0x0805]
    assert sentinel.decode() not in json.dumps(result)


@pytest.mark.parametrize(("field", "selected", "offered"), [
    ("cipher", 0x1302, 0x1301),
    ("signature", 0x0805, 0x0804),
])
def test_preference_assertions_reject_client_choice(
    tls_modules: tuple[ModuleType, ModuleType], field: str, selected: int, offered: int,
) -> None:
    """Require both the server's selection and a genuinely conflicting client offer."""
    _, cases = tls_modules
    expected = cases.Outcome(group=None, **{field: selected})
    offer_key = "offered_ciphers" if field == "cipher" else "offered_signatures"
    connection = {
        "client_hello": True, "returncode": 0, "http_ok": True, "verified": True,
        "selected_group": None, "hello_retry_requests": 0, "resumed": False, "failure_kind": None,
        f"selected_{field}": offered, offer_key: [offered, selected],
    }
    with pytest.raises(AssertionError):
        cases._assert_outcome(connection, expected)
    connection[f"selected_{field}"] = selected
    cases._assert_outcome(connection, expected)
    connection[offer_key] = [selected, offered]
    with pytest.raises(AssertionError):
        cases._assert_outcome(connection, expected)


@pytest.mark.parametrize(("output", "server_output", "returncode", "expected"), [
    ("verify error:num=62:hostname mismatch", "", 1, "hostname-mismatch"),
    ("verify error:num=20:unable to get local issuer certificate", "", 1, "other"),
    ("alert handshake failure", "error:0A000065:SSL routines:parse:no suitable key share:source.c:1:\n",
     1, "no-shared-group"),
    ("alert handshake failure", "error:0A0000C1:SSL routines:parse:no shared cipher:source.c:1:\n", 1, "other"),
    ("", "error:0A000065:SSL routines:parse:no suitable key share:source.c:1:\n", 0, None),
])
def test_failure_attribution(
    tls_modules: tuple[ModuleType, ModuleType], output: str, server_output: str,
    returncode: int, expected: str | None,
) -> None:
    """Require the specific local verification error or server-side group reason."""
    probe, _ = tls_modules
    assert probe._failure_kind(output, server_output, returncode) == expected


@pytest.mark.parametrize("name", ["no-common-group", "hostname-rejection"])
def test_negative_outcome_rejects_unrelated_failure(tls_modules: tuple[ModuleType, ModuleType], name: str) -> None:
    """A different failure cannot satisfy a named negative TLS case."""
    _, cases = tls_modules
    case = next(case for case in cases._cases() if case.policy.name == "DEFAULT" and case.name == name)
    expected = case.outcomes[0]
    connection = {
        "client_hello": True, "returncode": 1, "http_ok": False, "verified": False,
        "selected_group": expected.group, "hello_retry_requests": expected.retries, "resumed": expected.resumed,
        "initial_key_shares": list(expected.shares or ()), "failure_kind": "other",
    }
    with pytest.raises(AssertionError):
        cases._assert_outcome(connection, expected)
    connection["failure_kind"] = expected.failure_kind
    cases._assert_outcome(connection, expected)


@pytest.fixture
def isolated_probe(
    tls_modules: tuple[ModuleType, ModuleType], monkeypatch: pytest.MonkeyPatch, tmp_path: Path,
) -> ModuleType:
    """Keep probe resources local and intercept external commands."""
    probe, _ = tls_modules
    temporary_directory = probe.tempfile.TemporaryDirectory
    temporary_file = probe.tempfile.TemporaryFile
    monkeypatch.setattr(probe.tempfile, "TemporaryDirectory", lambda **_kwargs: temporary_directory(dir=tmp_path))
    monkeypatch.setattr(probe.tempfile, "TemporaryFile", lambda: temporary_file(dir=tmp_path))
    monkeypatch.setattr(probe.subprocess, "run", Mock(return_value=subprocess.CompletedProcess(["rpm"], 0, stdout="")))
    monkeypatch.setattr(probe, "_providers", Mock(return_value="providers"))
    return probe


def test_command_error_is_safe_and_attributed(isolated_probe: ModuleType, capsys: pytest.CaptureFixture[str]) -> None:
    """Retain phase and status, but never command arguments or captured output."""
    sentinel = "NONSECRET_SENTINEL_SHOULD_NOT_APPEAR"
    isolated_probe.subprocess.run.side_effect = subprocess.CalledProcessError(
        7, [sentinel], output=sentinel, stderr=sentinel,
    )
    isolated_probe.main([])
    captured = capsys.readouterr()
    assert sentinel not in captured.out + captured.err
    assert json.loads(captured.out) == {"probe_error": {
        "stage": "package-inventory", "kind": "subprocess.CalledProcessError", "returncode": 7,
    }}


def test_dissection_exception_is_sanitized(
    isolated_probe: ModuleType, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    """Malformed messages produce JSON diagnostics instead of an uncaught traceback."""
    def malformed_exchange(*_args: object) -> dict[str, object]:
        with isolated_probe._stage("message-decoding"):
            return isolated_probe._observations(
                ">>> TLS 1.3, Handshake [length 0001], ClientHello\n    01\n", 1,
            )

    monkeypatch.setattr(isolated_probe, "_exchange", malformed_exchange)
    isolated_probe.main([])
    captured = capsys.readouterr()
    assert captured.err == ""
    assert json.loads(captured.out) == {"probe_error": {"stage": "message-decoding", "kind": "struct.error"}}


def test_early_server_exit_retains_status(tls_modules: tuple[ModuleType, ModuleType]) -> None:
    """Report an early server exit without forwarding its private log."""
    probe, _ = tls_modules
    server = Mock()
    server.poll.return_value = 9
    with (pytest.raises(probe.ProbeError) as caught, probe._stage("temporary-files"),
          probe._stage("server-startup")):
        probe._wait_for_server(server, 12345)
    assert caught.value.details == {
        "stage": "server-startup", "kind": "subprocess.CalledProcessError", "returncode": 9,
    }


def test_probe_crash_does_not_echo_stderr(tls_modules: tuple[ModuleType, ModuleType]) -> None:
    """The outer pytest assertion must not forward arbitrary process output."""
    _, cases = tls_modules
    sentinel = "NONSECRET_SENTINEL_SHOULD_NOT_APPEAR"
    execute = Mock(side_effect=[Mock(exit_code=0), Mock(exit_code=1, output=sentinel)])
    with pytest.raises(AssertionError, match="exit status 1") as caught:
        cases.test_tls_case(cases._cases()[0], execute, Mock())
    assert sentinel not in str(caught.value)
