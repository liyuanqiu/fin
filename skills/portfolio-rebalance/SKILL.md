---
name: portfolio-rebalance
description: |
  Drift analysis + tax-aware rebalance trade list. Compares live allocation
  to user-defined targets; suggests trades favoring tax-advantaged accounts
  first, respecting wash-sale rules. Chat output.
triggers:
  - rebalance, drift, allocation, "out of balance"
  - "is my portfolio balanced"
  - 再平衡, 调仓
---

# Portfolio Rebalance

Drift check + trade list to bring the portfolio back to target.

## Step 1 — Load state

```bash
python3 scripts/fidelity_parse.py positions     # refresh state
python3 scripts/yfin.py quote <every ticker>    # live prices
```

Read user's target allocation. If `data/ips.md` exists, use that. If
not, ask:
- "What's your target by asset class (US large/mid/small, intl
  developed, EM, IG bonds, HY, TIPS, alts, cash)?"
- "What's your rebalancing band (typically ±3 to ±5%)?"

For individual stocks within equity, ask if there are per-name caps
(e.g., "no position > 8% of portfolio").

## Step 2 — Drift

Compute live allocation:

```markdown
| Asset Class | Target % | Live % | Drift | $ Over/Under |
|---|---:|---:|---:|---:|
| US Large Cap | | | | |
| US Mid/Small | | | | |
| International Developed | | | | |
| Emerging Markets | | | | |
| Investment Grade Bonds | | | | |
| HY / Credit | | | | |
| TIPS | | | | |
| Alternatives | | | | |
| Cash | | | | |
```

Flag classes exceeding the band.

Also per-name concentration:
```markdown
| Ticker | Live % | Cap (if any) | Action |
|---|---:|---:|---|
```

## Step 3 — Tax-aware rebalance logic

Order trades to minimize tax drag:

1. **Direct new contributions / dividends** to underweight classes
   first (no trade, no tax).
2. **Rebalance inside tax-advantaged accounts** (IRA, Roth, 401(k))
   first — no tax consequences.
3. **In taxable accounts:**
   - Prefer selling positions with long-term gains over short-term
     (lower tax rate)
   - Avoid selling positions with **large short-term gains** (taxed
     at ordinary income)
   - **Harvest losses** (positions underwater) where they align with
     rebalance direction → see `tax-loss-harvesting`
   - Watch wash-sale window (30 days, across all accounts of same
     owner)

## Step 4 — Trade list

```markdown
## Suggested Trades
| Account | Action | Ticker | Qty / $ | Reason | Tax Impact |
|---|---|---|---|---|---|
| IRA | Sell | <T> | $<X> | overweight US large | none |
| Roth | Buy | <T> | $<X> | underweight intl dev | none |
| Taxable | Sell | <T> | <qty> | concentration > cap | ST gain $<X> — confirm? |

## Tax Impact Estimate
- Total ST gain realized: $<X>  → tax @ marginal: $<Y>
- Total LT gain realized: $<X>  → tax @ LTCG rate: $<Y>
- Losses harvested: $<X>  → offset against gains + up to $3k ordinary
- **Net estimated tax cost:** $<Z>

## Wash-Sale Notes
- Any TLH sells listed above need 30-day quarantine before
  re-purchasing **the same or substantially identical** security
  in ANY account (including IRA — IRS Rev. Rul. 2008-5).
- <list any flagged conflicts>
```

## Step 5 — Surface for review

Stage the trade list for user approval. Do not pretend you can
execute.

## Guardrails

- **Use LIVE prices.** Drift calculated on stale CSV values is wrong.
- **Wash-sale rule applies across ALL accounts of the same beneficial
  owner.** IRA repurchase invalidates a taxable-account TLH per Rev.
  Rul. 2008-5. Include spouse joint accounts if applicable.
- **Don't recommend selling a position purely for tax reasons** —
  must align with thesis or rebalance need.
- **Cash isn't "free" allocation.** Rebalance into existing
  underweights, but flag if user is reaching for yield with cash.
- **Account types matter.** IRA / Roth / 401(k) avoid current tax;
  taxable doesn't. Sometimes drift inside one bucket is fine if the
  blended cost of trading outweighs the drift cost.

## Rubber-duck

Yes — rebalance math + tax impact + wash-sale rule combine in ways
that are easy to get wrong. Reviewer should sanity-check trade
direction, tax estimates, and wash-sale flags.

## Before sending

Run `python3 scripts/preflight.py checklist short "<user query>"` and address
its findings. This skill defaults to **short-form** output — surface uncited
claims as `[UNSOURCED]` rather than guessing. Upgrade to `long` (and run
`preflight review long` + rubber-duck) if the deliverable grows past ~800
words or includes a thesis / valuation / directional judgment.
