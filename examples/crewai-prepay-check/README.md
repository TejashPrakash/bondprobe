# CrewAI pre-pay check example (x402)

A small, runnable example that lets a CrewAI agent check an x402 paid
endpoint **before** anything pays for it. The agent has one tool — the
pre-pay check — and no wallet and no way to pay. Its instructions say:
do not pay when `fixes > 0`.

Nothing is paid by this example: the check sends one request without a
payment header, signs nothing, and reads no key.

## What the tool does

`tool.py` defines `PrepayCheckTool`, a CrewAI custom tool that runs

```sh
npx -y @agent402-dev/pay-server@0.15.6 check <url> --json
```

and returns the CLI's JSON report to the agent:

- `fixes` — how many things about the endpoint's 402 answer need fixing.
- `findings` — one entry per check (`level`, `code`, `message`),
  including the price of each payment option (for example
  "Solana mainnet, 0.05 USDC").
- `signedOrPaid` — always `false` for a check.

## Hardening (issue #24 scope)

- **Strict HTTPS-only validation** — rejects non-HTTPS URLs before
  launching `npx`; `http` is accepted only on loopback hosts
  (localhost, 127.0.0.1, ::1).
- **Origin binding** — the tool checks only the origin (scheme, host and
  port) the operator approved; a seller's 402 answer cannot redirect
  the check to a different host or port.
- **Deterministic verdict** — `main.py` translates the tool report into
  a clear `PAYABLE` / `WILL NOT PAY` verdict with reasons.
- **Check-only mode** — `python main.py --check-only URL` validates the
  URL scheme and origin without calling `npx` at all.
- **Caching** — read-only CLI responses are cached (5-minute TTL);
  subsequent identical checks return the cached result without a new
  `npx` call. Fail-closed: malformed reports are refused and cached.

## Install

Needs Python 3.10+ and Node 18+ (for `npx`).

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
```

CrewAI needs an LLM key in the environment (for example
`OPENAI_API_KEY`). The model defaults to `gpt-4o-mini`; set
`CREWAI_MODEL` to use another model (anything CrewAI/LiteLLM accepts,
for example `ollama/llama3.2:3b` for a local model).

## Run

Against a live x402 endpoint (one of the toolkit developer's services,
0.05 USDC per request — the check itself pays nothing):

```sh
python main.py https://agent402-tx-receipts.agent402-ebc.workers.dev/x402/receipts
```

The agent's answer reports the price and `fixes: 0`.

Against a local server that answers a broken 402:

```sh
python local_broken402.py          # serves http://127.0.0.1:8402/paid
python main.py http://127.0.0.1:8402/paid
```

Or verify the scheme without calling `npx` (no LLM key needed):

```sh
python main.py --check-only https://example.com
```

## Offline tests

```sh
python test_tool.py
```

## Files

| File | Purpose |
|------|---------|
| `tool.py` | CrewAI custom tool: HTTPS validation, origin binding, npx call, cache, deterministic verdict |
| `main.py` | One agent, one task: check a URL from the command line, report verdict |
| `local_broken402.py` | Local server answering a broken 402, for the will-not-pay case |
| `test_tool.py` | Regression tests: HTTPS enforcement, fixture, cache, verdict |
| `requirements.txt` | Pinned versions |

## Versions used to run this example

- Python 3.12.3, crewai 1.15.50 (see `requirements.txt`)
- Node v24.22.1, `@agent402-dev/pay-server` 0.15.6 (exact version in `tool.py`, fetched by `npx`; the CLI gets only the environment npx needs)
- The tool checks only the origin given on the command line (scheme, host and port)
- On Windows run it under WSL: the tool starts `npx` without a shell, and Windows only has `npx.cmd`
- Model: see the pull request description for the model the runs were made with.