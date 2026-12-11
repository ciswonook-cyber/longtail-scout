# Due-diligence memo — Bonk (Bonk)

- **Mint:** `DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263` (Solana)
- **Fetched:** 2026-12-11 07:43 UTC · **Source:** GeckoTerminal public API (keyless fallback — add a CoinGecko key for holders + security fields)
- **Risk score:** **30/100 — MODERATE** (computed by Longtail Scout, not a CoinGecko field; 100/100 weight from live fields)

## Market snapshot
- Price: $1.8482319e-06
- FDV: $162,633,786 · Market cap: $162,633,786
- Total pool reserve: $1,301,931
- 24h volume: $407,557
- Deepest pool: Bonk / SOL · reserve $178,745 · 24h change -3.65%

## Risk score breakdown
- **Liquidity depth:** 5.5/25 — total reserve $1,301,931 across top pools
- **FDV vs liquidity:** 12.0/15 — FDV $162,633,786 is 124.9x the pool reserve
- **Holder concentration:** 8.7/20 — top 10 holders control 40.4% of supply (info distribution)
- **Mint/freeze authority:** 0.0/20 — mint authority revoked, freeze authority revoked, honeypot check: unknown
- **GT Score (inverse):** 4.1/10 — GeckoTerminal score 59/100
- **Pool age:** 0.0/5 — oldest top pool created 2026-05-01 (224d ago)
- **Volume churn:** 0.0/5 — 24h volume $407,557 = 0.31x reserve

## Unavailable data (not guessed)
- top holders (401: Analyst plan or key required)

## Sources (every figure above)
- token: `GeckoTerminal GET /networks/solana/tokens/DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263?include=top_pools`
- info: `GeckoTerminal GET /networks/solana/tokens/DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263/info`
- ohlcv: `GeckoTerminal GET /networks/solana/pools/5zpyutJu9ee6jFymDGoK7F6S5Kczqtc9FomP3ueKuyA9/ohlcv/day?limit=30`

_Data by CoinGecko API. Score formula is documented in the README; this memo is research, not financial advice._
