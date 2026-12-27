"""Stdlib-only local x402 fixtures for offline testing (127.0.0.1).

Routes:
  /good        402, payee+asset match policy, 10000 atomic (0.01 USDC)
  /overpriced  402, amount 10_000_000 atomic (10 USDC) — over a 0.05 cap
  /wrong-payee 402, payee differs from policy pin
  /broken      402 with unparseable body
  /free        200, no payment demanded
"""

import base64
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PAYEE = "0x1111111111111111111111111111111111111111"
OTHER_PAYEE = "0x2222222222222222222222222222222222222222"
ASSET = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"  # USDC on Base


def _req(payee, amount, network="base"):
    return {
        "scheme": "exact",
        "network": network,
        "maxAmountRequired": str(amount),
        "asset": ASSET,
        "payTo": payee,
        "resource": {"url": "http://127.0.0.1", "description": "fixture"},
    }


def _handler():
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):  # quiet
            pass

        def _send(self, code, obj=None, raw=b"", header=False):
            body = raw if raw else json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            if header:
                packed = base64.b64encode(json.dumps(obj).encode()).decode()
                self.send_header("payment-required", packed)
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = self.path.split("?")[0]
            if path == "/good":
                self._send(402, _req(PAYEE, 10000), header=True)
            elif path == "/good-body":
                self._send(402, {"accepts": [_req(PAYEE, 10000)]})
            elif path == "/overpriced":
                self._send(402, _req(PAYEE, 10_000_000), header=True)
            elif path == "/wrong-payee":
                self._send(402, _req(OTHER_PAYEE, 10000), header=True)
            elif path == "/broken":
                self._send(402, raw=b"not json at all")
            elif path == "/free":
                self._send(200, {"hello": "world"})
            else:
                self._send(404, {"error": "nope"})

    return H


def serve(port=0):
    server = ThreadingHTTPServer(("127.0.0.1", port), _handler())
    return server, server.server_address[1]
