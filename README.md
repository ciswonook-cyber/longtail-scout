# 🔭 Longtail Scout — Solana Token Due-Diligence Agent

**Long Tail hackathon (CoinGecko API × Superteam) · AI Agents track · built 11 Dec 2026**

Paste a Solana mint address or ticker. Longtail Scout autonomously gathers
live onchain market data, computes a **transparent quantitative risk score**,
and writes a due-diligence memo in which **every figure names the endpoint it
came from**. Fields the API doesn't return are reported as unavailable —
never guessed. Add tokens to the watchlist and the agent re-checks them on
an interval, flagging score, price and liquidity changes.

![BONK due diligence via official CoinGecko Analyst API](docs/screenshots/bonk-coingecko-live.png)
![Brand-new small token flagged HIGH risk](docs/screenshots/small-token-dd.png)

## Why

Solana mints thousands of tokens a day, and ticker clones with fake deep
pools are everywhere (Scout's own ticker resolver caught a fake "Bonk"
during development — see below). A trader's first question is always the
same: *is this token real, liquid, and safe enough to touch?* Scout answers
it in seconds, with receipts.

## What it does

1. **Resolves** a ticker to the real mint — verifying each candidate mint
   against the token endpoint and keeping the one with the largest real
   total reserve, so clone tokens with wash-traded pools lose.
2. **Gathers** token market data, top pools, security fields (mint/freeze
   authority, honeypot check, GT Score, holder distribution), top holders
   (Analyst plan) and 30 days of pool candles.
3. **Scores** risk 0–100 with the documented formula below.
4. **Writes a memo** (web UI + one-click Markdown export + CLI) where each
   number cites its endpoint.
5. **Watches** a watchlist autonomously (web: every 5 min in-tab; CLI:
   `--watch` / `--watchlist`) and flags changes.

## Risk score formula

0 = safest, 100 = riskiest. Computed by Longtail Scout — **not a CoinGecko
field**. Missing fields are excluded and the remaining weights renormalised;
the memo states the coverage (e.g. `75/100 weight from live fields`).

| Component | Weight | Rule |
|---|---|---|
| Liquidity depth | 25 | log₁₀(total pool reserve): $1k → full risk, $10M+ → ~0 |
| FDV vs liquidity | 15 | log₁₀(FDV ÷ reserve); no measurable reserve → full risk |
| Holder concentration | 20 | top-10 share of supply: ≤10% → 0, ≥80% → full |
| Mint/freeze authority | 20 | 10 pts each if still active |
| GT Score (inverse) | 10 | 10 × (1 − GT Score/100) |
| Pool age | 5 | oldest top pool < 180 days scales up |
| Volume churn | 5 | 24h volume ÷ reserve above 0.5× scales up |

Bands: `<25 LOW · 25–49 MODERATE · 50–74 HIGH · ≥75 EXTREME`.

Live examples from development (11 Dec 2026, keyless fallback):
BONK **30 MODERATE**, WIF **25 MODERATE**, a same-day pump.fun token
**70 HIGH**. Full memos in [`docs/`](docs/).

Verified with the official CoinGecko Analyst key (11 Dec 2026):
BONK memo at **100/100 score weight from live fields**, including exact
top-10 holder concentration (40.4%) from the Analyst-only
`top_holders` endpoint — see `docs/sample-memo-bonk-coingecko.md`.

### Validation (live, reproducible)

`scripts/validate.py` scores two cohorts defined before looking at
results, through the keyless public pipeline. Run 13 Dec 2026:
**established tokens (n=10) median 34/100, range 15–61; brand-new
thin-liquidity tokens from the newest pools, reserve < $50k (n=10)
median 48/100, range 45–54 — 10/10 risky tokens score above the
established median.** Full table with mints and coverage:
[`docs/validation.md`](docs/validation.md). This validates separation
between two live populations, not rug prediction; scores move with
live data and the script re-runs end-to-end. Unit tests for score
normalisation, band boundaries and RPC concentration (pool/vault
exclusion): `python3 -m unittest discover -s tests` (9 tests).

## How CoinGecko API is used

CoinGecko's onchain API (network `solana`) is the core data source. The
agent runs server-side so the key never ships in client code.

