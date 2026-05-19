---
name: fidelity-import
description: |
  Parse the user's Fidelity Positions / Activity CSV export into a clean
  holdings + transactions structure. Auto-persists data/portfolio-state.json
  as a state file. ⚠ CSV prices are stale — fetch live for any current-$
  computation.
triggers:
  - "import my Fidelity", "my positions", "my holdings"
  - "what do I own"
  - 我的持仓, 我的组合
---

# Fidelity Import

Bring the user's brokerage data into the harness.

## Step 1 — Discover

```bash
python3 scripts/fidelity_parse.py list
```

If multiple Positions files exist, default to the most recent. State
the file you used.

## Step 2 — Parse

```bash
python3 scripts/fidelity_parse.py positions
```

This:
- Reads `data/fidelity/Positions_*.csv` (newest)
- Normalizes columns (account, ticker, qty, cost basis, etc.)
- Writes `data/portfolio-state.json` (state file — automatic)
- Prints JSON to stdout

If user wants transactions:
```bash
python3 scripts/fidelity_parse.py activity
```

## Step 3 — Re-price with live data

**Critical:** the CSV's `Current Value`, `Last Price`, and
`Total Gain/Loss` are stale. For any current-dollar view:

```bash
python3 scripts/yfin.py quote <TICKER1> <TICKER2> ...
```

Recompute:
- Live market value per holding (live price × qty from CSV)
- Live unrealized P&L (live MV − cost basis from CSV)
- Live allocation % (live MV / live portfolio NAV)

Always show the as-of timestamp.

## Step 4 — Output

```markdown
# Portfolio Snapshot — <run date>
*Source: <data/fidelity/Positions_...csv> (downloaded <date>)*
*Live prices as of: <timestamp> [scripts/yfin.py quote]*

## Accounts
| Account | Type | Holdings | Cash | Live NAV |
|---|---|---|---|---|
| | taxable / IRA / Roth | <N> | $<X> | $<Y> |

## Holdings (by live NAV)
| Ticker | Account | Qty | Cost Basis | Live Price | Live MV | Unreal P&L | % Portfolio |
|---|---|---:|---:|---:|---:|---:|---:|
| | | | | | | | |

## Sector Allocation (live)
| Sector | $ MV | % |
|---|---:|---:|

## Flags
- Positions with cost basis missing or zero (CSV gap)
- Holdings > 10% of portfolio (concentration)
- Holdings with no thesis in `data/theses/` (gap to fill)
- Stale theses (last update > 1 quarter)
```

## Step 5 — Follow-ups (suggest, don't auto-trigger)

Based on what you see:
- "Want me to check thesis status across positions? (`thesis-tracker`)"
- "Want a drift / rebalance check? (`portfolio-rebalance`)"
- "Want a TLH scan on the loss positions? (`tax-loss-harvesting`)"

## Guardrails

- **NEVER use `Current Value` from CSV for any live calculation.**
  Always fetch quotes.
- **Treat the CSV as read-only.** Don't modify the file.
- **Pending Activity rows** in Fidelity CSVs aren't holdings — skip
  them.
- **Cash positions (SPAXX, FDRXX, etc.)** matter for NAV but aren't
  equity holdings — show them separately or in a "cash" row.
- **Cross-account aggregation:** if the user has a position in the
  same ticker across multiple accounts (taxable + IRA), show both
  rows and an aggregate.

## State file behavior

`data/portfolio-state.json` is **always overwritten** on import.
It's a snapshot of the last successful import, with the snapshot
warning baked in. Other skills (`portfolio-rebalance`, `tax-loss-
harvesting`, `thesis-tracker bulk review`) read this file rather
than re-parsing the CSV every time.

## Before sending

Run `python3 scripts/preflight.py checklist short "<user query>"` and address
its findings. This skill defaults to **short-form** output — surface uncited
claims as `[UNSOURCED]` rather than guessing. Upgrade to `long` (and run
`preflight review long` + rubber-duck) if the deliverable grows past ~800
words or includes a thesis / valuation / directional judgment.
