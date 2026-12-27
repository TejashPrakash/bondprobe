"""Offline stdlib tests for tool.py — no network beyond 127.0.0.1 fixtures.

Run: python test_tool.py
"""

import sys
import threading
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import local_402
import tool as T

POLICY = T.PrepayPolicy(
    max_amount_atomic=T.fail_closed_config(0.05),  # 50_000 atomic USDC
    expected_payee=local_402.PAYEE,
    expected_asset=local_402.ASSET,
    allowed_networks=("base",),
)

failures = []


def check(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + (f"  {extra}" if extra and not cond else ""))
    if not cond:
        failures.append(name)


def main():
    server, port = local_402.serve()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"
    try:
        v = T.check_url(base + "/good", POLICY)
        check("good header bill -> PAY", v.decision == "PAY", str(v.to_dict()))

        v = T.check_url(base + "/good-body", POLICY)
        check("good body bill -> PAY", v.decision == "PAY", str(v.to_dict()))

        v = T.check_url(base + "/overpriced", POLICY)
        check("overpriced -> REFUSE cap", v.decision == "REFUSE" and any("cap" in r for r in v.reasons), str(v.to_dict()))

        v = T.check_url(base + "/wrong-payee", POLICY)
        check("wrong payee -> REFUSE pin", v.decision == "REFUSE" and any("payee mismatch" in r for r in v.reasons), str(v.to_dict()))

        v = T.check_url(base + "/broken", POLICY)
        check("broken 402 -> REFUSE fail-closed", v.decision == "REFUSE", str(v.to_dict()))

        v = T.check_url(base + "/free", POLICY)
        check("free 200 -> FREE", v.decision == "FREE", str(v.to_dict()))

        v = T.check_url("http://127.0.0.1:1/nope", POLICY)
        check("connection error -> ERROR fail-closed", v.decision == "ERROR", str(v.to_dict()))

        v = T.check_url("http://example.com/paid", POLICY)
        check("non-loopback http -> REFUSE", v.decision == "REFUSE" and "https" in v.reasons[0], str(v.to_dict()))

        # pure-logic unit checks
        r = {"scheme": "exact", "network": "base", "maxAmountRequired": "10000",
             "asset": local_402.ASSET, "payTo": local_402.PAYEE}
        check("evaluate exact match -> PAY", T.evaluate(r, POLICY, "https://x").decision == "PAY")
        r2 = dict(r, asset="0xdeadbeef")
        check("evaluate asset mismatch -> REFUSE", T.evaluate(r2, POLICY, "https://x").decision == "REFUSE")
        r3 = dict(r, network="solana")
        check("evaluate network not allowed -> REFUSE", T.evaluate(r3, POLICY, "https://x").decision == "REFUSE")
        check("fail_closed_config 0.05 USDC", T.fail_closed_config(0.05) == 50_000)
    finally:
        server.shutdown()

    print(f"\n{12 - len(failures)}/12 passed" if not failures else f"\nFAILURES: {failures}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
