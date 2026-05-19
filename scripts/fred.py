#!/usr/bin/env python3
"""FRED (St. Louis Fed) macro time series client.

Requires FRED_API_KEY in .env. Free key: https://fred.stlouisfed.org/docs/api/api_key.html

Subcommands:
    series <ID> [--start YYYY-MM-DD] [--end YYYY-MM-DD]
    latest <ID>                Return most recent observation
    info <ID>                  Series metadata (title, units, frequency)
    search <QUERY>             Find a series ID

Common series IDs (curated):
    DGS10           10-Year Treasury constant maturity
    DGS2            2-Year Treasury
    DFF             Federal Funds rate
    CPIAUCSL        CPI all urban consumers (SA)
    CPILFESL        Core CPI (SA)
    UNRATE          Unemployment rate
    PAYEMS          Total nonfarm payrolls
    GDPC1           Real GDP
    M2SL            M2 money supply
    DEXUSEU         USD/EUR
    VIXCLS          CBOE VIX
    BAMLH0A0HYM2    HY OAS
    T10Y2Y          10y-2y spread
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cache import cache_get, cache_put  # noqa: E402

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

BASE = "https://api.stlouisfed.org/fred"


def _key() -> str:
    k = os.environ.get("FRED_API_KEY", "").strip()
    if not k:
        sys.exit("FRED_API_KEY not set. Get a free key at "
                 "https://fred.stlouisfed.org/docs/api/api_key.html and add to .env")
    return k


def _get(endpoint: str, params: dict, *, ttl: int = 86400) -> dict:
    params = {**params, "api_key": _key(), "file_type": "json"}
    cache_key = f"{endpoint}?{json.dumps({k: v for k, v in params.items() if k != 'api_key'}, sort_keys=True)}"
    hit = cache_get("fred", cache_key, ttl_seconds=ttl)
    if hit is not None:
        return hit
    r = requests.get(f"{BASE}/{endpoint}", params=params, timeout=30)
    r.raise_for_status()
    data = r.json()
    cache_put("fred", cache_key, data)
    return data


def series(sid: str, start: str | None = None, end: str | None = None) -> dict:
    params: dict = {"series_id": sid}
    if start:
        params["observation_start"] = start
    if end:
        params["observation_end"] = end
    raw = _get("series/observations", params, ttl=86400)
    obs = [
        {"date": o["date"], "value": float(o["value"]) if o["value"] not in (".", "") else None}
        for o in raw.get("observations", [])
    ]
    return {"series_id": sid.upper(), "count": len(obs), "observations": obs}


def latest(sid: str) -> dict:
    raw = series(sid)
    obs = [o for o in raw["observations"] if o["value"] is not None]
    if not obs:
        return {"series_id": sid.upper(), "value": None}
    last = obs[-1]
    return {"series_id": sid.upper(), "date": last["date"], "value": last["value"]}


def info(sid: str) -> dict:
    return _get("series", {"series_id": sid}, ttl=86400 * 7)


def search(query: str) -> dict:
    return _get("series/search", {"search_text": query}, ttl=86400 * 7)


def main():
    p = argparse.ArgumentParser(description="FRED client")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("series"); s.add_argument("id"); s.add_argument("--start"); s.add_argument("--end")
    sub.add_parser("latest").add_argument("id")
    sub.add_parser("info").add_argument("id")
    sub.add_parser("search").add_argument("query")
    args = p.parse_args()

    if args.cmd == "series":
        out = series(args.id, args.start, args.end)
    elif args.cmd == "latest":
        out = latest(args.id)
    elif args.cmd == "info":
        out = info(args.id)
    elif args.cmd == "search":
        out = search(args.query)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
