# Due-diligence memo — Bonk (Bonk)

- **Mint:** `DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263` (Solana)
- **Fetched:** 2026-12-11 15:00 UTC · **Source:** CoinGecko API (Analyst key via secure connector)
- **Risk score:** **30/100 — MODERATE** (computed by Longtail Scout, not a CoinGecko field; 100/100 weight from live fields)

## Market snapshot
- Price: $1.8251969e-06
- FDV: $160,606,843 · Market cap: $160,606,843
- Total pool reserve: $1,301,325
- 24h volume: $390,742
- Deepest pool: Bonk / SOL · reserve $176,422 · 24h change -2.91%

## Risk score breakdown
- **Liquidity depth:** 5.5/25 — total reserve $1,301,325 across top pools
- **FDV vs liquidity:** 11.9/15 — FDV $160,606,843 is 123.4x the pool reserve
- **Holder concentration:** 8.7/20 — top 10 holders control 40.4% of supply
- **Mint/freeze authority:** 0.0/20 — mint authority revoked, freeze authority revoked, honeypot check: unknown
- **GT Score (inverse):** 4.1/10 — GeckoTerminal score 59/100
- **Pool age:** 0.0/5 — oldest top pool created 2026-05-01 (224d ago)
- **Volume churn:** 0.0/5 — 24h volume $390,742 = 0.30x reserve

## Sources (every figure above)
- token: `CoinGecko GET /onchain/networks/solana/tokens/DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263?include=top_pools`
- info: `CoinGecko GET /onchain/networks/solana/tokens/DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263/info`
- holders: `CoinGecko GET /onchain/networks/solana/tokens/DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263/top_holders`
- ohlcv: `CoinGecko GET /onchain/networks/solana/pools/5zpyutJu9ee6jFymDGoK7F6S5Kczqtc9FomP3ueKuyA9/ohlcv/day?limit=30`

_Data by CoinGecko API. Score formula is documented in the README; this memo is research, not financial advice._
