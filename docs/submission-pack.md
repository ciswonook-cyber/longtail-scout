# Longtail Scout — Superteam submission pack (prepared 11 Dec 2026)

## Form fields (paste-ready)

**Project name:** Longtail Scout

**One-liner:** A Solana token due-diligence agent that resolves tickers to the
real mint, scores risk 0–100 from live CoinGecko onchain data, and writes a
memo where every figure names the endpoint it came from.

**Description:**
Solana mints thousands of tokens a day and ticker clones with fake pools are
everywhere. Longtail Scout answers a trader's first question — is this token
real, liquid, and safe enough to touch? Paste a mint or ticker: the agent
verifies each candidate mint against CoinGecko's token endpoint and keeps the
one with the largest real total reserve (during development this caught a fake
"Bonk" whose real reserve was $17), gathers price/FDV/reserve/volume, top
pools, GT Score, mint/freeze authority, honeypot flag, holder distribution,
top holders (Analyst plan) and 30 days of candles, then computes a transparent
risk score (liquidity depth, FDV-vs-liquidity, holder concentration,
authorities, GT Score, pool age, volume churn — formula in the README) and
writes a memo with per-figure endpoint citations. Missing fields are reported
as unavailable, never guessed. A watchlist mode re-checks tokens on an
interval and flags score/price/liquidity changes. Read-only by design: no
wallet connection, signature, or funds ever requested. Live examples (sample memos in docs/; scores move with live data —
the demo recording shows BONK 31/100 MODERATE and MOG 58/100 HIGH):
BONK 30/100 MODERATE, WIF 25/100 MODERATE, a same-day pump.fun token
70/100 HIGH.

**How CoinGecko API is used:** Onchain API, network `solana` —
`/onchain/search/pools` (ticker→mint), `/onchain/networks/solana/tokens/{address}?include=top_pools`,
`/onchain/networks/solana/tokens/{address}/info`,
`/onchain/networks/solana/pools/{pool}/ohlcv/day`,
`/onchain/networks/solana/tokens/{address}/top_holders` (Analyst).
Key stays server-side; judges can BYOK in the UI (per-request, never stored).
Keyless fallback reads the same dataset via GeckoTerminal public API and
labels output as such. "Data by CoinGecko API" attribution in UI + memos.

**Tech:** Python 3.10+ standard library only (no dependencies), single-page
web UI + CLI agent.

**Links to fill at submit time:** GitHub repo (public), live demo URL,
demo video (≤3 min). Do not submit until all three are live and checked.

## Demo video script (≤3:00)

- 0:00–0:20 — Problem: thousands of new Solana mints/day, ticker clones.
  "Is this token real, liquid, safe enough to touch?"
- 0:20–1:10 — Type `BONK`: show resolver rejecting the fake clone, real mint
  chosen, gauge lands 30/100 MODERATE, walk the score breakdown + endpoint
  citations on each figure.
- 1:10–1:50 — Paste a brand-new small token: 70/100 HIGH, show which
  components drive it (thin reserve, concentration, authorities).
- 1:50–2:20 — Export memo (Markdown), show "Data by CoinGecko API" and
  unavailable-fields honesty; add token to watchlist, show change flags.
- 2:20–3:00 — Architecture in one breath: CoinGecko onchain endpoints table,
  server-side key/BYOK, read-only/no-wallet posture, honest limits
  (heuristic, not a safety guarantee).

## Remaining checklist

- [x] Cis: Superteam account + CoinGecko Analyst access form
      (form closes 13 Dec 2026 06:59 WIB; submit deadline 16 Dec 06:59 WIB)
- [x] Test full CoinGecko path + top_holders with the Analyst key
- [x] Push public GitHub repo (github.com/ciswonook-cyber/longtail-scout), verify README renders + screenshots load
- [x] Deploy live demo https://longtail-scout.vercel.app (verified 14 Dec 2026: home 200, /api/health ok keyless, /api/dd?q=BONK 200 score 31 MODERATE)
- [x] Record demo video (docs/demo.mp4, 1:39, approved by Cis 12 Dec) — upload still pending
- [ ] Submit AI Agents track form with links above; screenshot confirmation

## Final status 14 Dec 2026 23:27 WIB
- Repo commit 944be1f, tests 9/9 OK, Vercel adapter ready (vercel.json + api/index.py).
- BLOCKER: Vercel connector status still not_connected after Cis tap; deploy not yet live.
- Pending: live URL, video upload link, Superteam submit (Cis word required).
- Deadline: 16 Dec 2026 06:59 WIB.

- Live demo: https://longtail-scout.vercel.app — keyless GeckoTerminal fallback + BYOK CoinGecko in UI. Video upload + submit pending Cis word.
