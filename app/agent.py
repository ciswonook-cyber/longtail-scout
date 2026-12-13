#!/usr/bin/env python3
"""Longtail Scout — autonomous token due-diligence agent for Solana.

Give it a Solana token mint address (or a ticker to resolve) and it gathers
live onchain market data from the CoinGecko API, computes a transparent,
fully-sourced risk score, and writes a due-diligence memo in which every
figure names the endpoint it came from. Nothing is invented: a field the
API does not return is reported as unavailable, and the score says which
components were missing.

Data sources
------------
Primary: CoinGecko API (onchain endpoints, network=solana).
  - Analyst/Pro key  -> https://pro-api.coingecko.com/api/v3  (x-cg-pro-api-key)
  - Demo key         -> https://api.coingecko.com/api/v3      (x-cg-demo-api-key)
Keyless fallback: GeckoTerminal public API (the public mirror of the same
onchain dataset CoinGecko acquired). Used only when no key is configured
and always labelled in the output. The Analyst-only fields (exact top
holders, mint/freeze authority) are then read directly from the public
Solana JSON-RPC (getTokenLargestAccounts + getAccountInfo), excluding
DEX pool/vault accounts from the concentration figure — so the score
keeps its full weight with no key at all. Override the RPC endpoint
with SOLANA_RPC_URL.

Usage
-----
  python3 agent.py <mint-address|ticker>
  python3 agent.py <mint> --export memo.md
  python3 agent.py <mint> --watch 300        # re-check every 300s, flag changes
  python3 agent.py --watchlist watch.json --once
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone

NETWORK = "solana"
CG_PRO = "https://pro-api.coingecko.com/api/v3"
CG_DEMO = "https://api.coingecko.com/api/v3"
GT_PUBLIC = "https://api.geckoterminal.com/api/v2"
SOLANA_RPC = os.environ.get("SOLANA_RPC_URL", "https://api.mainnet-beta.solana.com")
# Free public endpoints rotated on 429/5xx (public RPCs rate-limit hard).
SOLANA_RPC_FALLBACKS = [SOLANA_RPC, "https://solana-rpc.publicnode.com"]

# DEX programs whose vault/authority accounts must not count as "holders":
# a pool vault holding 40% of supply is liquidity, not whale concentration.
DEX_PROGRAMS = {
    "675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8",  # Raydium AMM v4
    "CAMMCzo5YL8w4VFF8KVHrK22GGUsp5VTaW7grrKgrWqK",  # Raydium CLMM
    "CPMMoo8L3F4NbTegBCKVNunggL7H1ZpdTHKxQB5qKP1C",  # Raydium CPMM
    "whirLbMiicVdio4qvUfM5KAg6Ct8VwpYzGff3uctyCc",   # Orca Whirlpool
    "LBUZKhRxPF3XUpBCjp4YzTKgLccjZhTSDM9YuVaPwxo",   # Meteora DLMM
    "cpamdpZCGKUy5JxQXB4dcpGPiikHawvSWAd6mEn1sGG",   # Meteora DAMM v2
    "Eo7WjKq67rjJQSZxS6z3YkapzY3eMj6X8BNX5EQVn5UaB",  # Meteora DAMM v1
    "6EF8rrecthR5Dkzon8Nwu78hRvfCKubJ14M5uBEwF6P",   # pump.fun bonding curve
    "pAMMBay6oceH9fJKBRHGP5D4bD4sWpmSwMn52FMfXEA",   # PumpSwap
    "1nc1nerator11111111111111111111111111111111",   # burn incinerator
}

# --------------------------------------------------------------------------
# HTTP layer with a small on-disk-free TTL cache (demo keys are rate-limited)
# --------------------------------------------------------------------------
_cache: dict[str, tuple[float, object]] = {}
CACHE_TTL = 120  # seconds


class ApiError(Exception):
    def __init__(self, status: int, message: str, url: str):
        super().__init__(message)
        self.status = status
        self.url = url


def _get_json(url: str, headers: dict, ttl: int = CACHE_TTL):
    now = time.time()
    hit = _cache.get(url)
    if hit and now - hit[0] < ttl:
        return hit[1]
    req = urllib.request.Request(url, headers={"Accept": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:400]
        raise ApiError(e.code, body, url) from e
    except urllib.error.URLError as e:
        raise ApiError(0, str(e.reason), url) from e
    _cache[url] = (now, data)
    return data


def _get_json_connector(url: str, ttl: int = CACHE_TTL):
    """GET via the Muse custom.coingecko connector (local verification
    only). The real key stays in the Secure Vault; a surrogate header is
    swapped in by the connector proxy for registered hosts. Never used
    in deployed builds — those read COINGECKO_API_KEY from the server env."""
    now = time.time()
    hit = _cache.get(url)
    if hit and now - hit[0] < ttl:
        return hit[1]
    sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
    from dynamic_credentials import add_surrogate_to_request, read_json_response

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args):
            raise RuntimeError("redirect refused, verify the endpoint")

    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    add_surrogate_to_request(
        req, "custom.coingecko",
        allowed_hosts=["pro-api.coingecko.com", "api.coingecko.com"],
    )
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=25) as resp:
            data = read_json_response(resp)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:400]
        raise ApiError(e.code, body, url) from e
    except urllib.error.URLError as e:
        raise ApiError(0, str(e.reason), url) from e
    _cache[url] = (now, data)
    return data


@dataclass
class DataClient:
    """CoinGecko-first client. plan: 'pro' | 'demo' | 'connector' | 'keyless'."""

    api_key: str = ""
    plan: str = "keyless"

    @classmethod
    def from_env(cls) -> "DataClient":
        if os.environ.get("COINGECKO_VIA_CONNECTOR", "").strip() == "1":
            return cls("", "connector")
        key = os.environ.get("COINGECKO_API_KEY", "").strip()
        plan = os.environ.get("COINGECKO_PLAN", "pro").strip().lower()
        if not key:
            return cls("", "keyless")
        return cls(key, plan if plan in ("pro", "demo") else "pro")

    @property
    def source_label(self) -> str:
        return {
            "pro": "CoinGecko API (Analyst/Pro key)",
            "connector": "CoinGecko API (Analyst key via secure connector)",
            "demo": "CoinGecko API (Demo key)",
            "keyless": "GeckoTerminal public API + Solana RPC (keyless fallback)",
        }[self.plan]

    def _cg(self, path: str):
        if self.plan == "connector":
            return _get_json_connector(CG_PRO + path)
        if self.plan == "pro":
            return _get_json(CG_PRO + path, {"x-cg-pro-api-key": self.api_key})
        if self.plan == "demo":
            return _get_json(CG_DEMO + path, {"x-cg-demo-api-key": self.api_key})
        raise ApiError(401, "no CoinGecko key configured", path)

    def _gt(self, path: str):
        return _get_json(GT_PUBLIC + path, {})

    def fetch(self, cg_path: str, gt_path: str | None):
        """Return (json, endpoint_label). Falls back to GeckoTerminal only in
        keyless mode, or if CoinGecko rejects the key/plan for that endpoint
        and a public equivalent exists. The label always tells the truth."""
        if self.plan != "keyless":
            try:
                return self._cg(cg_path), f"CoinGecko GET {cg_path}"
            except ApiError as e:
                if gt_path is None or e.status not in (401, 403, 429):
                    raise
                data = self._gt(gt_path)
                return data, f"GeckoTerminal GET {gt_path} (CoinGecko returned {e.status})"
        if gt_path is None:
            raise ApiError(401, "endpoint needs a CoinGecko key", cg_path)
        return self._gt(gt_path), f"GeckoTerminal GET {gt_path}"


# --------------------------------------------------------------------------
# Solana JSON-RPC (free, public): exact holder concentration + mint/freeze
# authority without an Analyst key. Read-only calls only.
# --------------------------------------------------------------------------
def _rpc_batch(calls: list[tuple[str, list]]) -> list:
    """One HTTP round-trip for several JSON-RPC calls. Returns result list
    in call order; raises ApiError on transport/HTTP failure."""
    payload = [{"jsonrpc": "2.0", "id": i, "method": m, "params": p}
               for i, (m, p) in enumerate(calls)]
    replies, last_err = None, None
    for endpoint in SOLANA_RPC_FALLBACKS:
        for attempt in range(2):
            req = urllib.request.Request(
                endpoint, data=json.dumps(payload).encode(),
                headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=25) as resp:
                    replies = json.loads(resp.read().decode("utf-8"))
                break
            except urllib.error.HTTPError as e:
                last_err = ApiError(e.code, e.read().decode(
                    "utf-8", "replace")[:300], endpoint)
                if e.code not in (429, 500, 502, 503):
                    raise last_err from e
                time.sleep(1.5 * (attempt + 1))
            except (urllib.error.URLError, OSError) as e:
                last_err = ApiError(0, str(e), endpoint)
                time.sleep(1.5 * (attempt + 1))
        if replies is not None:
            break
    if replies is None:
        raise last_err or ApiError(0, "RPC unreachable", SOLANA_RPC)
    by_id = {r.get("id"): r for r in replies} if isinstance(replies, list) else {}
    out = []
    for i in range(len(calls)):
        r = by_id.get(i) or {}
        if "error" in r:
            raise ApiError(502, f"RPC {calls[i][0]}: {r['error']}", SOLANA_RPC)
        out.append(r.get("result"))
    return out


def top10_concentration(accounts: list[dict], supply_ui: float) -> dict:
    """Pure: accounts = [{address, owner, owner_program, ui_amount}].
    Excludes DEX pool/vault + burn accounts, returns top-10 share of
    supply among the remaining (real) holders."""
    kept, excluded = [], []
    for a in accounts:
        if (a.get("owner") in DEX_PROGRAMS
                or a.get("owner_program") in DEX_PROGRAMS):
            excluded.append(a)
        else:
            kept.append(a)
    kept.sort(key=lambda a: a.get("ui_amount") or 0, reverse=True)
    top10 = (100 * sum(a.get("ui_amount") or 0 for a in kept[:10]) / supply_ui
             if supply_ui and kept else None)
    return {"top10_pct": top10, "holders": kept[:10],
            "excluded_count": len(excluded),
            "excluded_pct": (100 * sum(a.get("ui_amount") or 0
                                       for a in excluded) / supply_ui
                             if supply_ui else 0.0)}


def solana_rpc_security(mint: str) -> dict:
    """Holder concentration + mint/freeze authority straight from chain.
    Authority/supply are cheap calls and always attempted; the largest-
    accounts call is expensive and public RPCs throttle it, so it is
    best-effort — its failure never loses the authority fields."""
    supply, mint_info = _rpc_batch([
        ("getTokenSupply", [mint]),
        ("getAccountInfo", [mint, {"encoding": "jsonParsed"}]),
    ])
    supply_ui = _f((supply or {}).get("value", {}).get("uiAmount"))
    parsed = (((mint_info or {}).get("value") or {}).get("data") or {}) \
        .get("parsed", {}).get("info", {})
    largest = None
    for attempt in range(2):
        try:
            largest = _rpc_batch([("getTokenLargestAccounts", [mint])])[0]
            break
        except ApiError:
            if attempt == 0:
                time.sleep(4)  # public RPC throttles this call specifically
    rows = (largest or {}).get("value") or []
    accounts = []
    if rows:
        infos = _rpc_batch([("getMultipleAccounts",
                             [[r["address"] for r in rows],
                              {"encoding": "jsonParsed"}])])[0]
        owners = []
        for r, info in zip(rows, (infos or {}).get("value") or []):
            p = ((info or {}).get("data") or {}).get("parsed", {}) \
                .get("info", {})
            owner = p.get("owner")
            owners.append(owner)
            accounts.append({"address": r["address"], "owner": owner,
                             "ui_amount": _f(r.get("uiAmount"), 0) or 0})
        # A vault's owner is a pool PDA; that PDA account is itself owned
        # by the DEX program. Check the owners' owners to spot vaults.
        known = [o for o in owners if o]
        if known:
            owner_infos = _rpc_batch([("getMultipleAccounts", [known, {}])])[0]
            program_of = {o: (i or {}).get("owner") for o, i in
                          zip(known, (owner_infos or {}).get("value") or [])}
            for a in accounts:
                a["owner_program"] = program_of.get(a.get("owner"))
    conc = top10_concentration(accounts, supply_ui or 0)
    return {
        "top10_pct": conc["top10_pct"],
        "excluded_count": conc["excluded_count"],
        "excluded_pct": conc["excluded_pct"],
        "mint_authority": parsed.get("mintAuthority"),
        "freeze_authority": parsed.get("freezeAuthority"),
        "supply_ui": supply_ui,
    }


# --------------------------------------------------------------------------
# Agent: gather -> score -> memo
# --------------------------------------------------------------------------
def _f(v, default=None):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


@dataclass
class Report:
    address: str
    fetched_at: str
    source_label: str
    token: dict = field(default_factory=dict)
    info: dict = field(default_factory=dict)
    pools: list = field(default_factory=list)
    holders: list = field(default_factory=list)
    rpc_security: dict = field(default_factory=dict)
    ohlcv: list = field(default_factory=list)
    sources: dict = field(default_factory=dict)   # field -> endpoint label
    unavailable: list = field(default_factory=list)
    score: dict = field(default_factory=dict)


def resolve_ticker(client: DataClient, query: str) -> str:
    """Resolve a ticker/name to the mint of its deepest Solana pool."""
    q = urllib.parse.quote(query)
    data, label = client.fetch(
        f"/onchain/search/pools?query={q}&network={NETWORK}",
        f"/search/pools?query={q}&network={NETWORK}",
    )
    pools = data.get("data") or []
    if not pools:
        raise ApiError(404, f"no Solana pool found for '{query}'", label)
    # deepest pool whose base token symbol matches the query wins
    def reserve(p):
        return _f(p["attributes"].get("reserve_in_usd"), 0) or 0

    pools.sort(key=reserve, reverse=True)
    named = [p for p in pools
             if p["attributes"].get("name", "").split("/")[0].strip().lower()
             == query.lower()]
    candidates = []
    for p in (named or pools):
        mint = p["relationships"]["base_token"]["data"]["id"].split("_", 1)[1]
        if mint not in candidates:
            candidates.append(mint)
    # Ticker clones fake deep pools and even fake pool names. Verify each
    # candidate mint against the token endpoint: the token's own symbol
    # must match the query, then largest real total reserve wins.
    best, best_key = candidates[0], (-1, -1.0)
    for mint in candidates[:5]:
        try:
            data, _ = client.fetch(
                f"/onchain/networks/{NETWORK}/tokens/{mint}",
                f"/networks/{NETWORK}/tokens/{mint}")
            attrs = (data.get("data") or {}).get("attributes") or {}
            total = _f(attrs.get("total_reserve_in_usd"), 0) or 0
            symbol_match = int((attrs.get("symbol") or "").lower()
                               == query.lower())
            if (symbol_match, total) > best_key:
                best, best_key = mint, (symbol_match, total)
        except ApiError:
            continue
    return best


def gather(client: DataClient, address: str) -> Report:
    rep = Report(
        address=address,
        fetched_at=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        source_label=client.source_label,
    )
    # 1) token market data + top pools
    data, label = client.fetch(
        f"/onchain/networks/{NETWORK}/tokens/{address}?include=top_pools",
        f"/networks/{NETWORK}/tokens/{address}?include=top_pools",
    )
    rep.token = (data.get("data") or {}).get("attributes") or {}
    rep.sources["token"] = label
    included = {i["id"]: i for i in data.get("included") or []}
    pool_ids = [
        r["id"]
        for r in ((data.get("data") or {}).get("relationships", {})
                  .get("top_pools", {}).get("data") or [])
    ]
    rep.pools = [included[i]["attributes"] for i in pool_ids if i in included]

    # 2) token info: GT score, mint/freeze authority, holder distribution
    try:
        data, label = client.fetch(
            f"/onchain/networks/{NETWORK}/tokens/{address}/info",
            f"/networks/{NETWORK}/tokens/{address}/info",
        )
        rep.info = (data.get("data") or {}).get("attributes") or {}
        rep.sources["info"] = label
    except ApiError as e:
        rep.unavailable.append(f"token info ({e.status})")

    # 3) top holders (Analyst+ on CoinGecko; no public equivalent)
    try:
        data, label = client.fetch(
            f"/onchain/networks/{NETWORK}/tokens/{address}/top_holders", None
        )
        rows = data.get("data") or []
        if isinstance(rows, dict):
            rows = rows.get("attributes", {}).get("holders") or []
        rep.holders = rows
        rep.sources["holders"] = label
    except ApiError:
        pass  # Solana RPC fallback below covers this without a key

    # 3b) Solana RPC: exact concentration + authorities, free for everyone.
    # Runs when Analyst holders are missing (or info lacked authorities).
    if not rep.holders or "mint_authority" not in rep.info:
        try:
            rep.rpc_security = solana_rpc_security(address)
            rep.sources["holders+authority"] = (
                "Solana JSON-RPC getTokenLargestAccounts + getAccountInfo "
                "(pool/vault accounts excluded)")
            if not rep.holders and rep.rpc_security.get("top10_pct") is None:
                rep.unavailable.append("holder concentration (RPC returned no supply)")
        except ApiError as e:
            has_dist = bool((rep.info.get("holders") or {})
                            .get("distribution_percentage"))
            if not rep.holders and not has_dist:
                rep.unavailable.append(f"top holders (RPC fallback failed: {e.status})")

    # 4) daily candles of the deepest pool (price history)
    if rep.pools:
        pool_addr = rep.pools[0].get("address")
        try:
            data, label = client.fetch(
                f"/onchain/networks/{NETWORK}/pools/{pool_addr}/ohlcv/day?limit=30",
                f"/networks/{NETWORK}/pools/{pool_addr}/ohlcv/day?limit=30",
            )
            rep.ohlcv = ((data.get("data") or {}).get("attributes") or {}).get("ohlcv_list") or []
            rep.sources["ohlcv"] = label
        except ApiError as e:
            rep.unavailable.append(f"OHLCV history ({e.status})")
    return rep


# --------------------------------------------------------------------------
# Transparent risk score. 0 = safest, 100 = riskiest. Every component is
# computed from a named API field; missing data is excluded and the
# remaining weights are renormalised, with the gap stated in the memo.
# --------------------------------------------------------------------------
def band_for(score) -> str:
    if score is None:
        return "UNKNOWN"
    return ("LOW" if score < 25 else "MODERATE" if score < 50
            else "HIGH" if score < 75 else "EXTREME")


def risk_score(rep: Report) -> dict:
    t, info = rep.token, rep.info
    parts = []  # (name, points_earned, max_points, evidence)

    reserve = _f(t.get("total_reserve_in_usd"))
    if reserve is None and rep.pools:
        reserve = sum(_f(p.get("reserve_in_usd"), 0) or 0 for p in rep.pools)
    if reserve is not None:
        # $1k -> full risk, $10M+ -> ~0. log10 scale between 3 and 7.
        pts = 25 * max(0.0, min(1.0, (7 - math.log10(max(reserve, 1))) / 4))
        parts.append(("Liquidity depth", pts, 25,
                      f"total reserve ${reserve:,.0f} across top pools"))
    fdv = _f(t.get("fdv_usd"))
    if fdv:
        if reserve:
            ratio = fdv / reserve
            pts = 15 * max(0.0, min(1.0, (math.log10(max(ratio, 1)) - 0.5) / 2))
            evidence = f"FDV ${fdv:,.0f} is {ratio:,.1f}x the pool reserve"
        else:
            pts, evidence = 15.0, f"FDV ${fdv:,.0f} with no measurable pool reserve"
        parts.append(("FDV vs liquidity", pts, 15, evidence))
    if rep.holders:
        pcts = sorted((_f(h.get("percentage"), 0) or 0 for h in rep.holders),
                      reverse=True)
        top10 = sum(pcts[:10])
        pts = 20 * max(0.0, min(1.0, (top10 - 10) / 70))
        parts.append(("Holder concentration", pts, 20,
                      f"top 10 holders control {top10:.1f}% of supply"))
    elif rep.rpc_security.get("top10_pct") is not None:
        top10 = rep.rpc_security["top10_pct"]
        pts = 20 * max(0.0, min(1.0, (top10 - 10) / 70))
        parts.append(("Holder concentration", pts, 20,
                      f"top 10 non-pool holders control {top10:.1f}% of supply "
                      f"(Solana RPC; {rep.rpc_security['excluded_count']} pool/vault "
                      f"accounts holding {rep.rpc_security['excluded_pct']:.1f}% excluded)"))
    elif info.get("holders"):
        dist = info["holders"].get("distribution_percentage") or {}
        top10 = _f(dist.get("top_10"))
        if top10 is not None:
            pts = 20 * max(0.0, min(1.0, (top10 - 10) / 70))
            parts.append(("Holder concentration", pts, 20,
                          f"top 10 holders control {top10:.1f}% of supply (info distribution)"))
    rpc = rep.rpc_security
    if ("mint_authority" in info or "freeze_authority" in info
            or "mint_authority" in rpc):
        # API returns "yes"/"no" (or an address on some plans); RPC returns
        # the authority address or null when revoked.
        def active(v):
            return v not in (None, "", "no", "No", False)
        mint = info.get("mint_authority", rpc.get("mint_authority"))
        freeze = info.get("freeze_authority", rpc.get("freeze_authority"))
        pts = (10 if active(mint) else 0) + (10 if active(freeze) else 0)
        honeypot = info.get("is_honeypot")
        parts.append(("Mint/freeze authority", pts, 20,
                      f"mint authority {'ACTIVE' if active(mint) else 'revoked'}, "
                      f"freeze authority {'ACTIVE' if active(freeze) else 'revoked'}"
                      + (f", honeypot check: {honeypot}" if honeypot else "")))
    gt = _f(info.get("gt_score"))
    if gt is not None:
        parts.append(("GT Score (inverse)", 10 * (1 - gt / 100), 10,
                      f"GeckoTerminal score {gt:.0f}/100"))
    if rep.pools:
        created = [p.get("pool_created_at") for p in rep.pools if p.get("pool_created_at")]
        if created:
            oldest = min(created)
            age_days = (datetime.now(timezone.utc)
                        - datetime.fromisoformat(oldest.replace("Z", "+00:00"))).days
            pts = 5 * max(0.0, min(1.0, 1 - age_days / 180))
            parts.append(("Pool age", pts, 5,
                          f"oldest top pool created {oldest[:10]} ({age_days}d ago)"))
    vol = _f((t.get("volume_usd") or {}).get("h24"))
    if vol is not None and reserve:
        churn = vol / reserve
        pts = 5 * max(0.0, min(1.0, (churn - 0.5) / 4))
        parts.append(("Volume churn", pts, 5,
                      f"24h volume ${vol:,.0f} = {churn:.2f}x reserve"))

    earned = sum(p[1] for p in parts)
    possible = sum(p[2] for p in parts)
    score = round(100 * earned / possible) if possible else None
    band = band_for(score)
    return {"score": score, "band": band, "parts": parts,
            "coverage": f"{possible}/100 weight from live fields"}


def memo_markdown(rep: Report) -> str:
    t, info, s = rep.token, rep.info, rep.score
    name = info.get("name") or t.get("name") or "Unknown token"
    symbol = info.get("symbol") or t.get("symbol") or "?"
    price = _f(t.get("price_usd"))
    lines = [
        f"# Due-diligence memo — {name} ({symbol})",
        "",
        f"- **Mint:** `{rep.address}` (Solana)",
        f"- **Fetched:** {rep.fetched_at} · **Source:** {rep.source_label}",
        f"- **Risk score:** **{s['score']}/100 — {s['band']}** "
        f"(computed by Longtail Scout, not a CoinGecko field; {s['coverage']})",
        "",
        "## Market snapshot",
        f"- Price: ${price:,.8g}" if price else "- Price: unavailable",
        f"- FDV: ${_f(t.get('fdv_usd'), 0):,.0f} · Market cap: "
        f"{('$' + format(_f(t.get('market_cap_usd')), ',.0f')) if _f(t.get('market_cap_usd')) else 'unavailable'}",
        f"- Total pool reserve: ${_f(t.get('total_reserve_in_usd'), 0):,.0f}",
        f"- 24h volume: ${_f((t.get('volume_usd') or {}).get('h24'), 0):,.0f}",
    ]
    if rep.pools:
        p = rep.pools[0]
        chg = (p.get("price_change_percentage") or {}).get("h24")
        lines.append(f"- Deepest pool: {p.get('name')} · reserve "
                     f"${_f(p.get('reserve_in_usd'), 0):,.0f} · 24h change {chg}%")
    lines += ["", "## Risk score breakdown"]
    for name_, pts, mx, evidence in s["parts"]:
        lines.append(f"- **{name_}:** {pts:.1f}/{mx} — {evidence}")
    if rep.unavailable:
        lines += ["", "## Unavailable data (not guessed)"]
        lines += [f"- {u}" for u in rep.unavailable]
    lines += ["", "## Sources (every figure above)"]
    lines += [f"- {k}: `{v}`" for k, v in rep.sources.items()]
    lines += ["", "_Data by CoinGecko API. Score formula is documented in the "
                  "README; this memo is research, not financial advice._"]
    return "\n".join(lines) + "\n"


def run_once(client: DataClient, query: str) -> Report:
    address = query if len(query) >= 32 else resolve_ticker(client, query)
    rep = gather(client, address)
    rep.score = risk_score(rep)
    return rep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Longtail Scout — Solana token DD agent")
    ap.add_argument("query", nargs="?", help="mint address or ticker, e.g. BONK")
    ap.add_argument("--export", metavar="FILE", help="also write the memo to FILE")
    ap.add_argument("--watch", type=int, metavar="SECONDS",
                    help="re-check on an interval and flag score/price/liquidity changes")
    ap.add_argument("--watchlist", metavar="FILE",
                    help='JSON list of {"query": "..."} entries to check')
    ap.add_argument("--once", action="store_true", help="with --watchlist: single pass")
    args = ap.parse_args(argv)
    client = DataClient.from_env()

    if args.watchlist:
        entries = json.load(open(args.watchlist))
        for e in entries:
            rep = run_once(client, e["query"])
            print(f"{rep.token.get('symbol', e['query'])}: risk "
                  f"{rep.score['score']}/100 ({rep.score['band']}) · "
                  f"price ${rep.token.get('price_usd')} · reserve "
                  f"${_f(rep.token.get('total_reserve_in_usd'), 0):,.0f}")
        return 0
    if not args.query:
        ap.error("give a mint address or ticker (or --watchlist)")

    prev = None
    while True:
        rep = run_once(client, args.query)
        memo = memo_markdown(rep)
        print(memo)
        if args.export:
            with open(args.export, "w") as fh:
                fh.write(memo)
            print(f"[memo written to {args.export}]", file=sys.stderr)
        if not args.watch:
            return 0
        if prev is not None:
            d_score = rep.score["score"] - prev.score["score"]
            p_now, p_old = _f(rep.token.get("price_usd")), _f(prev.token.get("price_usd"))
            if d_score or (p_now and p_old and abs(p_now / p_old - 1) > 0.05):
                print(f"⚠ CHANGE since last check: score {prev.score['score']} → "
                      f"{rep.score['score']}, price {p_old} → {p_now}",
                      file=sys.stderr)
        prev = rep
        time.sleep(args.watch)


if __name__ == "__main__":
    raise SystemExit(main())
