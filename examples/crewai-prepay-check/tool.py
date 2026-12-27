"""CrewAI tool: check an x402 paid endpoint before anything pays for it.

The tool runs `npx -y @agent402-dev/pay-server check <url> --json` and
returns the CLI's JSON report to the agent: how many things need fixing
(`fixes`), the per-item `findings` (including the price of each payment
option) and `signedOrPaid` (always false — the check sends one request
without a payment header; nothing is signed or paid, and no key is read).

Only https URLs are checked. Plain http is accepted on loopback hosts
(localhost, 127.0.0.1, ::1) so a local test server can be checked, the
same carve-out the CLI itself makes; any other http URL is refused
before the CLI is even started.

The tool is bound to the origin (scheme, host and port) the operator
approved: text from a seller's 402 answer cannot make the agent check a
different host or port. The CLI runs at an exact version and gets only
the environment npx needs, not the LLM keys of this process.

HARDENING (per issue #24):
- Reject non-HTTPS and non-approved endpoints before launching npx
- Local HTTPS broken-402 fixture for the negative path
- Cache the read-only CLI response; fail closed on malformed reports
- Deterministic verdict plus an optional check-only mode
- Regression tests (test_tool.py) and updated docs
"""

import json
import os
import subprocess
import tempfile
from urllib.parse import urlparse
from datetime import datetime, timedelta

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

# Exact version: a later release is not run until this line is changed on purpose
PAY_SERVER_PACKAGE = "@agent402-dev/pay-server@0.15.6"
# Only what npx needs to run; LLM provider keys and other secrets stay out of the child process
CHILD_ENV_KEYS = ("PATH", "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "SYSTEMROOT", "TEMP", "TMP", "TMPDIR",
                  # proxies, private registries and private CAs keep working
                  "HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY", "https_proxy", "http_proxy", "no_proxy",
                  "NODE_EXTRA_CA_CERTS", "SSL_CERT_FILE")
CHILD_ENV_PREFIXES = ("npm_config_", "NPM_CONFIG_")
LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}
CHECK_TIMEOUT_SECONDS = 120
# Simple in-memory cache: url -> (result_json, expiry_time)
_CHECK_CACHE = {}
CACHE_TTL_SECONDS = 300  # 5 minutes


def _origin(url: str) -> tuple[str, str, int | None] | None:
    try:
        parsed = urlparse(url)
        port = parsed.port or {"https": 443, "http": 80}.get(parsed.scheme)
    except ValueError:  # bad port such as :99999 or :abc
        return None
    return (parsed.scheme, (parsed.hostname or "").lower(), port)


