#!/usr/bin/env python3
"""yfinance client for `fin`.

Yahoo Finance is the workhorse for: realtime quotes, historical OHLC,
options chains, dividends, splits, recommendations, calendar (earnings
dates), info (basic fundamentals + market cap), and analyst estimates.

Subcommands (all output JSON unless noted):
    quote <TICKER...>              Realtime price(s). NEVER cached.
    history <TICKER> --period 1y   OHLC history. Cached to next trading day.
    info <TICKER>                  Profile + market cap + key stats. Cached 24h.
    options <TICKER> [EXPIRY]      Option chain. NEVER cached (or cache<=60s).
    dividends <TICKER>             Full dividend history. Cached 24h.
    earnings_dates <TICKER>        Upcoming + recent earnings dates. Cached 24h.
    recommendations <TICKER>       Analyst ratings history. Cached 24h.
    multiples <TICKER>             Trailing P/E, EV/EBITDA, P/S, etc. Cached 24h.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cache import cache_get, cache_put  # noqa: E402

try:
    import yfinance as yf
except ImportError:
    sys.exit("yfinance not installed. Run: pip install -r requirements.txt")


def _now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat()


def quote(tickers: list[str]) -> dict:
    """Realtime quote — NEVER cached."""
    out = {}
    data = yf.Tickers(" ".join(tickers))
    for t in tickers:
        tk = data.tickers[t.upper()]
        info = tk.fast_info
        out[t.upper()] = {
            "price": getattr(info, "last_price", None),
            "previous_close": getattr(info, "previous_close", None),
            "open": getattr(info, "open", None),
            "day_high": getattr(info, "day_high", None),
            "day_low": getattr(info, "day_low", None),
            "year_high": getattr(info, "year_high", None),
            "year_low": getattr(info, "year_low", None),
            "currency": getattr(info, "currency", None),
            "market_cap": getattr(info, "market_cap", None),
            "shares": getattr(info, "shares", None),
        }
    return {"as_of": _now_iso(), "quotes": out}


def history(ticker: str, period: str = "1y", interval: str = "1d") -> dict:
    """OHLC history. Cached until next UTC midnight (close-of-day data)."""
    key = f"history:{ticker}:{period}:{interval}"
    hit = cache_get("yfin", key, ttl_seconds=43200)  # 12h
    if hit is not None:
        return hit
    df = yf.Ticker(ticker).history(period=period, interval=interval, auto_adjust=False)
    out = {
        "ticker": ticker.upper(),
        "period": period,
        "interval": interval,
        "rows": [
            {"date": idx.isoformat(), **{c: float(row[c]) if row[c] is not None else None
                                          for c in df.columns}}
            for idx, row in df.iterrows()
        ],
    }
    cache_put("yfin", key, out)
    return out


def info(ticker: str) -> dict:
    """Company profile + key stats. Cached 24h."""
    key = f"info:{ticker.upper()}"
    hit = cache_get("yfin", key, ttl_seconds=86400)
    if hit is not None:
        return hit
    data = yf.Ticker(ticker).info
    # info can be huge; trim to commonly useful keys
    keep = [
        "symbol", "shortName", "longName", "sector", "industry", "country",
        "website", "longBusinessSummary",
        "marketCap", "enterpriseValue", "sharesOutstanding", "floatShares",
        "trailingPE", "forwardPE", "priceToBook", "priceToSalesTrailing12Months",
        "enterpriseToRevenue", "enterpriseToEbitda", "pegRatio",
        "trailingEps", "forwardEps", "dividendYield", "payoutRatio",
        "profitMargins", "grossMargins", "operatingMargins", "ebitdaMargins",
        "returnOnAssets", "returnOnEquity", "revenueGrowth", "earningsGrowth",
        "totalCash", "totalDebt", "debtToEquity", "currentRatio", "quickRatio",
        "freeCashflow", "operatingCashflow",
        "beta", "52WeekChange", "fiftyTwoWeekHigh", "fiftyTwoWeekLow",
        "shortRatio", "shortPercentOfFloat", "heldPercentInsiders", "heldPercentInstitutions",
        "currency", "exchange", "fullTimeEmployees",
    ]
    out = {k: data.get(k) for k in keep if data.get(k) is not None}
    cache_put("yfin", key, out)
    return out


def options(ticker: str, expiry: str | None = None) -> dict:
    """Options chain. NOT cached (volatile)."""
    tk = yf.Ticker(ticker)
    if expiry is None:
        return {"ticker": ticker.upper(), "expirations": list(tk.options)}
    chain = tk.option_chain(expiry)
    return {
        "ticker": ticker.upper(),
        "expiry": expiry,
        "as_of": _now_iso(),
        "calls": chain.calls.to_dict(orient="records"),
        "puts": chain.puts.to_dict(orient="records"),
    }


def dividends(ticker: str) -> dict:
    key = f"dividends:{ticker.upper()}"
    hit = cache_get("yfin", key, ttl_seconds=86400)
    if hit is not None:
        return hit
    df = yf.Ticker(ticker).dividends
    out = {"ticker": ticker.upper(), "dividends": [
        {"date": idx.isoformat(), "amount": float(v)} for idx, v in df.items()
    ]}
    cache_put("yfin", key, out)
    return out


def earnings_dates(ticker: str) -> dict:
    key = f"earnings_dates:{ticker.upper()}"
    hit = cache_get("yfin", key, ttl_seconds=86400)
    if hit is not None:
        return hit
    df = yf.Ticker(ticker).get_earnings_dates(limit=24)
    out = {"ticker": ticker.upper(), "rows": []}
    if df is not None:
        for idx, row in df.iterrows():
            out["rows"].append({
                "date": idx.isoformat() if hasattr(idx, "isoformat") else str(idx),
                **{c: (float(row[c]) if row[c] is not None and not _is_nan(row[c]) else None)
                   for c in df.columns},
            })
    cache_put("yfin", key, out)
    return out


def recommendations(ticker: str) -> dict:
    key = f"recs:{ticker.upper()}"
    hit = cache_get("yfin", key, ttl_seconds=86400)
    if hit is not None:
        return hit
    df = yf.Ticker(ticker).recommendations
    out: dict = {"ticker": ticker.upper(), "rows": []}
    if df is not None and len(df) > 0:
        for idx, row in df.iterrows():
            out["rows"].append({"period": str(idx),
                                **{c: (int(row[c]) if row[c] is not None and not _is_nan(row[c]) else None)
                                   for c in df.columns}})
    cache_put("yfin", key, out)
    return out


def multiples(ticker: str) -> dict:
    """Trailing / forward valuation multiples — extracted from info()."""
    i = info(ticker)
    return {
        "ticker": ticker.upper(),
        "trailing_pe": i.get("trailingPE"),
        "forward_pe": i.get("forwardPE"),
        "ev_revenue": i.get("enterpriseToRevenue"),
        "ev_ebitda": i.get("enterpriseToEbitda"),
        "p_b": i.get("priceToBook"),
        "p_s": i.get("priceToSalesTrailing12Months"),
        "peg": i.get("pegRatio"),
        "market_cap": i.get("marketCap"),
        "ev": i.get("enterpriseValue"),
    }


def _is_nan(x):
    try:
        return x != x
    except Exception:
        return False


def main():
    p = argparse.ArgumentParser(description="yfinance client")
    sub = p.add_subparsers(dest="cmd", required=True)

    q = sub.add_parser("quote"); q.add_argument("tickers", nargs="+")
    h = sub.add_parser("history"); h.add_argument("ticker"); h.add_argument("--period", default="1y"); h.add_argument("--interval", default="1d")
    sub.add_parser("info").add_argument("ticker")
    o = sub.add_parser("options"); o.add_argument("ticker"); o.add_argument("expiry", nargs="?")
    sub.add_parser("dividends").add_argument("ticker")
    sub.add_parser("earnings_dates").add_argument("ticker")
    sub.add_parser("recommendations").add_argument("ticker")
    sub.add_parser("multiples").add_argument("ticker")

    args = p.parse_args()
    out = {}
    if args.cmd == "quote":
        out = quote(args.tickers)
    elif args.cmd == "history":
        out = history(args.ticker, args.period, args.interval)
    elif args.cmd == "info":
        out = info(args.ticker)
    elif args.cmd == "options":
        out = options(args.ticker, args.expiry)
    elif args.cmd == "dividends":
        out = dividends(args.ticker)
    elif args.cmd == "earnings_dates":
        out = earnings_dates(args.ticker)
    elif args.cmd == "recommendations":
        out = recommendations(args.ticker)
    elif args.cmd == "multiples":
        out = multiples(args.ticker)
    print(json.dumps(out, indent=2, default=str))


if __name__ == "__main__":
    main()
