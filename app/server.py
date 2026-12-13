#!/usr/bin/env python3
"""Longtail Scout web server — Python stdlib only, no dependencies.

Serves the static UI and a small JSON API that runs the DD agent server-side,
so the CoinGecko key never ships in client code:

  COINGECKO_API_KEY=CG-... COINGECKO_PLAN=pro python3 server.py   # port 8787

Visitors without a server key can paste their own CoinGecko key in the UI
(BYOK): it is sent per-request in a header, used for that request only, and
never stored or logged. With no key at all the agent falls back to the
GeckoTerminal public API and labels the output as such.
"""
from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import agent as scout

STATIC = Path(__file__).parent / "static"
PORT = int(os.environ.get("PORT", "8787"))


def report_json(rep: scout.Report) -> dict:
    return {
        "address": rep.address,
        "fetched_at": rep.fetched_at,
        "source_label": rep.source_label,
        "token": rep.token,
        "info": {k: rep.info.get(k) for k in
                 ("name", "symbol", "image_url", "gt_score", "mint_authority",
                  "freeze_authority", "holders", "description", "websites",
                  "twitter_handle", "telegram_handle", "coingecko_coin_id")},
        "pools": rep.pools[:6],
        "holders": rep.holders[:10],
        "rpc_security": rep.rpc_security,
        "ohlcv": rep.ohlcv,
        "sources": rep.sources,
        "unavailable": rep.unavailable,
        "score": {"score": rep.score["score"], "band": rep.score["band"],
                  "coverage": rep.score["coverage"],
                  "parts": [{"name": n, "points": round(p, 1), "max": m,
                             "evidence": e}
                            for n, p, m, e in rep.score["parts"]]},
        "memo": scout.memo_markdown(rep),
    }


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # keep keys/queries out of logs
        pass

    def _send(self, code, body: bytes, ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path in ("/", "/index.html"):
            page = (STATIC / "index.html").read_bytes()
            return self._send(200, page, "text/html; charset=utf-8")
        if url.path == "/api/health":
            client = scout.DataClient.from_env()
            return self._send(200, json.dumps(
                {"ok": True, "server_plan": client.plan}).encode())
        if url.path == "/api/dd":
            query = (parse_qs(url.query).get("q") or [""])[0].strip()
            if not query:
                return self._send(400, b'{"error":"missing ?q=<mint|ticker>"}')
            user_key = self.headers.get("X-CoinGecko-Key", "").strip()
            user_plan = self.headers.get("X-CoinGecko-Plan", "pro").strip().lower()
            if user_key:
                client = scout.DataClient(
                    user_key, user_plan if user_plan in ("pro", "demo") else "pro")
            else:
                client = scout.DataClient.from_env()
            try:
                rep = scout.run_once(client, query)
            except scout.ApiError as e:
                code = e.status if 400 <= e.status < 600 else 502
                return self._send(code, json.dumps(
                    {"error": f"upstream {e.status}", "detail": str(e)[:300]}
                ).encode())
            return self._send(200, json.dumps(report_json(rep)).encode())
        return self._send(404, b'{"error":"not found"}')


if __name__ == "__main__":
    print(f"Longtail Scout on http://localhost:{PORT} "
          f"(server plan: {scout.DataClient.from_env().plan})")
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
