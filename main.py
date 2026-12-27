"""Agno agent that checks an x402 bill before paying — plus a no-LLM mode.

Usage:
  python main.py --check-only URL            # deterministic check, no API key
  python main.py URL                          # Agno agent (needs OPENAI_API_KEY)

The agent's only tool is the pre-pay check. It holds no wallet and cannot
pay; a PAY verdict means "safe to pay under this policy", nothing more.
"""

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import local_402
import tool as T


def policy_from_args(args) -> T.PrepayPolicy:
    return T.PrepayPolicy(
        max_amount_atomic=T.fail_closed_config(args.max_amount),
        expected_payee=args.payee or None,
        expected_asset=args.asset or local_402.ASSET,
        allowed_networks=tuple(args.networks.split(",")) if args.networks else (),
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("url", help="URL to check (unpaid GET)")
    ap.add_argument("--check-only", action="store_true", help="skip the LLM/agent")
    ap.add_argument("--max-amount", type=float, default=0.05, help="cap in USDC (default 0.05)")
    ap.add_argument("--payee", default=local_402.PAYEE, help="pinned payee address")
    ap.add_argument("--asset", default=local_402.ASSET, help="pinned asset contract")
    ap.add_argument("--networks", default="base", help="comma-separated allowed networks")
    args = ap.parse_args()

    policy = policy_from_args(args)

    if args.check_only:
        print(json.dumps(T.check_url(args.url, policy).to_dict(), indent=2))
        return

    if not os.environ.get("OPENAI_API_KEY"):
        print("OPENAI_API_KEY not set. Use --check-only for a keyless check.", file=sys.stderr)
        sys.exit(2)

    from agno.agent import Agent
    from agno.models.openai import OpenAIChat

    agent = Agent(
        model=OpenAIChat(id="gpt-4o-mini"),
        tools=[T.make_agno_tool(policy)],
        instructions=(
            "You check x402 payment bills before any money moves. "
            "Call check_x402_prepay first. If the verdict is PAY, report the "
            "amount, asset, network and payee and stop — you cannot pay. "
            "If REFUSE or ERROR, explain the reasons verbatim and stop."
        ),
    )
    agent.print_response(
        f"Should I pay for {args.url} under my policy? Check first, then answer."
    )


if __name__ == "__main__":
    main()
