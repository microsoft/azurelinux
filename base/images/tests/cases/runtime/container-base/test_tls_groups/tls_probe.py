# SPDX-License-Identifier: MIT
"""Run bounded, certificate-verified OpenSSL exchanges inside a test container.

Only identifiers and outcomes leave the probe. Raw -msg and -www output can
contain session tickets or resumption secrets and must never become test logs.
"""

from __future__ import annotations

import argparse
import json
import re
import socket
import subprocess
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING

from scapy.layers.tls.extensions import TLS_Ext_SignatureAlgorithms, TLS_Ext_SupportedGroups
from scapy.layers.tls.handshake import (
    TLS13HelloRetryRequest,
    TLS13ServerHello,
    TLSCertificateVerify,
    TLSClientHello,
    TLSServerKeyExchange,
)
from scapy.layers.tls.keyexchange import ServerECDHNamedCurveParams
from scapy.layers.tls.keyexchange_tls13 import (
    TLS_Ext_KeyShare_CH,
    TLS_Ext_KeyShare_HRR,
    TLS_Ext_KeyShare_SH,
    TLS_Ext_PreSharedKey_SH,
)

if TYPE_CHECKING:
    from collections.abc import Iterator, Sequence
    from typing import BinaryIO

_TIMEOUT_SECONDS = 15
_HOSTNAME_MISMATCH = 62  # X509_V_ERR_HOSTNAME_MISMATCH in openssl/x509_vfy.h.


class ProbeError(Exception):
    """Allowlisted failure context without command output or exception messages."""

    def __init__(self, stage: str, cause: Exception) -> None:
        """Retain the failure phase, exception type and numeric process status."""
        super().__init__(stage)
        self.details: dict[str, object] = {
            "stage": stage,
            "kind": f"{type(cause).__module__}.{type(cause).__name__}",
        }
        if isinstance(cause, subprocess.CalledProcessError):
            self.details["returncode"] = cause.returncode


@contextmanager
def _stage(name: str) -> Iterator[None]:
    try:
        yield
    except ProbeError:
        raise
    except Exception as exc:  # noqa: BLE001 - sanitize all parser/subprocess failures at the probe boundary.
        raise ProbeError(name, exc) from None


def _errors(output: str) -> list[str]:
    return re.findall(r"error:[0-9A-Fa-f]+:[^:\n]*:[^:\n]*:([^:\n]*)", output)


def _failure_kind(output: str, server_output: str, returncode: int) -> str | None:
    if returncode == 0:
        return None
    if re.search(rf"\bverify error:num={_HOSTNAME_MISMATCH}:", output):
        return "hostname-mismatch"
    if {"no suitable key share", "no shared groups"}.intersection(_errors(server_output)):
        return "no-shared-group"
    return "other"


def _messages(output: str, name: str) -> list[bytes]:
    """Extract complete handshake messages from OpenSSL's hexadecimal dump."""
    pattern = rf"(?:>>>|<<<) [^\n]*, {name}\n((?:    [0-9a-f ]+\n)+)"
    return [bytes.fromhex(match) for match in re.findall(pattern, output)]


