#!/usr/bin/env python3
"""Live validation of the risk scorer — no fabricated numbers.

Cohorts (defined before looking at scores):
  established : well-known Solana tokens resolved by ticker (deepest real
                pool wins, clones rejected by the resolver)
  risky       : base tokens of the newest Solana pools on GeckoTerminal
                with total reserve < $50k — brand-new, thin-liquidity
                tokens, the population rugs come from

Every row is a live run of the same keyless pipeline a public visitor
gets (GeckoTerminal + Solana RPC fallback). Writes docs/validation.md.
Usage: python3 scripts/validate.py
"""
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "app"))
import agent  # noqa: E402

ESTABLISHED = ["BONK", "WIF", "JUP", "PYTH", "RAY", "ORCA", "POPCAT",
               "MEW", "RENDER", "HNT"]
RISKY_RESERVE_CAP = 50_000
RISKY_N = 10


def risky_mints(client) -> list[str]:
    mints = []
    for page in (1, 2, 3):
        data, _ = client.fetch(
            f"/onchain/networks/solana/new_pools?page={page}",
            f"/networks/solana/new_pools?page={page}")
        for pool in data.get("data") or []:
            reserve = agent._f(pool["attributes"].get("reserve_in_usd"), 0) or 0
            mint = pool["relationships"]["base_token"]["data"]["id"] \
                .split("_", 1)[1]
            if reserve < RISKY_RESERVE_CAP and mint not in mints:
                mints.append(mint)
            if len(mints) >= RISKY_N:
                return mints
        time.sleep(2)
    return mints


def run_cohort(client, queries):
    rows = []
    for q in queries:
        try:
            rep = agent.run_once(client, q)
            rows.append({
                "symbol": rep.token.get("symbol") or q,
                "mint": rep.address,
                "score": rep.score["score"], "band": rep.score["band"],
                "coverage": rep.score["coverage"],
                "reserve": agent._f(rep.token.get("total_reserve_in_usd"), 0) or 0,
            })
            print(f"  {rows[-1]['symbol']}: {rows[-1]['score']} "
                  f"{rows[-1]['band']} ({rows[-1]['coverage']})", flush=True)
        except agent.ApiError as e:
            print(f"  {q}: FAILED upstream {e.status} — row omitted, "
                  f"not invented", flush=True)
        time.sleep(2.5)  # respect public rate limits
    return rows


def table(rows):
    out = ["| Token | Score | Band | Reserve | Coverage | Mint |",
           "|---|---|---|---|---|---|"]
    for r in sorted(rows, key=lambda r: r["score"]):
        out.append(f"| {r['symbol']} | {r['score']} | {r['band']} | "
                   f"${r['reserve']:,.0f} | {r['coverage']} | "
                   f"`{r['mint'][:8]}…` |")
    return out


def main():
    client = agent.DataClient("", "keyless")
    print("established cohort…")
    est = run_cohort(client, ESTABLISHED)
    print("risky cohort (new pools, reserve < $50k)…")
    risky = run_cohort(client, risky_mints(client))
    est_scores = [r["score"] for r in est]
    risky_scores = [r["score"] for r in risky]
    # separation: share of risky scoring above the established median
    med_est = statistics.median(est_scores)
    above = sum(1 for s in risky_scores if s > med_est)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Scorer validation — live run, no fabricated numbers",
        "",
        f"Run {now} with `scripts/validate.py`, keyless pipeline "
        "(GeckoTerminal public API + Solana JSON-RPC fallback) — the same "
        "path a public visitor gets. Cohorts were defined before scoring:",
        "",
        "- **Established**: well-known Solana tokens by ticker.",
        "- **Risky**: base tokens of the newest Solana pools with total "
        "reserve < $50k (brand-new, thin liquidity).",
        "",
        f"**Result: established median {med_est:.0f}/100 "
        f"(range {min(est_scores)}–{max(est_scores)}, n={len(est)}); "
        f"risky median {statistics.median(risky_scores):.0f}/100 "
        f"(range {min(risky_scores)}–{max(risky_scores)}, n={len(risky)}). "
        f"{above}/{len(risky)} risky tokens score above the established "
        "median.**",
        "",
        "## Established cohort", "", *table(est), "",
        "## Risky cohort (new pools, reserve < $50k)", "", *table(risky), "",
        "Honest limits: this validates separation between two live "
        "populations, not prediction of future rugs. Scores move with "
        "live data; re-run the script to reproduce. Rows that failed "
        "upstream are omitted, never filled in.",
        "",
        "_Data by CoinGecko API / GeckoTerminal + Solana RPC._",
    ]
    out = Path(__file__).parent.parent / "docs" / "validation.md"
    out.write_text("\n".join(lines) + "\n")
    print(f"\nwrote {out}")
    print("\n".join(lines[8:12]))


if __name__ == "__main__":
    main()
