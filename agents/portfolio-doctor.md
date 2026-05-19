---
name: portfolio-doctor
description: |
  Comprehensive portfolio review — import → per-position thesis check →
  drift analysis → TLH scan → consolidated recommendations. Use for
  scheduled (monthly / quarterly) reviews or when something material
  changes in the macro/portfolio.
chains:
  - fidelity-import
  - thesis-tracker (bulk)
  - portfolio-rebalance
  - tax-loss-harvesting
triggers:
  - portfolio health check
  - portfolio review
  - doctor visit
  - full portfolio
  - 组合体检
  - 组合复盘
  - 组合全面检查
---

# Agent: Portfolio Doctor

End-to-end portfolio health check.

## Inputs

- Current Fidelity CSV in `data/fidelity/` (user drops it before
  running)
- Existing thesis files in `data/theses/`
- Target allocation (from `data/ips.md` if exists, else ask)

## Workflow

1. **Import** (skill: `fidelity-import`)
   - Parse latest Positions CSV
   - Update `data/portfolio-state.json`
   - Pull live quotes for every holding
   - Produce holdings snapshot with live MV

2. **Per-position thesis check** (skill: `thesis-tracker`, bulk mode)
   - For each holding, locate `data/theses/<TICKER>.md`
   - If missing: flag — every position deserves a thesis
   - If stale (>1 quarter): flag for refresh
   - If a pillar is broken: flag as priority review

3. **Drift analysis** (skill: `portfolio-rebalance`)
   - Compare live allocation to targets
   - Flag classes outside the rebalancing band
   - Flag per-name concentration > cap

4. **TLH scan** (skill: `tax-loss-harvesting`)
   - Identify TLH candidates in taxable accounts
   - Quantify benefit; surface wash-sale flags

5. **Macro context** — quick sweep:
   ```bash
   python3 scripts/fred.py latest DGS10
   python3 scripts/fred.py latest DGS2
   python3 scripts/fred.py latest VIXCLS
   python3 scripts/fred.py latest CPILFESL
   python3 scripts/fred.py latest UNRATE
   ```
   One paragraph: rates, vol, inflation, labor — any regime change
   that affects the book.

6. **Consolidated review** — synthesize into a single report:

   ```markdown
   # Portfolio Doctor Visit — <date>

   ## TL;DR
   - 1–3 sentences: overall health, biggest concern, biggest opportunity

   ## Holdings Snapshot
   [from fidelity-import]

   ## Macro Backdrop
   [from FRED pulls]

   ## Position Review
   ### Positions in good standing
   - <T>: thesis intact, sized appropriately
   - ...
   ### Positions to watch
   - <T>: <pillar weakening, e.g., "GM compression continues">
   - ...
   ### Positions to review urgently
   - <T>: <stop trigger approached / broken pillar / thesis stale>
   - ...
   ### Positions without theses
   - <T>: gap

   ## Allocation Drift
   [from portfolio-rebalance]

   ## TLH Opportunities
   [from tax-loss-harvesting]

   ## Suggested Actions (Staged for Review)
   1. <Action> — rationale, expected impact
   2. ...

   ## Open Questions for User
   - <Question 1>
   - <Question 2>
   ```

7. **Rubber-duck review** the consolidated report — these are the
   highest-stakes outputs the harness produces.

## Stop points

- After import → user reviews holdings list before deep dive
- After per-position review → user picks what to act on
- Trade list (if any) staged for user's brokerage; never executed

## Output

Chat-rendered consolidated report. State updates (`portfolio-state.json`,
thesis updates, watchlist updates) automatic.

Optional: if user asks, save the full report to
`data/notes/portfolio-review_<YYYY-MM-DD>.md`.

## Guardrails

- **Live prices for everything** — the review is meaningless on stale
  CSV data.
- **Wash-sale rule across all accounts** — IRA, Roth, spouse.
- **No trade execution.** All recommendations staged.
- **Be willing to say "do nothing"** if the portfolio is healthy. Not
  every visit needs action.
- **Thesis gaps are the biggest finding.** Holdings without theses
  are the most likely place for stale conviction to hide.

## Rubber-duck

Mandatory. This is the longest, highest-stakes report. The reviewer
checks: thesis-status assignments reconcile to data, drift math is
correct, TLH wash-sale flags are exhaustive, and no trade
recommendation contradicts a position's thesis.