def _observations(output: str, returncode: int, server_output: str = "") -> dict[str, object]:
    """Project raw TLS diagnostics to non-secret, assertion-ready metadata."""
    hellos = _messages(output, "ClientHello")
    failure_kind = _failure_kind(output, server_output, returncode)
    if not hellos:
        return {"returncode": returncode, "client_hello": False, "failure_kind": failure_kind}
    client = TLSClientHello(hellos[0])
    supported = client.getlayer(TLS_Ext_SupportedGroups)
    shares = client.getlayer(TLS_Ext_KeyShare_CH)
    signatures = client.getlayer(TLS_Ext_SignatureAlgorithms)

    # This dissector also handles TLS 1.2 ServerHello's compatible layout.
    servers = [TLS13ServerHello(message) for message in _messages(output, "ServerHello")]
    hrr = sum(isinstance(server, TLS13HelloRetryRequest) for server in servers)
    selected: int | None = None
    cipher: int | None = None
    resumed = False
    for server in servers:
        if not isinstance(server, TLS13HelloRetryRequest):
            cipher = server.cipher
        retry_share = server.getlayer(TLS_Ext_KeyShare_HRR)
        server_share = server.getlayer(TLS_Ext_KeyShare_SH)
        if retry_share is not None:
            selected = retry_share.selected_group
        elif server_share is not None:
            selected = server_share.server_share.group
        resumed = TLS_Ext_PreSharedKey_SH in server
    key_exchanges = [TLSServerKeyExchange(message) for message in _messages(output, "ServerKeyExchange")]
    if selected is None and key_exchanges:
        parameters = key_exchanges[0].params
        if isinstance(parameters, ServerECDHNamedCurveParams):
            selected = parameters.named_curve
    certificate_verifies = [
        TLSCertificateVerify(message) for message in _messages(output, "CertificateVerify")
    ]
    signed_messages = certificate_verifies or key_exchanges
    signature = signed_messages[0].sig.sig_alg if signed_messages else None

    return {
        "returncode": returncode,
        "client_hello": True,
        "supported_groups": list(supported.groups) if supported is not None else [],
        "initial_key_shares": [share.group for share in shares.client_shares] if shares is not None else [],
        "selected_group": selected,
        "selected_cipher": cipher,
        "selected_signature": signature,
        "offered_ciphers": list(client.ciphers),
        "offered_signatures": list(signatures.sig_algs) if signatures is not None else [],
        "hello_retry_requests": hrr,
        "resumed": resumed,
        "verified": "Verification: OK" in output,
        "http_ok": "HTTP/1.0 200 ok" in output,
        "errors": _errors(output),
        "failure_kind": failure_kind,
    }


def _listening(port: int) -> bool:
    for table in (Path("/proc/net/tcp"), Path("/proc/net/tcp6")):
        for line in table.read_text().splitlines()[1:]:
            fields = line.split()
            if fields[1].endswith(f":{port:04X}") and fields[3] == "0A":
                return True
    return False


def _wait_for_server(server: subprocess.Popen[bytes], port: int) -> None:
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        if (returncode := server.poll()) is not None:
            raise subprocess.CalledProcessError(returncode, ["openssl", "s_server"])
        if _listening(port):
            return
        time.sleep(0.02)
    raise TimeoutError("OpenSSL server did not start listening")


def _stop(server: subprocess.Popen[bytes]) -> None:
    if server.poll() is None:
        server.terminate()
        try:
            server.wait(timeout=2)
        except subprocess.TimeoutExpired:
            server.kill()
            server.wait(timeout=2)


