# SPDX-License-Identifier: MIT
"""Table-driven TLS contract for the shipping AZL4 DEFAULT and FIPS policies.

Update POLICIES and SCENARIOS when product defaults intentionally change. The
runner inherits installed configuration; it never adds a ServerPreference flag.
Only explicitly constrained peers and application-override cases change groups.
"""

from __future__ import annotations

import json
import shlex
from dataclasses import dataclass
from enum import IntEnum
from typing import TYPE_CHECKING, Any

import pytest

if TYPE_CHECKING:
    from utils.container_runtime import ExecShell


class Group(IntEnum):
    """IANA TLS Supported Groups identifiers used on the wire."""

    P384_MLKEM1024 = 4589
    X25519_MLKEM768 = 4588
    P256_MLKEM768 = 4587
    MLKEM1024 = 514
    P384 = 24
    P521 = 25
    P256 = 23
    X25519 = 29
    X448 = 30
    FFDHE2048 = 256
    FFDHE3072 = 257
    FFDHE4096 = 258
    FFDHE6144 = 259
    FFDHE8192 = 260


@dataclass(frozen=True)
class Policy:
    """Expected installed-policy defaults, independent of the image under test.

    groups is the ordered ClientHello supported_groups list, using OpenSSL
    names. shares contains the groups with key material in the first
    ClientHello. default_group and the retry counts describe unconstrained
    initial and resumed connections between peers using this policy.
    """

    name: str
    groups: tuple[str, ...]
    shares: tuple[Group, ...]
    default_group: Group
    default_retries: int = 0
    resumption_retries: int = 0


@dataclass(frozen=True)
class Outcome:
    """Expected non-secret observations for one real TLS/HTTP connection.

    Attributes:
        group: Negotiated group; None requires no group to be selected.
        shares: Ordered key-share groups in the first ClientHello. None skips
            this check; () requires no shares, as in TLS 1.2.
        retries: Number of TLS 1.3 HelloRetryRequest messages.
        success: Whether the client exits successfully, verifies the server
            certificate and receives HTTP 200. False requires all three to fail.
        resumed: Whether the server selects a PSK from the previous connection.
        advertised: Ordered supported_groups in the first ClientHello;
            None skips this check.
        failure_kind: Required rejection cause, or None for a successful exchange.
        cipher: Required IANA cipher suite; None skips this check.
        signature: Required IANA signature scheme; None skips this check.
    """

    group: Group | None
    shares: tuple[Group, ...] | None = None
    retries: int = 0
    success: bool = True
    resumed: bool = False
    advertised: tuple[Group, ...] | None = None
    failure_kind: str | None = None
    cipher: int | None = None
    signature: int | None = None


@dataclass(frozen=True)
class Scenario:
    """Peer/application arguments and explicit per-policy expected outcomes."""

    name: str
    arguments: tuple[str, ...]
    outcomes: dict[str, tuple[Outcome, ...]]


@dataclass(frozen=True)
class Case:
    """A fully parameterized policy, probe invocation and expected exchanges.

    outcomes follows connection order: normally one entry, but session
    resumption checks both the initial connection and the resumed connection.
    """

    policy: Policy
    name: str
    arguments: tuple[str, ...]
    outcomes: tuple[Outcome, ...]


