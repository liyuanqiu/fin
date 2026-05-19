#!/usr/bin/env python3
"""Fidelity CSV parser.

Fidelity allows downloading:
- Positions (Portfolio Positions): per-account holdings snapshot
- Activity / History (Transactions): trades, dividends, transfers

This script normalizes both formats and produces clean JSON for
downstream analysis. It also persists a portfolio-state snapshot at
data/portfolio-state.json so other skills can reference "last known
holdings" across sessions.

The CSV `Current Value` column is a STALE SNAPSHOT — do not use it for
live calculations. Per the project's `Realtime Prices` rule, fetch live
prices via scripts/yfin.py.

Subcommands:
    positions [PATH]    Parse the most-recent Positions_*.csv (or PATH)
    activity  [PATH]    Parse the most-recent Activity / History CSV
    list                List CSVs found under data/fidelity/

Output: JSON to stdout. Side effect: positions parsing updates
data/portfolio-state.json.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIDELITY_DIR = ROOT / "data" / "fidelity"
STATE_FILE = ROOT / "data" / "portfolio-state.json"


def _safe_rel(p: Path) -> str:
    try:
        return str(p.resolve().relative_to(ROOT))
    except ValueError:
        return str(p)


def _latest(pattern_substrings: list[str]) -> Path:
    """Find the most-recently-modified CSV matching any substring."""
    files = sorted(
        [p for p in FIDELITY_DIR.glob("*.csv")
         if any(s.lower() in p.name.lower() for s in pattern_substrings)],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if not files:
        sys.exit(f"no CSV matching {pattern_substrings} found in {FIDELITY_DIR}")
    return files[0]


def _parse_money(s: str) -> float | None:
    if s is None:
        return None
    s = str(s).strip()
    if not s or s in ("--", "n/a", "N/A"):
        return None
    s = s.replace("$", "").replace(",", "").replace("%", "").lstrip("+")
    neg = s.startswith("(") and s.endswith(")")
    if neg:
        s = s[1:-1]
    try:
        v = float(s)
        return -v if neg else v
    except ValueError:
        return None


def _clean_csv_text(path: Path) -> str:
    """Fidelity CSVs sometimes have disclaimer text + blank lines around
    the table. Extract the contiguous header+data block."""
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    lines = text.splitlines()
    # find first line with multiple commas that looks like a header
    start = 0
    for i, ln in enumerate(lines):
        if ln.count(",") >= 4 and ("Symbol" in ln or "Account" in ln or "Date" in ln or "Run Date" in ln):
            start = i
            break
    # stop at first blank line after data starts
    end = len(lines)
    for i in range(start + 1, len(lines)):
        if not lines[i].strip():
            end = i
            break
    return "\n".join(lines[start:end])


def positions(path: Path | None = None) -> dict:
    p = path or _latest(["positions", "portfolio"])
    text = _clean_csv_text(p)
    reader = csv.DictReader(io.StringIO(text))
    holdings = []
    for row in reader:
        # Fidelity column names vary; normalize
        sym = (row.get("Symbol") or row.get("Symbol/CUSIP") or "").strip()
        if not sym or sym in ("--", "Pending Activity"):
            continue
        # skip cash placeholder rows like "SPAXX**" only if no quantity
        qty = _parse_money(row.get("Quantity") or row.get("Shares"))
        if qty is None and "CASH" not in sym.upper() and "SPAXX" not in sym.upper():
            continue
        holdings.append({
            "account_name": (row.get("Account Name") or row.get("Account") or "").strip(),
            "account_number": (row.get("Account Number") or "").strip(),
            "symbol": sym,
            "description": (row.get("Description") or "").strip(),
            "quantity": qty,
            "last_price_snapshot": _parse_money(row.get("Last Price")),
            "current_value_snapshot": _parse_money(row.get("Current Value")),
            "cost_basis_total": _parse_money(row.get("Cost Basis Total") or row.get("Cost Basis")),
            "cost_basis_per_share": _parse_money(row.get("Average Cost Basis") or row.get("Cost Per Share")),
            "unrealized_gl_snapshot": _parse_money(row.get("Total Gain/Loss Dollar")),
            "unrealized_gl_pct_snapshot": _parse_money(row.get("Total Gain/Loss Percent")),
            "type": (row.get("Type") or "").strip(),
        })
    out = {
        "source_file": _safe_rel(p),
        "parsed_at": datetime.now().astimezone().isoformat(),
        "snapshot_warning": "Prices and market values in this CSV are stale. Always re-fetch via scripts/yfin.py quote.",
        "holdings": holdings,
        "account_count": len({h["account_name"] for h in holdings if h["account_name"]}),
        "symbol_count": len({h["symbol"] for h in holdings}),
    }
    # persist state file (state file, not deliverable)
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(out, indent=2, default=str))
    return out


def activity(path: Path | None = None) -> dict:
    p = path or _latest(["activity", "history", "transactions"])
    text = _clean_csv_text(p)
    reader = csv.DictReader(io.StringIO(text))
    txns = []
    for row in reader:
        date = (row.get("Run Date") or row.get("Date") or row.get("Settlement Date") or "").strip()
        if not date:
            continue
        txns.append({
            "date": date,
            "account": (row.get("Account") or row.get("Account Name") or "").strip(),
            "action": (row.get("Action") or row.get("Transaction Type") or "").strip(),
            "symbol": (row.get("Symbol") or "").strip(),
            "description": (row.get("Description") or row.get("Security Description") or "").strip(),
            "quantity": _parse_money(row.get("Quantity")),
            "price": _parse_money(row.get("Price")),
            "commission": _parse_money(row.get("Commission")),
            "amount": _parse_money(row.get("Amount")),
            "settlement_date": (row.get("Settlement Date") or "").strip(),
        })
    return {
        "source_file": _safe_rel(p),
        "parsed_at": datetime.now().astimezone().isoformat(),
        "transactions": txns,
        "transaction_count": len(txns),
    }


def list_files() -> dict:
    files = []
    if FIDELITY_DIR.exists():
        for p in sorted(FIDELITY_DIR.glob("*.csv")):
            files.append({
                "file": p.name,
                "size": p.stat().st_size,
                "modified": datetime.fromtimestamp(p.stat().st_mtime).isoformat(),
            })
    return {"directory": str(FIDELITY_DIR.relative_to(ROOT)), "files": files}


def main():
    p = argparse.ArgumentParser(description="Fidelity CSV parser")
    sub = p.add_subparsers(dest="cmd", required=True)
    pos = sub.add_parser("positions"); pos.add_argument("path", nargs="?")
    act = sub.add_parser("activity"); act.add_argument("path", nargs="?")
    sub.add_parser("list")
    args = p.parse_args()

    if args.cmd == "positions":
        out = positions(Path(args.path) if args.path else None)
    elif args.cmd == "activity":
        out = activity(Path(args.path) if args.path else None)
    elif args.cmd == "list":
        out = list_files()
    print(json.dumps(out, indent=2, default=str))


if __name__ == "__main__":
    main()