def _exchange(args: argparse.Namespace, directory: Path, server_log: BinaryIO) -> dict[str, object]:
    with _stage("port-reservation"), socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]

    cert = str(directory / "cert.pem")
    key = str(directory / "key.pem")
    key_args = {"rsa": ["rsa:2048"], "ecdsa": ["ec", "-pkeyopt", "ec_paramgen_curve:secp384r1"],
                "mldsa": ["ML-DSA-87"]}[args.certificate]
    with _stage("certificate-generation"):
        subprocess.run(
            ["openssl", "req", "-x509", "-newkey", *key_args, "-noenc", "-keyout", key,
             "-out", cert, "-days", "1", "-subj", "/CN=localhost", "-addext", "subjectAltName=DNS:localhost"],
            check=True, capture_output=True, timeout=_TIMEOUT_SECONDS,
        )
    protocol = "-tls1_2" if args.tls12 else "-tls1_3"
    server_command = ["openssl", "s_server", "-accept", f"127.0.0.1:{port}", "-cert", cert, "-key", key,
                      protocol, "-www", "-naccept", "2" if args.resume else "1"]
    client_command = ["openssl", "s_client", "-connect", f"127.0.0.1:{port}", protocol, "-servername", "localhost",
                      "-CAfile", cert, "-verify_return_error", "-verify_hostname",
                      "wrong.invalid" if args.wrong_host else "localhost", "-brief", "-msg", "-ign_eof"]
    for role, command in (("server", server_command), ("client", client_command)):
        for setting, option in (("groups", "-groups"),
                                ("ciphers", "-cipher" if args.tls12 else "-ciphersuites"),
                                ("sigalgs", "-sigalgs")):
            if value := getattr(args, f"{role}_{setting}"):
                command.extend([option, value])
    if args.prefer_provider:
        for command in (server_command, client_command):
            command.extend(["-propquery", f"?provider={args.prefer_provider}"])
    session = str(directory / "session.pem")
    if args.resume:
        client_command.extend(["-sess_out", session])
    with _stage("server-startup"), subprocess.Popen(server_command, stdout=server_log, stderr=server_log) as server:
        try:
            _wait_for_server(server, port)
            clients: list[subprocess.CompletedProcess[str]] = []
            for attempt in range(2 if args.resume else 1):
                command = client_command + (["-sess_in", session] if attempt else [])
                with _stage("client-exchange"):
                    clients.append(subprocess.run(command, input="GET / HTTP/1.0\r\n\r\n", capture_output=True,
                                                  text=True, timeout=_TIMEOUT_SECONDS, check=False))
            with _stage("server-shutdown"):
                try:
                    server.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    _stop(server)
            with _stage("message-decoding"):
                server_log.seek(0)
                server_output = server_log.read().decode(errors="replace")
                return {"connections": [
                    _observations(client.stdout + client.stderr, client.returncode, server_output) for client in clients
                ]}
        finally:
            with _stage("server-shutdown"):
                _stop(server)


def _providers(preferred: str | None) -> str:
    providers = subprocess.run(
        ["openssl", "list", "-providers"], check=True, capture_output=True, text=True, timeout=_TIMEOUT_SECONDS,
    ).stdout
    if preferred and not re.search(rf"^  {re.escape(preferred)}$", providers, re.MULTILINE):
        raise ValueError("Requested provider is not active in the image configuration")
    return providers


def main(argv: Sequence[str] | None = None) -> None:
    """Run one exchange scenario, emitting only a sanitized JSON result."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--server-groups")
    parser.add_argument("--client-groups")
    parser.add_argument("--server-ciphers")
    parser.add_argument("--client-ciphers")
    parser.add_argument("--server-sigalgs")
    parser.add_argument("--client-sigalgs")
    parser.add_argument("--tls12", action="store_true")
    parser.add_argument("--certificate", choices=("rsa", "ecdsa", "mldsa"), default="rsa")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--wrong-host", action="store_true")
    parser.add_argument("--prefer-provider", choices=("default", "symcryptprovider"))
    args = parser.parse_args(argv)
    try:
        with (_stage("temporary-files"), tempfile.TemporaryDirectory(prefix="azl-tls-", dir="/run") as directory,
              tempfile.TemporaryFile() as log):
            with _stage("package-inventory"):
                packages = subprocess.run(
                    ["rpm", "-q", "--qf", "%{NAME}-%{EPOCHNUM}:%{VERSION}-%{RELEASE}.%{ARCH}\n",
                     "openssl-libs", "openssl", "crypto-policies", "crypto-policies-scripts",
                     "SymCrypt", "SymCrypt-OpenSSL", "python3-scapy"],
                    check=False, capture_output=True, text=True, timeout=_TIMEOUT_SECONDS,
                ).stdout.splitlines()
            with _stage("provider-discovery"):
                providers = _providers(args.prefer_provider)
            result = _exchange(args, Path(directory), log)
            result.update(packages=packages, providers=providers)
    except ProbeError as exc:
        result = {"probe_error": exc.details}
    print(json.dumps(result))


if __name__ == "__main__":
    main()
