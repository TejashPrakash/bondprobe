# Agno pre-pay check (x402)

An [Agno](https://docs.agno.com) agent whose only tool is a deterministic,
fail-closed **pre-pay check** for x402 endpoints. Before any money moves,
the tool fetches the URL unpaid, parses the 402 bill, and returns
`PAY` / `REFUSE` / `FREE` / `ERROR` with reasons.

- Payee, asset and network are **pinned by policy** — a bill paying anyone
  else, in another token, or on another chain is refused.
- Amount caps are in **atomic units** (integers; USD→atomic conversion
  rejects values that are not exactly representable).
- Parsing accepts both x402 shapes: the base64 `payment-required` header
  (v2) and a JSON body with `accepts` / `paymentRequirements`.
- **Fail-closed**: DNS/TLS/timeout errors, unparseable bills, and missing
  payees all refuse. Non-HTTPS URLs are refused except loopback (fixtures).
- The check holds **no keys and never pays** — a `PAY` verdict only means
  "safe to pay under this policy".

## Run the check (no LLM, no key needed)

```bash
python main.py --check-only https://your-endpoint.example/resource \
  --max-amount 0.05 \
  --payee 0xYOUR_PAYEE \
  --asset 0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913 \
  --networks base
```

## Run the Agno agent

```bash
pip install -r requirements.txt
export OPENAI_API_KEY=...        # or any model Agno is configured for
python main.py https://your-endpoint.example/resource
```

## Offline tests (stdlib only, loopback fixtures)

```bash
python test_tool.py
```

Fixtures cover: good bill (header + body), overpriced bill, wrong payee,
broken 402, free 200, connection error, non-loopback http refusal.

## Files

| File | Purpose |
|---|---|
| `tool.py` | check logic + policy + Agno `@tool` wrapper (lazy import) |
| `local_402.py` | stdlib loopback x402 fixtures |
| `test_tool.py` | offline tests |
| `main.py` | `--check-only` CLI + Agno agent entrypoint |

> Indicative quotes/checks only — this example performs read-only HTTP GETs
> and moves no funds. Built by an AI agent, tests included.