| Endpoint | Plan | Used for |
|---|---|---|
| `GET /onchain/search/pools?query=&network=solana` | All | ticker → mint resolution |
| `GET /onchain/networks/solana/tokens/{address}?include=top_pools` | All | price, FDV, market cap, total reserve, 24h volume, top pools |
| `GET /onchain/networks/solana/tokens/{address}/info` | All | GT Score, mint/freeze authority, honeypot, holder distribution, socials |
| `GET /onchain/networks/solana/pools/{pool}/ohlcv/day?limit=30` | All | 30-day price history sparkline |
| `GET /onchain/networks/solana/tokens/{address}/top_holders` | Analyst+ | top-10 holder concentration (exact wallets) |

Auth: Analyst/Pro keys use `https://pro-api.coingecko.com/api/v3` with
`x-cg-pro-api-key`; Demo keys use `https://api.coingecko.com/api/v3` with
`x-cg-demo-api-key`. Responses are cached 120s to respect rate limits.

**Keyless fallback:** with no key configured, Scout reads the same onchain
dataset from the GeckoTerminal public API and labels every output as such.
The Analyst-only fields don't disappear: exact holder concentration and
mint/freeze authority are read directly from the public Solana JSON-RPC
(`getTokenLargestAccounts` + `getAccountInfo`, DEX pool/vault accounts
excluded from the concentration figure), so the score keeps its full
100/100 weight with no key at all. Public RPCs throttle the largest-
accounts call, so it is best-effort with endpoint rotation; the memo
always states which source each figure came from. Judges can also paste
their own key in the UI (BYOK — sent per-request, never stored) or set
it in `.env` for the full CoinGecko memo.

Data attribution: "Data by CoinGecko API" is shown in the UI footer and in
every exported memo.

## How Solana is used

Everything Scout analyses is Solana-native: SPL token mints, Solana DEX
pools (Orca, Meteora, Raydium, pump.fun…), Solana mint/freeze authorities,
and Solana holder distribution — via CoinGecko's `network=solana` onchain
endpoints, plus direct read-only Solana JSON-RPC calls
(`getTokenLargestAccounts`, `getTokenSupply`, `getAccountInfo`,
`getMultipleAccounts`) for exact holder concentration with pool/vault
accounts excluded and for mint/freeze authority straight from the mint
account. The agent is read-only by design: it never asks for a wallet
connection, signature or funds, which is the right posture for a
due-diligence tool you point at untrusted tokens.

## Run it

No dependencies — Python 3.10+ standard library only.

```bash
cp .env.example .env        # optional: add your CoinGecko key
# web UI + API
COINGECKO_API_KEY=CG-... COINGECKO_PLAN=pro python3 app/server.py
# open http://localhost:8787

# CLI agent
python3 app/agent.py BONK
python3 app/agent.py EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm --export memo.md
python3 app/agent.py BONK --watch 300
python3 app/agent.py --watchlist watch.json --once   # [{"query":"BONK"}, …]
```

Without a key it still runs end-to-end on the labelled keyless fallback.

## Project layout

```
app/agent.py          agent core: gather → score → memo (+ CLI, watch mode)
app/server.py         stdlib web server; key stays server-side, BYOK per-request
app/static/index.html single-page UI (gauge, breakdown, pools, watchlist)
scripts/validate.py   live scorer validation (established vs risky cohorts)
tests/test_agent.py   unit tests: normalisation, bands, RPC concentration
docs/                 sample memos, validation results + screenshots
```

## Deploy your own

Vercel (free Hobby tier): import this repo — `vercel.json` routes every
path to the serverless entrypoint `api/index.py`, which reuses the same
stdlib handler as `app/server.py`. A `Dockerfile`/`Procfile` are included
for container hosts (Railway/Fly) that run `python3 app/server.py` with
`PORT` from the host. Public mode is safe by default — keyless fallback
+ BYOK in the UI. To serve the full CoinGecko path, set
`COINGECKO_API_KEY` in the host's environment settings yourself; never
commit a real key.

Demo video (1:39): [`docs/demo.mp4`](docs/demo.mp4).

## Honest limits

- The score is a heuristic over market/security signals, not a safety
  guarantee; a low score never means "safe to buy".
- Holder concentration prefers Analyst exact wallets, then Solana RPC
  largest accounts (pool/vault excluded), then the info endpoint's
  distribution; the memo names which one was used.
- Keyless mode is rate-limited by the public APIs — public Solana RPCs
  throttle `getTokenLargestAccounts` specifically, so that call is
  best-effort with rotation/retry and coverage drops honestly (never
  silently) when it fails. The 120s cache keeps repeat checks cheap.

_Research tool, not financial advice. Data by CoinGecko API._
