# Scorer validation — live run, no fabricated numbers

Run 2026-12-13 04:50 UTC with `scripts/validate.py`, keyless pipeline (GeckoTerminal public API + Solana JSON-RPC fallback) — the same path a public visitor gets. Cohorts were defined before scoring:

- **Established**: well-known Solana tokens by ticker.
- **Risky**: base tokens of the newest Solana pools with total reserve < $50k (brand-new, thin liquidity).

**Result: established median 34/100 (range 15–61, n=10); risky median 48/100 (range 45–54, n=10). 10/10 risky tokens score above the established median.**

## Established cohort

| Token | Score | Band | Reserve | Coverage | Mint |
|---|---|---|---|---|---|
| POPCAT | 15 | LOW | $4,095,997 | 100/100 weight from live fields | `7GCihgDB…` |
| $WIF | 25 | MODERATE | $2,299,495 | 100/100 weight from live fields | `EKpQGSJt…` |
| Bonk | 31 | MODERATE | $1,261,419 | 100/100 weight from live fields | `DezXAZ8z…` |
| MEW | 31 | MODERATE | $2,948,259 | 100/100 weight from live fields | `MEW1gQWJ…` |
| RAY | 33 | MODERATE | $6,560,572 | 100/100 weight from live fields | `4k3Dyjzv…` |
| PYTH | 35 | MODERATE | $612,401 | 100/100 weight from live fields | `HZ1JovNi…` |
| JUP | 36 | MODERATE | $2,979,167 | 100/100 weight from live fields | `JUPyiwrY…` |
| HNT | 43 | MODERATE | $189,081 | 100/100 weight from live fields | `hntyVP6Y…` |
| ORCA | 44 | MODERATE | $1,228,631 | 100/100 weight from live fields | `orcaEKTd…` |
| RENDER | 61 | HIGH | $345,644 | 100/100 weight from live fields | `rndrizKT…` |

## Risky cohort (new pools, reserve < $50k)

| Token | Score | Band | Reserve | Coverage | Mint |
|---|---|---|---|---|---|
| UWN | 45 | MODERATE | $2,285 | 80/100 weight from live fields | `3ntXp6AP…` |
| USA | 45 | MODERATE | $2,306 | 80/100 weight from live fields | `67jEhean…` |
| EMBMOT | 47 | MODERATE | $1,285 | 80/100 weight from live fields | `Dip9HncZ…` |
| One Coin | 47 | MODERATE | $1,297 | 80/100 weight from live fields | `HfBfoWh3…` |
| Ceiling | 47 | MODERATE | $910 | 80/100 weight from live fields | `ATwM82Jg…` |
| SNOWFALL | 49 | MODERATE | $0 | 75/100 weight from live fields | `HFi6MtdA…` |
| STENKS | 51 | HIGH | $0 | 75/100 weight from live fields | `2Gc1Lnub…` |
| ELIZABETH | 51 | HIGH | $0 | 75/100 weight from live fields | `3TFhtSGd…` |
| AS | 51 | HIGH | $1,350 | 80/100 weight from live fields | `Pi8iTBdz…` |
| PK | 54 | HIGH | $8 | 80/100 weight from live fields | `2pkXhVYC…` |

Honest limits: this validates separation between two live populations, not prediction of future rugs. Scores move with live data; re-run the script to reproduce. Rows that failed upstream are omitted, never filled in.

_Data by CoinGecko API / GeckoTerminal + Solana RPC._
