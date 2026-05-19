---
name: earnings-preview
description: |
  Before-the-print earnings setup: what consensus expects, what's priced in,
  buy-side vs. sell-side bar, key questions management needs to answer,
  scenarios for stock reaction. Used in the 1–2 weeks before earnings.
triggers:
  - earnings preview, before the print, set up
  - "what's expected from <TICKER>"
  - "what to watch when <TICKER> reports"
---

# Earnings Preview

Setup note **before** a quarter is reported.

## Step 1 — Confirm reporting date

```bash
python3 scripts/yfin.py earnings_dates <TICKER>
```

State the upcoming date and whether pre-market, after-close, etc.

## Step 2 — Gather the bar

- Consensus revenue, EPS, segment metrics (`scripts/yfin.py info`,
  `recommendations`, and recent sell-side note web-fetches)
- Prior-quarter guide for this quarter (re-read the prior quarter's
  10-Q / call)
- Stock performance since last print (`scripts/yfin.py history`,
  period from the date of last earnings to today)
- Multiple compression / expansion vs. peers since then

## Step 3 — Identify the controversy

What is the **debate** going into the print? Examples:
- "Bulls expect <X>, bears say <Y> — Q3 numbers will settle which side
  is right because of <SPECIFIC LINE ITEM>"
- "Stock is up 25% since last print — bar is now whisper +X% revenue,
  not the published consensus"

## Step 4 — Structure the preview

```markdown
# <Company> (<TICKER>) — Q<#> FY<YY> Preview
*Reports: <DATE> <pre/post-mkt> | Stock since last print: <+/-X%> | Multiple: <X>x*

## Bar
- Published consensus: revenue $X (range $L–$H), EPS $Y
- Implied next-Q guide bar
- Buy-side whisper (if findable): "+X% on revenue beat or stock fades"

## What Matters This Print
1. [Specific KPI] — bulls need >X, bears expect <Y
2. [Margin item] — debate over <pricing / mix / opex>
3. [Guide] — full-year guide credibility

## Setup
- Sentiment / positioning: <short interest, fund flows if findable>
- Recent data points (channel checks, alt data substitutes)
- Peer prints in the same quarter (read-throughs)

## Scenarios
| Scenario | Trigger | Likely Stock Reaction | Why |
|---|---|---|---|
| Beat & raise | <X> | +5% to +10% | thesis confirmation |
| In-line | guide reiterated | flat to -3% | no new info, multiple holds |
| Miss / cut | <X> | -10% or worse | <pillar> breaks |

## Questions to Listen For on the Call
- 2–4 specific questions management must address (e.g., "any sign of
  enterprise demand stabilizing?")

## My Read Going In
- Where I sit vs. consensus on the thesis (if a thesis exists in
  `data/theses/<TICKER>.md`)
- What would change my mind
```

## Guardrails

- This is **setup**, not a recommendation. No "buy ahead of print."
- Be explicit about what's already priced in.
- If you can't source whisper numbers, say so — don't invent them.

## Rubber-duck

Run the draft through the `rubber-duck` agent before delivering.

## Before sending

Run `python3 scripts/preflight.py checklist short "<user query>"` and address
its findings. This skill defaults to **short-form** output — surface uncited
claims as `[UNSOURCED]` rather than guessing. Upgrade to `long` (and run
`preflight review long` + rubber-duck) if the deliverable grows past ~800
words or includes a thesis / valuation / directional judgment.
