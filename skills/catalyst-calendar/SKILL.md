---
name: catalyst-calendar
description: |
  Build a forward-looking calendar of catalysts across positions + watchlist
  — earnings dates, product launches, regulatory decisions, conferences,
  macro events. Chat output by default.
triggers:
  - catalyst, upcoming events, "what's coming up"
  - "earnings calendar"
  - 接下来, 日历
---

# Catalyst Calendar

Forward calendar of events that could move covered names.

## Step 1 — Define universe

Default: positions + watchlist. User may override with a specific
list.

```bash
python3 scripts/fidelity_parse.py positions      # for portfolio
view data/watchlist.md                            # for watchlist
```

## Step 2 — Pull events

For each ticker:

```bash
python3 scripts/yfin.py earnings_dates <T>           # next + past 2y dates
python3 scripts/edgar.py submissions <T>             # recent / pending filings
```

Plus `web_fetch` for:
- Upcoming investor days (IR pages)
- Industry conferences relevant to sector
- Regulatory dockets (FDA calendar for biotech, FCC for telco, etc.)

Macro:
- Fed FOMC dates (well-known, hardcode if needed)
- CPI / payrolls / GDP releases (FRED metadata has release schedule)

## Step 3 — Structure

```markdown
# Catalyst Calendar — <run date>
*Universe: <N> portfolio + <M> watchlist*

## Next 2 Weeks
| Date | Ticker | Event | Direction | Why it matters |
|---|---|---|---|---|
| YYYY-MM-DD | NVDA | Q3 FY25 earnings (AMC) | Bull/Bear/Both | "guide credibility on hyperscaler capex" |

## Next 1 Month
*Same format.*

## Next Quarter
*Brief — major events only.*

## Macro Calendar
| Date | Event | Implication for book |
|---|---|---|
| | FOMC decision | |
| | CPI release | |

## Hot Items (need pre-event work)
*Events in next 2 weeks where a preview note would be useful.*
- <TICKER> earnings <DATE> → trigger `earnings-preview`
- <TICKER> investor day <DATE> → set up note
```

## Guardrails

- **Earnings dates from yfinance can be stale or estimated.** When
  it's within 2 weeks, double-check via IR site or recent 8-K.
- **"Catalysts" must be real events with a date, not "watch the
  story develop."**
- **Macro dates** must come from primary source (BLS, Fed, BEA)
  cadence — not guessed.

## Before sending

Run `python3 scripts/preflight.py checklist short "<user query>"` and address
its findings. This skill defaults to **short-form** output — surface uncited
claims as `[UNSOURCED]` rather than guessing. Upgrade to `long` (and run
`preflight review long` + rubber-duck) if the deliverable grows past ~800
words or includes a thesis / valuation / directional judgment.
