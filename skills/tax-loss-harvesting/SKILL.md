---
name: tax-loss-harvesting
description: |
  Scan taxable holdings for TLH opportunities — identify losses, suggest
  non-substantially-identical replacements, track wash-sale exposure across
  all accounts. US tax-code-aware.
triggers:
  - tax-loss harvesting, TLH, "harvest losses"
  - "wash sale", "tax losses"
  - 税损, 税务亏损
---

# Tax-Loss Harvesting

Identify and stage TLH trades while respecting wash-sale rules.

## Step 1 — Load and identify

```bash
python3 scripts/fidelity_parse.py positions       # state file refresh
python3 scripts/yfin.py quote <every ticker>      # live prices
```

In **taxable accounts only**, find positions where live MV < cost
basis.

```markdown
## TLH Candidates (Taxable Accounts)
| Ticker | Acct | Lot Date | Qty | Cost Basis | Live Price | Live MV | Unreal Loss | ST/LT | % Loss |
|---|---|---|---:|---:|---:|---:|---:|---|---:|
```

Sort by largest absolute loss. Prioritize:
1. **Short-term losses first** — they offset short-term gains taxed at
   ordinary income (higher value).
2. **Largest % loss next** — less likely to recover in the next 30 days
   (lower opportunity cost).

## Step 2 — Gain/loss budget

```bash
python3 scripts/fidelity_parse.py activity        # YTD realized
```

```markdown
## YTD Tax Position
| Item | Amount |
|---|---:|
| ST realized gains YTD | |
| LT realized gains YTD | |
| Losses already realized YTD | |
| Carryforward losses (prior years) | |
| **Net position** | |

**Marginal tax assumptions** (confirm with user):
- Ordinary income rate: <X%>
- LTCG rate: <X%>
- State: <Y%>

**Target loss to harvest:** $<X>
- Enough to offset realized gains
- Plus up to $3,000 against ordinary income
- Excess carries forward
```

## Step 3 — Replacement candidates

For each harvest sell, propose a replacement that:
- Maintains the same broad exposure (sector / factor)
- Is **NOT** substantially identical (IRS standard, deliberately fuzzy)

Examples (not legal advice):
- VOO sold → SPLG (different fund family, different ETF) ✓
- VOO sold → IVV (different fund, same index) — gray area, many
  practitioners treat as substantially identical; safer to use a
  different index ETF
- AAPL sold → no obvious equity replacement (single stock); buy a
  sector ETF (XLK) for 30 days, then swap back if desired

```markdown
## Suggested Harvest + Replacement
| Sell Ticker | Sell Qty / $ | Replacement | Why not substantially identical |
|---|---|---|---|
| | | | |
```

## Step 4 — Wash-sale check

The 30-day window is **30 days BEFORE and AFTER** the sale, applied
to:
- The same account
- Any other account of the same beneficial owner (incl. spouse if
  joint filer)
- **IRA / Roth purchases also trigger** wash sale per Rev. Rul.
  2008-5 — and the loss is **permanently disallowed**, not deferred

For each candidate sell:

1. Check transactions in last 30 days (`scripts/fidelity_parse.py
   activity`) for same or substantially identical security in ANY
   account.
2. Check if any dividend reinvestment in the last 30 days would have
   bought the same security (Fidelity DRIP can trigger wash sales —
   common gotcha).
3. Plan: don't re-purchase same security in any account for 31 days
   after the sale (including IRA, Roth, spouse accounts).

```markdown
## Wash-Sale Flags
- <Ticker>: bought N shares 12 days ago in IRA — selling for loss in
  taxable would disallow loss permanently. **Skip this trade or move
  the IRA buy.**
- <Ticker>: DRIP active — turn off DRIP before harvesting.
```

## Step 5 — Output

```markdown
# TLH Plan — <run date>

## Summary
- Total losses available to harvest: $<X>
- Total losses recommended to harvest this run: $<Y>
- Estimated tax benefit (federal + state): $<Z>
- Trades: <N>

[harvest table]
[replacement table]
[wash-sale flag table]

## Plan
1. Sell <N> positions for $<X> total loss
2. Within same day (or next session), buy replacements: <list>
3. Set calendar reminder: <date+31> to re-evaluate switching back
4. Confirm DRIP off on harvested securities until <date+31>
5. No purchases of same/substantially identical in ANY account
   (incl. IRA / Roth / spouse) until <date+31>
```

## Guardrails

- **TLH is a tax optimization, not an investment thesis.** Don't
  harvest a position you'd want to keep just because it's at a loss
  unless the user has gains to offset.
- **The 30-day window cuts both ways.** Buying the security in the
  30 days BEFORE the sale also triggers wash sale.
- **IRA/Roth wash sale = permanent disallowance**, not just deferral.
  This is the most common expensive mistake.
- **Substantially identical** is judgment, not bright-line. When in
  doubt, choose a clearly different fund (different index, different
  manager).
- **Don't trade for de-minimis losses.** Transaction friction +
  bid/ask + slippage can wipe out small TLH benefits.

## Rubber-duck

Yes, every time. Wash-sale rule mistakes are expensive and
permanent.

## Before sending

Run `python3 scripts/preflight.py checklist short "<user query>"` and address
its findings. This skill defaults to **short-form** output — surface uncited
claims as `[UNSOURCED]` rather than guessing. Upgrade to `long` (and run
`preflight review long` + rubber-duck) if the deliverable grows past ~800
words or includes a thesis / valuation / directional judgment.
