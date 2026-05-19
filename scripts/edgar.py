#!/usr/bin/env python3
"""SEC EDGAR client for `fin`.

Fair-access policy requires a User-Agent identifying you. Set EDGAR_UA in
.env (e.g. EDGAR_UA="Your Name your@email.com") or pass --ua.

Subcommands:
    cik <TICKER>                   Look up CIK for a ticker
    submissions <TICKER>           List recent filings for an issuer
    filing <TICKER> <FORM>         Latest filing of a given form (10-K, 10-Q, 8-K, ...)
    fundamentals <TICKER>          Pull company facts (XBRL) — revenue, EPS, etc.
    fulltext <QUERY>               EDGAR full-text search
    insider <TICKER>               Latest Form 4 transactions

All responses are cached under .cache/edgar/. Filings cache forever
(immutable); submissions list caches 24h.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Optional

import requests
from dotenv import load_dotenv

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cache import cache_get, cache_put  # noqa: E402

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

EDGAR_BASE = "https://www.sec.gov"
EDGAR_DATA = "https://data.sec.gov"
EDGAR_FTS = "https://efts.sec.gov/LATEST/search-index"

# rate limit: SEC allows 10 req/sec. We sleep 0.12s between calls.
_LAST_CALL = 0.0


def _ua() -> str:
    ua = os.environ.get("EDGAR_UA", "").strip()
    if not ua:
        sys.exit("EDGAR_UA not set. Add to .env: EDGAR_UA=\"Your Name your@email.com\"")
    return ua


def _get(url: str, params: dict | None = None, *, cache_ttl: Optional[int] = None) -> Any:
    """GET with SEC-compliant UA, cache, and rate limit."""
    global _LAST_CALL
    cache_key = f"{url}?{json.dumps(params or {}, sort_keys=True)}"
    hit = cache_get("edgar", cache_key, ttl_seconds=cache_ttl)
    if hit is not None:
        return hit

    # rate limit
    elapsed = time.time() - _LAST_CALL
    if elapsed < 0.12:
        time.sleep(0.12 - elapsed)

    headers = {"User-Agent": _ua(), "Accept-Encoding": "gzip, deflate"}
    r = requests.get(url, params=params, headers=headers, timeout=30)
    _LAST_CALL = time.time()
    r.raise_for_status()
    try:
        data = r.json()
    except ValueError:
        data = {"_raw_text": r.text}
    cache_put("edgar", cache_key, data)
    return data


def cik_for_ticker(ticker: str) -> str:
    """EDGAR ticker→CIK mapping. Cached forever (refreshed quarterly upstream)."""
    mapping = _get(f"{EDGAR_BASE}/files/company_tickers.json", cache_ttl=86400 * 30)
    t = ticker.upper()
    for _, row in mapping.items():
        if row.get("ticker", "").upper() == t:
            return str(row["cik_str"]).zfill(10)
    sys.exit(f"ticker not found: {ticker}")


def submissions(ticker: str) -> dict:
    """Recent filings list. Caches 24h."""
    cik = cik_for_ticker(ticker)
    return _get(f"{EDGAR_DATA}/submissions/CIK{cik}.json", cache_ttl=86400)


def latest_filing(ticker: str, form: str) -> dict:
    """Find the latest filing of `form` (e.g. '10-K', '10-Q', '8-K')."""
    sub = submissions(ticker)
    recent = sub.get("filings", {}).get("recent", {})
    forms = recent.get("form", [])
    accs = recent.get("accessionNumber", [])
    dates = recent.get("filingDate", [])
    primary = recent.get("primaryDocument", [])
    cik = sub["cik"]
    form = form.upper()
    for i, f in enumerate(forms):
        if f.upper() == form:
            acc_nodash = accs[i].replace("-", "")
            return {
                "ticker": ticker.upper(),
                "cik": cik,
                "form": f,
                "filed": dates[i],
                "accession": accs[i],
                "primary_document": primary[i],
                "url": f"{EDGAR_BASE}/Archives/edgar/data/{int(cik)}/{acc_nodash}/{primary[i]}",
                "index_url": f"{EDGAR_BASE}/cgi-bin/browse-edgar?action=getcompany&CIK={cik}&type={form}",
            }
    sys.exit(f"no {form} found for {ticker}")


def company_facts(ticker: str) -> dict:
    """XBRL company facts (financial line items across time). Caches forever
    by accession; we re-pull when caller passes --refresh."""
    cik = cik_for_ticker(ticker)
    # immutable per accession, but the aggregate file updates with new
    # filings. Cache 24h to balance freshness vs. throughput.
    return _get(f"{EDGAR_DATA}/api/xbrl/companyfacts/CIK{cik}.json", cache_ttl=86400)


def fundamentals_summary(ticker: str) -> dict:
    """Extract common financial line items in a flat structure."""
    facts = company_facts(ticker)
    us_gaap = facts.get("facts", {}).get("us-gaap", {})
    wanted = {
        "Revenues": "revenue",
        "RevenueFromContractWithCustomerExcludingAssessedTax": "revenue",
        "NetIncomeLoss": "net_income",
        "EarningsPerShareDiluted": "eps_diluted",
        "Assets": "assets",
        "Liabilities": "liabilities",
        "StockholdersEquity": "equity",
        "CashAndCashEquivalentsAtCarryingValue": "cash",
        "LongTermDebtNoncurrent": "long_term_debt",
        "OperatingIncomeLoss": "operating_income",
        "GrossProfit": "gross_profit",
    }
    out: dict[str, list[dict]] = {}
    for gaap_key, our_key in wanted.items():
        if gaap_key not in us_gaap:
            continue
        units = us_gaap[gaap_key].get("units", {})
        # prefer USD; for EPS prefer USD/shares
        for unit_key in ("USD", "USD/shares", "shares"):
            if unit_key in units:
                rows = sorted(units[unit_key], key=lambda r: r.get("end", ""), reverse=True)
                out.setdefault(our_key, []).extend([
                    {
                        "end": r.get("end"),
                        "value": r.get("val"),
                        "fp": r.get("fp"),
                        "fy": r.get("fy"),
                        "form": r.get("form"),
                        "filed": r.get("filed"),
                        "unit": unit_key,
                    }
                    for r in rows[:20]
                ])
                break
    return {"ticker": ticker.upper(), "cik": facts.get("cik"), "entity_name": facts.get("entityName"), "series": out}


def fulltext_search(query: str, forms: list[str] | None = None, dateRange: str = "custom",
                    startdt: str | None = None, enddt: str | None = None) -> dict:
    """EDGAR full-text search. Cache 7 days."""
    params: dict[str, Any] = {"q": query}
    if forms:
        params["forms"] = ",".join(forms)
    if startdt:
        params["dateRange"] = "custom"
        params["startdt"] = startdt
    if enddt:
        params["enddt"] = enddt
    return _get(EDGAR_FTS, params=params, cache_ttl=86400 * 7)


def insider_transactions(ticker: str, n: int = 25) -> list[dict]:
    """Recent Form 4 filings (insider buy/sell)."""
    sub = submissions(ticker)
    recent = sub.get("filings", {}).get("recent", {})
    forms = recent.get("form", [])
    accs = recent.get("accessionNumber", [])
    dates = recent.get("filingDate", [])
    primary = recent.get("primaryDocument", [])
    cik = sub["cik"]
    out = []
    for i, f in enumerate(forms):
        if f.upper() == "4":
            acc_nodash = accs[i].replace("-", "")
            out.append({
                "filed": dates[i],
                "accession": accs[i],
                "url": f"{EDGAR_BASE}/Archives/edgar/data/{int(cik)}/{acc_nodash}/{primary[i]}",
            })
            if len(out) >= n:
                break
    return out


def main():
    p = argparse.ArgumentParser(description="SEC EDGAR client")
    p.add_argument("--ua", help="override EDGAR_UA env var")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("cik").add_argument("ticker")
    sub.add_parser("submissions").add_argument("ticker")
    f = sub.add_parser("filing"); f.add_argument("ticker"); f.add_argument("form")
    sub.add_parser("fundamentals").add_argument("ticker")
    ft = sub.add_parser("fulltext"); ft.add_argument("query"); ft.add_argument("--forms", nargs="*")
    ins = sub.add_parser("insider"); ins.add_argument("ticker"); ins.add_argument("-n", type=int, default=25)

    args = p.parse_args()
    if args.ua:
        os.environ["EDGAR_UA"] = args.ua

    if args.cmd == "cik":
        print(cik_for_ticker(args.ticker))
    elif args.cmd == "submissions":
        sub_data = submissions(args.ticker)
        # condense for readability
        recent = sub_data.get("filings", {}).get("recent", {})
        rows = []
        for i in range(min(50, len(recent.get("form", [])))):
            rows.append({
                "form": recent["form"][i],
                "filed": recent["filingDate"][i],
                "accession": recent["accessionNumber"][i],
            })
        print(json.dumps({"ticker": args.ticker.upper(), "filings": rows}, indent=2))
    elif args.cmd == "filing":
        print(json.dumps(latest_filing(args.ticker, args.form), indent=2))
    elif args.cmd == "fundamentals":
        print(json.dumps(fundamentals_summary(args.ticker), indent=2, default=str))
    elif args.cmd == "fulltext":
        print(json.dumps(fulltext_search(args.query, forms=args.forms), indent=2))
    elif args.cmd == "insider":
        print(json.dumps(insider_transactions(args.ticker, args.n), indent=2))


if __name__ == "__main__":
    main()
