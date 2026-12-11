# Due-diligence memo — Monkey On Goat (MOG)

- **Mint:** `53xUDDdZDax4Mz6ChyDABL23yGLt1Ez6GNZaLZhwpump` (Solana)
- **Fetched:** 2026-12-11 07:43 UTC · **Source:** GeckoTerminal public API (keyless fallback — add a CoinGecko key for holders + security fields)
- **Risk score:** **70/100 — HIGH** (computed by Longtail Scout, not a CoinGecko field; 75/100 weight from live fields)

## Market snapshot
- Price: $2.1578861e-06
- FDV: $2,158 · Market cap: unavailable
- Total pool reserve: $0
- 24h volume: $0
- Deepest pool: MOG / SOL · reserve $0 · 24h change 11.35%

## Risk score breakdown
- **Liquidity depth:** 25.0/25 — total reserve $0 across top pools
- **FDV vs liquidity:** 15.0/15 — FDV $2,158 with no measurable pool reserve
- **Mint/freeze authority:** 0.0/20 — mint authority revoked, freeze authority revoked, honeypot check: unknown
- **GT Score (inverse):** 7.8/10 — GeckoTerminal score 22/100
- **Pool age:** 5.0/5 — oldest top pool created 2026-12-11 (0d ago)

## Unavailable data (not guessed)
- top holders (401: Analyst plan or key required)

## Sources (every figure above)
- token: `GeckoTerminal GET /networks/solana/tokens/53xUDDdZDax4Mz6ChyDABL23yGLt1Ez6GNZaLZhwpump?include=top_pools`
- info: `GeckoTerminal GET /networks/solana/tokens/53xUDDdZDax4Mz6ChyDABL23yGLt1Ez6GNZaLZhwpump/info`
- ohlcv: `GeckoTerminal GET /networks/solana/pools/2T3qRfS4igMmc9hZzxYbxK1FwoXWEUu2n8rDhRY6J4HU/ohlcv/day?limit=30`

_Data by CoinGecko API. Score formula is documented in the README; this memo is research, not financial advice._
