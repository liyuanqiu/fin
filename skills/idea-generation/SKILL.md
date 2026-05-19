---
name: idea-generation
description: |
  Systematic stock screening and idea sourcing — value, growth, quality,
  event-driven, short. Combines quant screens with thematic overlays.
  Output: shortlist with one-line theses, chat-rendered.
triggers:
  - screen, idea generation, find ideas, pitch me
  - "what looks interesting"
  - "screen for <X>"
  - 想法, 找标的
---

# Idea Generation

Surface new long/short candidates via screens + thematic sweeps.

## Step 1 — Define the screen

Clarify with user (one focused question if missing):
- **Direction:** long / short / both
- **Cap:** large (>$10B) / mid ($2–10B) / small ($300M–$2B) / micro
- **Sector:** specific / cross-sector
- **Style:** value / growth / quality / event-driven / special situation
- **Theme:** any thematic overlay (AI, reshoring, energy transition,
  aging, etc.)
- **Universe size for shortlist:** typically 5–15 names

## Step 2 — Build the candidate universe

This harness has no paid screener. Workflow:

1. **Anchor on a known peer set** — if user gives a sector or
   competitor, expand from there. Use `competitive-analysis` skill
   output if available.
2. **Pull a broad ticker list** — for sector screens, use the relevant
   index components (e.g., S&P 500 sectors, Russell 2000 buckets).
   User must provide the source list or paste tickers; harness doesn't
   have a built-in screener.
3. **Pull fundamentals + multiples in batch**:
   ```bash
   for T in <TICKERS>; do
     python3 scripts/yfin.py multiples "$T"
     python3 scripts/yfin.py info "$T"
   done
   ```

## Step 3 — Apply the screen

Style templates:

### Value
- P/E below sector median (or below own 5y average)
- EV/EBITDA below historical average
- FCF yield ≥ 5%
- Net debt / EBITDA ≤ 2x
- Insider buying in last 90 days (`scripts/edgar.py insider`)
- Dividend yield above market

### Growth
- Revenue growth ≥ 15% YoY (TTM)
- Revenue growth **accelerating** (recent quarter > prior 4-Q avg)
- Gross margin stable or expanding
- ROIC > 15%
- Net retention > 110% (for SaaS, from earnings call)

### Quality
- 5+ years consistent revenue growth
- Stable or expanding margins
- ROE > 15% consistently
- Low debt (D/E < 0.5)
- High FCF conversion (FCF/NI > 80%)
- Insider ownership > 5%

### Short
- Revenue decelerating or declining
- Margin compression
- Rising receivables / inventory vs. sales (channel stuffing flag)
- Insider selling (concentrated, recent)
- Premium valuation vs. peers without growth to justify
- Accounting red flags: auditor change, restatement, unusual revenue
  recognition language in 10-K

### Event-driven / special situation
- Recent IPO with lockup expiring in 30–90 days
- Spin-offs in last 12 months
- Activist filing (13D)
- M&A target / deal break
- Management transitions at underperformers

## Step 4 — Rank and shortlist

For each survivor, compute a one-line view:
- Why it screens
- Key risk
- One-line thesis hook

Rank by: convergence across criteria (more hits = higher rank),
quality of business, asymmetry.

## Step 5 — Output

```markdown
## Screen: <description>
*Universe: <size> | Criteria: <summary> | Run: <DATE>*

| Rank | Ticker | Why it screens | Mkt cap | Multiple | One-line thesis hook |
|------|--------|---------------|---------|----------|---------------------|
| 1 | | | | | |
| 2 | | | | | |
...

## Top 3 — One paragraph each

### 1. <TICKER>
<short paragraph: business, why screening, key risk, what would
confirm / disconfirm thesis>

### 2. <TICKER>
...

## Next Steps
- Recommend full initiation (`initiating-coverage`) on: <picks>
- Add to watchlist (`data/watchlist.md`): <picks>
- Pass: <picks> with one-line reason
```

## Step 6 — Watchlist update

If user says "add to watchlist," append to `data/watchlist.md` (state
file — auto-write).

## Rubber-duck

Screen output usually doesn't need rubber-duck unless it's a long
shortlist with full paragraphs. Use judgment.

## Guardrails

- **Multiples are inputs, not theses.** "Cheap on P/E" alone isn't an
  idea; pair with a catalyst or quality angle.
- **Screen criteria must reconcile to source.** If you say "ROIC > 15%"
  show where that number comes from (yfin / fundamentals).
- **Avoid value traps:** stocks that are cheap because the business is
  broken. Filter out names with deteriorating fundamentals unless
  you're explicitly looking for shorts.
- **Don't fabricate the universe.** If user didn't give a list and you
  don't have a screener, ask for tickers or a sector benchmark to
  start from.

## Before sending

Run `python3 scripts/preflight.py checklist short "<user query>"` and address
its findings. This skill defaults to **short-form** output — surface uncited
claims as `[UNSOURCED]` rather than guessing. Upgrade to `long` (and run
`preflight review long` + rubber-duck) if the deliverable grows past ~800
words or includes a thesis / valuation / directional judgment.
