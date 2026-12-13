#!/usr/bin/env python3
"""Unit tests: score normalisation, band boundaries, RPC concentration.
Run: python3 -m unittest discover -s tests -v   (no network, no key)"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "app"))
import agent  # noqa: E402


def rep(token=None, info=None, holders=None, rpc=None, pools=None):
    r = agent.Report(address="x" * 44, fetched_at="t", source_label="test")
    r.token, r.info = token or {}, info or {}
    r.holders, r.rpc_security, r.pools = holders or [], rpc or {}, pools or []
    return r


class BandBoundaries(unittest.TestCase):
    def test_edges(self):
        cases = [(0, "LOW"), (24, "LOW"), (25, "MODERATE"), (49, "MODERATE"),
                 (50, "HIGH"), (74, "HIGH"), (75, "EXTREME"), (100, "EXTREME"),
                 (None, "UNKNOWN")]
        for score, band in cases:
            self.assertEqual(agent.band_for(score), band, score)


class Normalisation(unittest.TestCase):
    def test_no_data_is_unknown_not_zero(self):
        s = agent.risk_score(rep())
        self.assertIsNone(s["score"])
        self.assertEqual(s["band"], "UNKNOWN")
        self.assertEqual(s["coverage"], "0/100 weight from live fields")

    def test_missing_fields_renormalise(self):
        # Only liquidity present: $1k reserve = full risk on 25 weight,
        # renormalised to 100 — coverage must say 25/100, not hide the gap.
        s = agent.risk_score(rep(token={"total_reserve_in_usd": "1000"}))
        self.assertEqual(s["score"], 100)
        self.assertEqual(s["coverage"], "25/100 weight from live fields")

    def test_deep_liquidity_scores_zero_on_that_component(self):
        s = agent.risk_score(rep(token={"total_reserve_in_usd": "50000000"}))
        self.assertEqual(s["score"], 0)
        self.assertEqual(s["band"], "LOW")

    def test_garbage_numbers_are_ignored_not_crashed(self):
        s = agent.risk_score(rep(token={"total_reserve_in_usd": "n/a",
                                        "fdv_usd": None},
                                 info={"gt_score": "high"}))
        self.assertIsNone(s["score"])

    def test_rpc_concentration_used_without_analyst_holders(self):
        s = agent.risk_score(rep(rpc={"top10_pct": 80.0, "excluded_count": 2,
                                      "excluded_pct": 30.0,
                                      "mint_authority": None,
                                      "freeze_authority": None}))
        names = {p[0]: p for p in s["parts"]}
        self.assertAlmostEqual(names["Holder concentration"][1], 20.0)
        self.assertEqual(names["Mint/freeze authority"][1], 0)
        self.assertIn("pool/vault", names["Holder concentration"][3])

    def test_active_authorities_cost_10_each(self):
        s = agent.risk_score(rep(info={"mint_authority": "yes",
                                       "freeze_authority": "no"}))
        self.assertEqual(s["parts"][0][1], 10)
        s = agent.risk_score(rep(rpc={"mint_authority": "SomeAddr111",
                                      "freeze_authority": "OtherAddr11"}))
        self.assertEqual(s["parts"][0][1], 20)


class RpcConcentration(unittest.TestCase):
    def test_pool_vault_excluded(self):
        dex = next(iter(agent.DEX_PROGRAMS))
        accounts = [
            {"address": "vault", "owner": "PoolPDA", "owner_program": dex,
             "ui_amount": 400.0},
            {"address": "whale", "owner": "WalletA",
             "owner_program": "11111111111111111111111111111111",
             "ui_amount": 100.0},
        ] + [{"address": f"h{i}", "owner": f"W{i}", "owner_program": None,
              "ui_amount": 10.0} for i in range(12)]
        c = agent.top10_concentration(accounts, 1000.0)
        self.assertEqual(c["excluded_count"], 1)
        self.assertAlmostEqual(c["excluded_pct"], 40.0)
        # whale 100 + nine 10s = 190/1000
        self.assertAlmostEqual(c["top10_pct"], 19.0)

    def test_zero_supply_is_none_not_division_error(self):
        c = agent.top10_concentration(
            [{"address": "a", "owner": "w", "ui_amount": 5.0}], 0)
        self.assertIsNone(c["top10_pct"])


if __name__ == "__main__":
    unittest.main()