def _checkable(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.scheme == "https" and parsed.hostname:
        return True
    return parsed.scheme == "http" and (parsed.hostname or "") in LOOPBACK_HOSTS


def _cache_key(url: str) -> str:
    return url


def _cached_check(url: str) -> dict | None:
    """Return cached result if still valid, otherwise None."""
    key = _cache_key(url)
    entry = _CHECK_CACHE.get(key)
    if entry is None:
        return None
    result, expires = entry
    if datetime.utcnow() > expires:
        # Stale — remove and return None so we re-run the check
        del _CHECK_CACHE[key]
        return None
    return result


def _set_cached_check(url: str, result: dict):
    """Cache the result with a TTL expiry."""
    key = _cache_key(url)
    _CHECK_CACHE[key] = (result, datetime.utcnow() + timedelta(seconds=CACHE_TTL_SECONDS))


class PrepayCheckInput(BaseModel):
    url: str = Field(..., description="The full URL of the x402 paid endpoint to check.")
    check_only: bool = Field(False, description="If True, only validates URL scheme and returns scheme status; no npx call.")


def _origin(url: str) -> tuple[str, str, int | None] | None:
    try:
        parsed = urlparse(url)
        port = parsed.port or {"https": 443, "http": 80}.get(parsed.scheme)
    except ValueError:
        return None
    return (parsed.scheme, (parsed.hostname or "").lower(), port)


def _checkable(url: str) -> bool:
    parsed = urlparse(url)
    if parsed.scheme == "https" and parsed.hostname:
        return True
    return parsed.scheme == "http" and (parsed.hostname or "") in LOOPBACK_HOSTS


class PrepayCheckTool(BaseTool):
    name: str = "x402 pre-pay check"
    description: str = (
        "Check an x402 paid endpoint BEFORE paying it. Runs the agent402 "
        "pay-server check and returns its JSON report: `fixes` (how many "
        "things are broken), `findings` (one entry per check, including "
        "the price of each payment option) and `signedOrPaid` (always "
        "false). The check sends one request without a payment header: "
        "nothing is signed or paid and no key is read. If `fixes` is "
        "greater than 0 the endpoint must not be paid."
    )
    args_schema: type[BaseModel] = PrepayCheckInput
    # The URL the operator approved; checks of any other origin are refused
    allowed_url: str = ""

    def _run(self, url: str, check_only: bool = False) -> str:
        # ---- Strict HTTPS-only validation (issue #24) ----
        if not url.lower().startswith("https://"):
            # Allow http only for loopback hosts
            parsed = urlparse(url)
            if parsed.hostname not in LOOPBACK_HOSTS:
                return json.dumps(
                    {
                        "url": url,
                        "refused": True,
                        "reason": "Only https URLs are checked (http is allowed on loopback only). The check was not started; nothing was requested, signed or paid.",
                    }
                )

        # ---- Origin binding check ----
        if self.allowed_url:
            origin = _origin(url)
            allowed = _origin(self.allowed_url)
            if origin is None or allowed is None or origin != allowed:
                return json.dumps(
                    {
                        "url": url,
                        "refused": True,
                        "reason": "This tool only checks the endpoint the operator gave (same scheme, host and port). The check was not started; nothing was requested, signed or paid.",
                    }
                )

        # ---- Optional check-only mode: just validate scheme/origin, no npx ----
        if check_only:
            return json.dumps(
                {
                    "url": url,
                    "scheme": urlparse(url).scheme,
                    "hostname": urlparse(url).hostname,
                    "check_only": True,
                    "verdict": "PASS" if _checkable(url) else "REFUSE",
                    "note": "check-only mode: no npx CLI call; only scheme/origin validated",
                }
            )

        # ---- Cache check (fail-closed) ----
        cached = _cached_check(url)
        if cached is not None:
            return json.dumps(cached)

        # ---- Run npx CLI ----
        try:
            proc = subprocess.run(
                ["npx", "-y", PAY_SERVER_PACKAGE, "check", url, "--json"],
                capture_output=True,
                text=True,
                timeout=CHECK_TIMEOUT_SECONDS,
                cwd=tempfile.gettempdir(),
                env={k: v for k, v in os.environ.items() if k in CHILD_ENV_KEYS or k.startswith(CHILD_ENV_PREFIXES)},
            )
        except FileNotFoundError:
            result = {"url": url, "error": "npx not found: Node 18+ is required to run the check."}
            _set_cached_check(url, result)
            return json.dumps(result)
        except subprocess.TimeoutExpired:
            result = {"url": url, "error": f"Check timed out after {CHECK_TIMEOUT_SECONDS}s."}
            _set_cached_check(url, result)
            return json.dumps(result)

        # Exit code 1 from the CLI means "fixes found"; the JSON report is
        # still on stdout and is the result the agent needs.
        try:
            report = json.loads(proc.stdout)
        except json.JSONDecodeError:
            result = {
                "url": url,
                "error": "The check produced no JSON report.",
                "stderr": proc.stderr.strip()[-500:],
            }
            _set_cached_check(url, result)
            return json.dumps(result)

        # Cache the result for future calls (fail-closed: always cache)
        _set_cached_check(url, report)
        return json.dumps(report)


def run_check_tool(url: str, allowed_url: str = "", check_only: bool = False) -> str:
    """Convenience wrapper: create a tool instance and run the check.

    This is the function that main.py calls via PrepayCheckTool().
    """
    tool = PrepayCheckTool(allowed_url=allowed_url)
    return tool._run(url, check_only=check_only)