GROUPS = {
    "X25519MLKEM768": Group.X25519_MLKEM768,
    "SecP256r1MLKEM768": Group.P256_MLKEM768,
    "SecP384r1MLKEM1024": Group.P384_MLKEM1024,
    "MLKEM1024": Group.MLKEM1024,
    "X25519": Group.X25519,
    "secp256r1": Group.P256,
    "X448": Group.X448,
    "secp521r1": Group.P521,
    "secp384r1": Group.P384,
    "ffdhe2048": Group.FFDHE2048,
    "ffdhe3072": Group.FFDHE3072,
    "ffdhe4096": Group.FFDHE4096,
    "ffdhe6144": Group.FFDHE6144,
    "ffdhe8192": Group.FFDHE8192,
}
POLICIES = tuple(
    Policy(name, groups=(
        "SecP384r1MLKEM1024", "X25519MLKEM768", "secp384r1", "MLKEM1024",
        "secp521r1", "secp256r1", "X25519",
    ), shares=(Group.P384_MLKEM1024, Group.X25519_MLKEM768, Group.P384),
        default_group=Group.P384_MLKEM1024)
    for name in ("DEFAULT", "FIPS")
)
SCENARIOS = (
    Scenario("request-pq-share", ("--client-groups", "SecP384r1MLKEM1024:*X25519"), {
        "DEFAULT": (Outcome(group=Group.P384_MLKEM1024, shares=(Group.X25519,), retries=1),),
        "FIPS": (Outcome(group=Group.P384_MLKEM1024, shares=(Group.X25519,), retries=1),),
    }),
    Scenario("client-order-on-retry", (
        "--client-groups", "SecP384r1MLKEM1024:SecP256r1MLKEM768:X25519MLKEM768:*secp384r1",
    ), {
        "DEFAULT": (Outcome(group=Group.P384_MLKEM1024, shares=(Group.P384,), retries=1),),
        "FIPS": (Outcome(group=Group.P384_MLKEM1024, shares=(Group.P384,), retries=1),),
    }),
    Scenario("reuse-pq-share", ("--client-groups", "SecP256r1MLKEM768:*SecP384r1MLKEM1024"), {
        "DEFAULT": (Outcome(group=Group.P384_MLKEM1024, shares=(Group.P384_MLKEM1024,)),),
        "FIPS": (Outcome(group=Group.P384_MLKEM1024, shares=(Group.P384_MLKEM1024,)),),
    }),
    Scenario("reuse-classical-share", ("--client-groups", "secp384r1:*secp256r1"), {
        "DEFAULT": (Outcome(group=Group.P384, shares=(Group.P256,), retries=1),),
        "FIPS": (Outcome(group=Group.P384, shares=(Group.P256,), retries=1),),
    }),
    Scenario("tls12-server-order", (
        "--tls12", "--client-groups", "secp521r1:secp256r1:secp384r1:X25519",
    ), {
        "DEFAULT": (Outcome(group=Group.P384, shares=()),),
        "FIPS": (Outcome(group=Group.P384, shares=()),),
    }),
    Scenario("tls12-server-cipher-order", (
        "--tls12",
        "--server-ciphers", "ECDHE-RSA-AES256-GCM-SHA384:ECDHE-RSA-AES128-GCM-SHA256",
        "--client-ciphers", "ECDHE-RSA-AES128-GCM-SHA256:ECDHE-RSA-AES256-GCM-SHA384",
    ), {
        "DEFAULT": (Outcome(group=Group.P384, shares=(), cipher=0xC030),),
        "FIPS": (Outcome(group=Group.P384, shares=(), cipher=0xC030),),
    }),
    Scenario("tls13-server-cipher-order", (
        "--server-ciphers", "TLS_AES_256_GCM_SHA384:TLS_AES_128_GCM_SHA256",
        "--client-ciphers", "TLS_AES_128_GCM_SHA256:TLS_AES_256_GCM_SHA384",
    ), {
        "DEFAULT": (Outcome(group=Group.P384_MLKEM1024, cipher=0x1302),),
        "FIPS": (Outcome(group=Group.P384_MLKEM1024, cipher=0x1302),),
    }),
    Scenario("tls12-server-signature-order", (
        "--tls12",
        "--server-sigalgs", "rsa_pss_rsae_sha384:rsa_pss_rsae_sha256",
        "--client-sigalgs", "rsa_pss_rsae_sha256:rsa_pss_rsae_sha384",
    ), {
        "DEFAULT": (Outcome(group=Group.P384, shares=(), signature=0x0805),),
        "FIPS": (Outcome(group=Group.P384, shares=(), signature=0x0805),),
    }),
    Scenario("tls13-server-signature-order", (
        "--server-sigalgs", "rsa_pss_rsae_sha384:rsa_pss_rsae_sha256",
        "--client-sigalgs", "rsa_pss_rsae_sha256:rsa_pss_rsae_sha384",
    ), {
        "DEFAULT": (Outcome(group=Group.P384_MLKEM1024, signature=0x0805),),
        "FIPS": (Outcome(group=Group.P384_MLKEM1024, signature=0x0805),),
    }),
    Scenario("no-common-group", ("--server-groups", "secp384r1", "--client-groups", "X25519"), {
        "DEFAULT": (Outcome(group=None, success=False, failure_kind="no-shared-group"),),
        "FIPS": (Outcome(group=None, success=False, failure_kind="no-shared-group"),),
    }),
    Scenario("hostname-rejection", ("--wrong-host",), {
        "DEFAULT": (Outcome(group=Group.P384_MLKEM1024,
                            shares=(Group.P384_MLKEM1024, Group.X25519_MLKEM768, Group.P384),
                            success=False, failure_kind="hostname-mismatch"),),
        "FIPS": (Outcome(group=Group.P384_MLKEM1024,
                         shares=(Group.P384_MLKEM1024, Group.X25519_MLKEM768, Group.P384),
                         success=False, failure_kind="hostname-mismatch"),),
    }),
    Scenario("application-override", ("--server-groups", "X25519", "--client-groups", "X25519"), {
        "DEFAULT": (Outcome(group=Group.X25519, shares=(Group.X25519,)),),
        "FIPS": (Outcome(group=Group.X25519, shares=(Group.X25519,)),),
    }),
)


