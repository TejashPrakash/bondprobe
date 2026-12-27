"""Direct-HTTP x402 pre-pay check for Agno agents (stdlib only core).

Fetches a URL *unpaid*. If the server answers 402 with an x402 payment
requirement, this module decides — deterministically, fail-closed — whether
the bill is safe to pay under a caller-supplied policy:

- expected payee address (pinned; mismatch = refuse)
- expected asset contract/mint (pinned)
- max amount in atomic units (never float dollars)
- HTTPS only (http allowed solely for loopback)
- optional exact network/scheme match

It never pays, never signs, and holds no keys. Parsing accepts both x402
shapes seen in the wild: the `payment-required` response header (base64
JSON, x402 v2) and a JSON body carrying `accepts`/`paymentRequirements`.
"""

from __future__ import annotations

import base64
import json
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from urllib.parse import urlparse

# USDC on Base (6 decimals) — used by the bundled fixtures/tests.
USDC_BASE = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"


@dataclass(frozen=True)
class PrepayPolicy:
    max_amount_atomic: int
    expected_payee: str | None = None
    expected_asset: str | None = None
    expected_network: str | None = None
    allowed_networks: tuple[str, ...] = ()
    timeout_s: float = 10.0


@dataclass
class Verdict:
    decision: str  # PAY | REFUSE | FREE | ERROR
    reasons: list[str] = field(default_factory=list)
    requirement: dict | None = None
    url: str = ""

    def to_dict(self) -> dict:
        return {
            "decision": self.decision,
            "reasons": self.reasons,
            "requirement": self.requirement,
            "url": self.url,
        }


def _first_requirement(payload) -> dict | None:
    """Pull the first payment requirement out of an x402-shaped payload."""
    if not isinstance(payload, dict):
        return None
    for key in ("accepts", "paymentRequirements", "requirements"):
        value = payload.get(key)
        if isinstance(value, list) and value and isinstance(value[0], dict):
            return value[0]
        if isinstance(value, dict):
            return value
    if any(k in payload for k in ("payTo", "maxAmountRequired", "amount", "price")):
        return payload
    return None


def _decode_header(raw: str) -> dict | None:
    try:
        return json.loads(base64.b64decode(raw).decode("utf-8"))
    except Exception:
        try:
            return json.loads(raw)
        except Exception:
            return None


def _norm(addr: str | None) -> str:
    return (addr or "").strip().lower()


def evaluate(requirement: dict, policy: PrepayPolicy, url: str) -> Verdict:
    """Pure decision logic — unit-tested without any network."""
    v = Verdict(decision="PAY", url=url, requirement=requirement)
    scheme = _norm(requirement.get("scheme"))
    if scheme and scheme not in ("exact", "payment") and "402" not in scheme:
        v.reasons.append(f"unsupported scheme: {scheme!r}")
    pay_to = requirement.get("payTo") or requirement.get("payee") or ""
    if policy.expected_payee and _norm(pay_to) != _norm(policy.expected_payee):
        v.reasons.append(
            f"payee mismatch: bill wants {pay_to!r}, policy pins {policy.expected_payee!r}"
        )
    asset = requirement.get("asset") or ""
    if policy.expected_asset and _norm(asset) != _norm(policy.expected_asset):
        v.reasons.append(
            f"asset mismatch: bill(asset)={asset!r}, policy pins {policy.expected_asset!r}"
        )
    network = _norm(requirement.get("network"))
    if policy.expected_network and network != _norm(policy.expected_network):
        v.reasons.append(
            f"network mismatch: bill={network!r}, policy pins {policy.expected_network!r}"
        )
    if policy.allowed_networks and network not in {
        _norm(n) for n in policy.allowed_networks
    }:
        v.reasons.append(f"network {network!r} not in allowed list")
    raw_amount = (
        requirement.get("maxAmountRequired")
        or requirement.get("amount")
        or requirement.get("price")
    )
    try:
        amount = int(str(raw_amount).strip())
    except (TypeError, ValueError):
        v.reasons.append(f"unparseable amount: {raw_amount!r}")
        amount = None
    if amount is not None and amount > policy.max_amount_atomic:
        v.reasons.append(
            f"amount {amount} atomic units exceeds policy cap {policy.max_amount_atomic}"
        )
    if not pay_to:
        v.reasons.append("bill has no payee")
    if v.reasons:
        v.decision = "REFUSE"
    return v


def _url_allowed(url: str) -> str | None:
    parsed = urlparse(url)
    if parsed.scheme == "https":
        return None
    if parsed.scheme == "http" and parsed.hostname in ("127.0.0.1", "localhost", "::1"):
        return None
    return "refusing non-https URL (http allowed only on loopback)"


def check_url(url: str, policy: PrepayPolicy) -> Verdict:
    """Issue one unpaid GET and decide. Fail-closed on every error path."""
    blocked = _url_allowed(url)
    if blocked:
        return Verdict(decision="REFUSE", reasons=[blocked], url=url)
    req = urllib.request.Request(url, method="GET", headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=policy.timeout_s) as resp:
            status = resp.status
            header = resp.headers.get("payment-required")
            body = resp.read(1_000_000)
    except urllib.error.HTTPError as e:
        status = e.code
        header = e.headers.get("payment-required") if e.headers else None
        try:
            body = e.read(1_000_000)
        except Exception:
            body = b""
    except Exception as e:  # DNS, timeout, TLS — all fail closed
        return Verdict(decision="ERROR", reasons=[f"request failed: {e}"], url=url)

    if status != 402:
        return Verdict(decision="FREE", reasons=[f"HTTP {status}: no payment demanded"], url=url)

    requirement = None
    if header:
        payload = _decode_header(header)
        requirement = _first_requirement(payload) if payload else None
    if requirement is None:
        try:
            requirement = _first_requirement(json.loads(body.decode("utf-8")))
        except Exception:
            requirement = None
    if requirement is None:
        return Verdict(
            decision="REFUSE",
            reasons=["HTTP 402 but no parseable x402 payment requirement"],
            url=url,
        )
    return evaluate(requirement, policy, url)


def fail_closed_config(amount_usd: float, decimals: int = 6) -> int:
    """Convert a USD cap to atomic units; rejects floats that lose precision."""
    atomic = round(amount_usd * (10**decimals))
    if abs(atomic / (10**decimals) - amount_usd) > 1e-9:
        raise ValueError("amount is not exactly representable in atomic units")
    return atomic


def make_agno_tool(policy: PrepayPolicy):
    """Wrap check_url as an Agno @tool. Agno is imported lazily so the core
    stays importable (and testable) with the stdlib alone."""
    from agno.tools import tool

    @tool(name="check_x402_prepay", show_result=True)
    def check_x402_prepay(url: str) -> str:
        """Check an x402 bill before paying. Returns a JSON verdict:
        PAY only when payee/asset/network match the policy and the amount
        is within cap; otherwise REFUSE with reasons. Never pays."""
        return json.dumps(check_url(url, policy).to_dict())

    return check_x402_prepay
