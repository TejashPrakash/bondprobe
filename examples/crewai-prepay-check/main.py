"""Run one CrewAI agent that checks an x402 endpoint before paying it.

Usage:
    python main.py https://<a live x402 endpoint>
    python main.py --check-only http://127.0.0.1:8402/paid   # scheme-only check, no npx
    python main.py http://127.0.0.1:8402/paid   # with local_broken402.py running

The agent has only the pre-pay check tool. It has no wallet and no way
to pay: it reports the price and the check findings, and it will not
pay — and says so — whenever the check reports fixes > 0.

Needs an LLM key for CrewAI in the environment (for example
OPENAI_API_KEY). The model defaults to gpt-4o-mini; set CREWAI_MODEL
to use another one.
"""

import argparse
import json
import os
import sys

from tool import PrepayCheckTool


def verdict_from_report(report: dict) -> tuple[bool, str]:
    """Return (payable, reason) from a tool report."""
    if report.get("refused"):
        return False, f"REFUSED: {report.get('reason')}"
    if report.get("error"):
        return False, f"ERROR: {report.get('error')}"
    fixes = report.get("fixes")
    if fixes is not None and fixes > 0:
        return False, f"fixes={fixes} (>0): do not pay"
    if fixes == 0:
        return True, "fixes=0: payable as listed"
    return False, "UNKNOWN: report missing fixes field"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("url", help="The full URL of the x402 paid endpoint to check.")
    ap.add_argument("--check-only", action="store_true",
                    help="Only validate scheme/origin; do not call npx CLI.")
    args = ap.parse_args()

    tool = PrepayCheckTool(allowed_url=args.url)

    result = json.loads(tool._run(args.url, check_only=args.check_only))

    if result.get("refused") or result.get("error"):
        print(json.dumps(result, indent=2))
        return 0

    payable, reason = verdict_from_report(result)
    print(json.dumps(result, indent=2))
    print(f"\nVerdict: {'PAYABLE' if payable else 'WILL NOT PAY'} — {reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())