def _cases() -> list[Case]:
    """Expand each policy into the same set of pytest cases.

    Per policy: one default pair, each GROUPS entry in both endpoint roles,
    each SCENARIOS row, two certificate variants, two provider preferences
    and one two-connection resumption case. With the current tables this is
    53 cases per policy, 106 total. The default certificate is RSA.

    POLICIES supplies defaults and single-group acceptance expectations;
    SCENARIOS supplies explicit outcomes for more specialized peer inputs.
    Neither table is populated from the image's observed behavior.
    """
    cases = []
    for policy in POLICIES:
        advertised = tuple(GROUPS[name] for name in policy.groups)
        default = Outcome(group=policy.default_group, shares=policy.shares,
                          retries=policy.default_retries, advertised=advertised)
        cases.append(Case(policy, "default-pair", (), (default,)))
        for name, group in GROUPS.items():
            allowed = name in policy.groups
            for role in ("client", "server"):
                # The named role inherits policy; only its peer is restricted to this group.
                peer = "--server-groups" if role == "client" else "--client-groups"
                shares = policy.shares if role == "client" else (group,)
                # An allowed group missing from the policy client's initial shares needs an HRR.
                retries = int(role == "client" and allowed and group not in policy.shares)
                expected = Outcome(group=group if allowed else None, shares=shares, retries=retries, success=allowed,
                                   failure_kind=None if allowed else "no-shared-group")
                cases.append(Case(policy, f"{role}-single-{name}", (peer, name), (expected,)))
        cases.extend(
            Case(policy, scenario.name, scenario.arguments, scenario.outcomes[policy.name]) for scenario in SCENARIOS
        )
        for preferred, lower in zip(policy.groups, policy.groups[1:], strict=False):
            expected = Outcome(group=GROUPS[preferred], shares=(GROUPS[lower],), retries=1)
            cases.append(Case(
                policy, f"strict-order-{preferred}-over-{lower}",
                ("--client-groups", f"{preferred}:*{lower}"), (expected,),
            ))
        cases.append(Case(
            policy, "reversed-top-three-shares",
            ("--client-groups", "*secp384r1:*X25519MLKEM768:*SecP384r1MLKEM1024"),
            (Outcome(group=Group.P384_MLKEM1024,
                     shares=(Group.P384, Group.X25519_MLKEM768, Group.P384_MLKEM1024)),),
        ))
        cases.extend(
            Case(policy, f"authentication-{certificate}", ("--certificate", certificate), (default,))
            for certificate in ("ecdsa", "mldsa")
        )
        cases.extend(
            Case(policy, f"provider-{provider}", ("--prefer-provider", provider), (default,))
            for provider in ("default", "symcryptprovider")
        )
        resumed = Outcome(
            group=policy.default_group, shares=policy.shares,
            retries=policy.resumption_retries, resumed=True, advertised=advertised,
        )
        cases.append(Case(policy, "session-resumption", ("--resume",), (default, resumed)))
    return cases


pytestmark = [pytest.mark.dockerfile, pytest.mark.require_capability("runtime-package-management")]


def _assert_outcome(connection: dict[str, Any], expected: Outcome) -> None:
    assert connection.get("client_hello"), connection
    assert (connection["returncode"] == 0) == expected.success, connection
    assert connection.get("http_ok", False) == expected.success, connection
    assert connection.get("verified", False) == expected.success, connection
    assert connection.get("selected_group") == expected.group, connection
    assert connection.get("hello_retry_requests", 0) == expected.retries, connection
    assert connection.get("resumed", False) == expected.resumed, connection
    assert connection.get("failure_kind") == expected.failure_kind, connection
    if expected.shares is not None:
        assert connection["initial_key_shares"] == list(expected.shares), connection
    if expected.advertised is not None:
        assert connection["supported_groups"] == list(expected.advertised), connection
    if expected.cipher is not None:
        assert connection["selected_cipher"] == expected.cipher, connection
        assert connection["offered_ciphers"][0] != expected.cipher, connection
    if expected.signature is not None:
        assert connection["selected_signature"] == expected.signature, connection
        assert connection["offered_signatures"][0] != expected.signature, connection


@pytest.mark.parametrize("case", _cases(), ids=lambda case: f"{case.policy.name}-{case.name}")
def test_tls_case(case: Case, container_exec_shell: ExecShell, request: pytest.FixtureRequest) -> None:
    """Verify one data row against installed system policy and real TLS peers."""
    policy = container_exec_shell(shlex.join(["update-crypto-policies", "--set", case.policy.name, "--no-reload"]))
    assert policy.exit_code == 0, f"Could not select test policy: {policy.output}"
    result = container_exec_shell(shlex.join(["python3", "/opt/azl-tls-tests/tls_probe.py", *case.arguments]))
    assert result.exit_code == 0, f"TLS probe process failed with exit status {result.exit_code}"
    data = json.loads(result.stdout)
    request.node.user_properties.append(("tls_probe", result.stdout))
    assert "probe_error" not in data, f"TLS probe setup/execution failed: {data}"
    connections = data["connections"]
    assert len(connections) == len(case.outcomes), data
    for connection, expected in zip(connections, case.outcomes, strict=True):
        _assert_outcome(connection, expected)
