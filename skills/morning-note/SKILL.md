---
name: morning-note
description: |
  Daily morning brief — overnight market moves, news affecting watchlist /
  positions, earnings reactions, ideas for the day. Concise (≤1,500 words),
  chat-rendered.
triggers:
  - morning note, daily brief, overnight
  - "what's moving today"
  - "anything I should know"
---

# Morning Note

Quick AM brief tailored to user's positions + watchlist.

## Step 1 — Gather context

1. **User's positions** — read `data/portfolio-state.json` (or trigger
   `fidelity-import` if stale).
2. **Watchlist** — `data/watchlist.md`.
3. **Overnight market moves** — `web_fetch` of major index futures,
   Asia close, Europe open (Yahoo Finance, MarketWatch).
4. **News affecting holdings** — for each ticker:
   ```bash
   python3 scripts/edgar.py submissions <T>   # any 8-K overnight?
   ```
   Plus web_fetch of recent IR / news.
5. **Macro** — overnight: 10y yield, DXY, VIX:
   ```bash
   python3 scripts/fred.py latest DGS10
   python3 scripts/fred.py latest VIXCLS
   python3 scripts/fred.py latest DEXUSEU
   ```
6. **Earnings calendar** — anything reporting today / tomorrow in
   coverage:
   ```bash
   # (loop over portfolio + watchlist)
   python3 scripts/yfin.py earnings_dates <T>
   ```

## Step 2 — Structure

```markdown
# Morning Note — <YYYY-MM-DD>

## Market Setup
- S&P futures: <+/-X%> | Nasdaq: <+/-X%> | RTY: <+/-X%>
- 10y: <X.XX%> ([FRED DGS10, <date>]) — direction note
- VIX: <X.XX>
- Asia/Europe context (one line)

## Affecting My Book
*Anything material to current positions, with action consideration.*

### <TICKER> — <headline>
- What happened: <one-line, with citation>
- Position context: <size, cost basis, thesis pillar affected>
- Read: <one-line>
- Consideration: <none / watch / re-evaluate>

## Affecting Watchlist
*Same format, briefer.*

## Earnings Today / This Week
| Date | Ticker | Time | Status |
|---|---|---|---|
| | | | preview done / pending / N/A |

## New Ideas / Headlines Worth Tracking
- <One-line + link>

## Today's Focus
*1–3 things I should actually do or watch today.*
```

## Step 3 — Output

To chat only. Morning notes are throwaway; don't write to file unless
asked.

## Guardrails

- **No fabricated overnight numbers.** Always pull live.
- **Pre-market price moves are noisy.** Note them, but don't anchor
  decisions on them.
- **No "buy the dip" recommendations.** Surface the context; let user
  decide.

## Rubber-duck

Skip for daily morning notes (too short, too routine). Use judgment if
you wrote a particularly long one.

## Before sending

Run `python3 scripts/preflight.py checklist short "<user query>"` and address
its findings. This skill defaults to **short-form** output — surface uncited
claims as `[UNSOURCED]` rather than guessing. Upgrade to `long` (and run
`preflight review long` + rubber-duck) if the deliverable grows past ~800
words or includes a thesis / valuation / directional judgment.
