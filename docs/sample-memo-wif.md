# Due-diligence memo — dogwifhat ($WIF)

- **Mint:** `EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm` (Solana)
- **Fetched:** 2026-12-11 07:43 UTC · **Source:** GeckoTerminal public API (keyless fallback — add a CoinGecko key for holders + security fields)
- **Risk score:** **25/100 — MODERATE** (computed by Longtail Scout, not a CoinGecko field; 100/100 weight from live fields)

## Market snapshot
- Price: $0.113623
- FDV: $113,490,773 · Market cap: $113,501,018
- Total pool reserve: $2,313,340
- 24h volume: $397,951
- Deepest pool: $WIF / SOL · reserve $3,244,206 · 24h change -4.79%

## Risk score breakdown
- **Liquidity depth:** 4.0/25 — total reserve $2,313,340 across top pools
- **FDV vs liquidity:** 8.9/15 — FDV $113,490,773 is 49.1x the pool reserve
- **Holder concentration:** 10.0/20 — top 10 holders control 44.9% of supply (info distribution)
- **Mint/freeze authority:** 0.0/20 — mint authority revoked, freeze authority revoked, honeypot check: unknown
- **GT Score (inverse):** 2.2/10 — GeckoTerminal score 78/100
- **Pool age:** 0.0/5 — oldest top pool created 2023-11-20 (1116d ago)
- **Volume churn:** 0.0/5 — 24h volume $397,951 = 0.17x reserve

## Unavailable data (not guessed)
- top holders (401: Analyst plan or key required)

## Sources (every figure above)
- token: `GeckoTerminal GET /networks/solana/tokens/EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm?include=top_pools`
- info: `GeckoTerminal GET /networks/solana/tokens/EKpQGSJtjMFqKZ9KQanSqYXRcF8fBopzLHYxdM65zcjm/info`
- ohlcv: `GeckoTerminal GET /networks/solana/pools/EP2ib6dYdEeqD8MfE2ezHCxX3kP3K2eLKkirfPm5eyMx/ohlcv/day?limit=30`

_Data by CoinGecko API. Score formula is documented in the README; this memo is research, not financial advice._
