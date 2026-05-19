---
name: sector-overview
description: |
  Sector or thematic primer — market size, structure, value chain, drivers,
  key players, why-now narrative. Output: chat-rendered note suitable for
  framing a sector view.
triggers:
  - sector, industry, theme, primer
  - "tell me about <SECTOR>"
  - 行业, 板块
---

# Sector Overview

Frame a sector or theme for investment thinking.

## Step 1 — Scope

- Sector or theme (e.g., "data center power" vs. "utilities")
- Angle (defensive play, growth play, cyclical setup, structural change)
- Universe boundary: 8–15 names that define the space

## Step 2 — Pull the players

Identify 8–15 names. For each:
```bash
python3 scripts/yfin.py info <T>
python3 scripts/yfin.py multiples <T>
```

## Step 3 — Structure

```markdown
# Sector: <Name>
*Angle: <one line> | Run: <DATE> | Universe: <N> names*

## TAM & Growth
- Current market size (cite source — IDC, Gartner, company filings,
  primary research). Reject implausible TAMs.
- Growth rate (consensus + your view)
- What drives growth (volume, price, mix, new use cases)

## Structure
- Concentrated / fragmented (top-5 share)
- Vertical integration vs. specialization
- Distribution model (direct / channel / hyperscaler)

## Value Chain
*Where the economics sit — who captures the rent.*
- Upstream → ... → Downstream
- Margin profile at each layer

## Key Drivers (next 12–24 months)
1. <Driver> — magnitude, evidence
2. ...

## Why Now
*The narrative that makes this sector interesting RIGHT NOW vs. 2 years ago.*
- Cyclical setup
- Secular catalyst
- Capital flow
- Regulatory change

## Players
| Ticker | Mkt cap | Positioning | Multiple | Key edge / vulnerability |
|--------|---------|-------------|----------|-------------------------|
| | | | | |

## Multiples Snapshot (peer comps)
*Use `comps-analysis` skill for the full spread.*

| Ticker | EV/Sales | EV/EBITDA | Fwd P/E | FCF Yield |
|---|---:|---:|---:|---:|
| | | | | |
| **Median** | | | | |

## Ideas Shortlist
*3–5 names that best express the angle.*

### <TICKER>
- One-line hook
- Key risk
- Next milestone

## Open Questions
- What we don't know yet
```

## Step 4 — Hand off

- For ideas worth full diligence: trigger `initiating-coverage`
- For ongoing tracking: add to `data/watchlist.md`

## Guardrails

- **TAM skepticism.** Sell-side and company-provided TAMs are routinely
  inflated. Either reconcile to bottom-up math or mark with a caveat.
- **Don't conflate the sector with one stock.** Even bullish sector,
  some names are mispriced.
- **Cite sources for every macro / market claim.** No "industry growing
  rapidly" without a number.

## Rubber-duck

Yes — sector primers tend to repeat numbers in multiple places (TAM in
intro, in players table, in multiples). Reconcile via rubber-duck.

## Before sending

Run `python3 scripts/preflight.py checklist long "<user query>"`. This skill
defaults to **long-form** output, so before sending you must also:

1. Pipe the draft to `python3 scripts/preflight.py review long` and address
   every finding (or document an intentional skip in the ledger).
2. Run the `rubber-duck` task agent over the draft; record the result in the
   ledger with evidence (`ok — no blocking findings` / `ok — applied: ...`).
3. Paste the harness ledger from `preflight checklist` verbatim at the end
   of the deliverable.
