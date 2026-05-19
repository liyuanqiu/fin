---
name: earnings-analysis
description: |
  Analyze a covered company's quarterly earnings — beat/miss vs. consensus,
  key driver decomposition, guidance changes, thesis impact, valuation
  update. Output is a chat-rendered post-earnings note (1,500–4,000 words).
triggers:
  - earnings, quarterly results, Q1/Q2/Q3/Q4 results
  - beat/miss, EPS beat, revenue beat
  - post-earnings, earnings update, 财报
  - "analyze <TICKER>'s latest quarter"
---

# Earnings Analysis

Draft a post-earnings update covering what changed, what beat/missed,
what management said, and what it means for the thesis.

## Step 1 — Identify the print

If user didn't specify quarter, assume the **most recent** reported
quarter. Confirm via:

```bash
python3 scripts/yfin.py earnings_dates <TICKER>
```

State explicitly which quarter you're covering: "Q3 FY2024 (calendar
Q3, fiscal Q4 — reported 2024-11-08)."

## Step 2 — Pull the data

Required inputs:

1. **Reported actuals** — from the 10-Q (or 8-K earnings release if
   10-Q hasn't filed yet):
   ```bash
   python3 scripts/edgar.py filing <TICKER> 10-Q
   python3 scripts/edgar.py filing <TICKER> 8-K     # for the earnings release
   ```
   Pull the filing URL and `view`/`web_fetch` the MD&A and segment
   data.
2. **Consensus pre-print** — analyst estimates for revenue, EPS,
   segment metrics. Use:
   ```bash
   python3 scripts/yfin.py info <TICKER>            # forwardEps, etc.
   python3 scripts/yfin.py recommendations <TICKER>
   ```
   For a more granular consensus pre-print, search recent news/
   transcripts; mark `[UNSOURCED]` if you can't find it.
3. **Earnings call transcript** — fetch from IR or Motley Fool via
   `web_fetch`. Working from press release alone is insufficient.
4. **Historical fundamentals** — for YoY/QoQ comparisons:
   ```bash
   python3 scripts/edgar.py fundamentals <TICKER>
   ```
5. **Live price + multiples** — for the valuation update:
   ```bash
   python3 scripts/yfin.py quote <TICKER>
   python3 scripts/yfin.py multiples <TICKER>
   ```

## Step 3 — Structure the note

```markdown
# <Company> (<TICKER>) — Q<#> FY<YY> Update
*Reported: <DATE> | Price: $<X> ([scripts/yfin.py quote, <TIMESTAMP>]) | Rating context: <covered/watchlist>*

## TL;DR
- One-sentence headline ("beat on revenue, miss on margins, lowered guide")
- One-sentence thesis impact

## Headline Numbers vs. Consensus

| Metric | Actual | Consensus | Variance | Prior-Year | YoY |
|---|---:|---:|---:|---:|---:|
| Revenue | | | | | |
| Gross margin | | | | | |
| Operating margin | | | | | |
| EPS (diluted) | | | | | |
| FCF | | | | | |

## What Drove the Quarter
- Segment-level decomposition (revenue by segment, growth, margin)
- Volume vs. price vs. mix
- One-time items called out separately

## Guidance
- New full-year / next-quarter guide vs. prior guide vs. street
- Implied 2H or out-quarter math

## Management Read
- Tone (defensive / confident / cautious)
- Specific quotes that matter, with attribution
- Questions management dodged (this is signal)

## Thesis Impact
- For each pillar in the thesis (from `data/theses/<TICKER>.md` if it
  exists): strengthen / neutral / weaken, with the specific data point
- Any new risk introduced

## Valuation Update
- Current multiple vs. peer median vs. own history
- What this print implies for fair value

## What I'd Watch Next Quarter
- 2–3 specific KPIs / catalysts
```

## Step 4 — Update the thesis state file (if one exists)

If `data/theses/<TICKER>.md` exists, append a dated update log entry
(see `thesis-tracker` SKILL.md for the schema). This is a state file
write — automatic, no need to ask.

## Step 5 — Rubber-duck review

Per the project rule, send the draft to the `rubber-duck` agent for
review before delivering. Apply findings, then present.

## Guardrails

- **Cite every number.** Variance %s must reconcile. If actuals are
  in $M and consensus in $B, normalize first.
- Use **live price** (`scripts/yfin.py quote`), not stale data, in the
  valuation section.
- Distinguish reported GAAP from company-adjusted (non-GAAP) figures;
  show both where the variance is material.
- **Don't recommend a trade.** State the case for/against at current
  levels. The user decides.

## Anti-patterns

- Working from the press release alone (always read the transcript)
- Quoting management spin without challenging it ("strong execution")
- Treating "beat consensus" as automatically bullish (could be
  whisper number, low bar, etc.)
- Missing the guide-down hidden in the prepared remarks

## Before sending

Run `python3 scripts/preflight.py checklist long "<user query>"`. This skill
defaults to **long-form** output, so before sending you must also:

1. Pipe the draft to `python3 scripts/preflight.py review long` and address
   every finding (or document an intentional skip in the ledger).
2. Run the `rubber-duck` task agent over the draft; record the result in the
   ledger with evidence (`ok — no blocking findings` / `ok — applied: ...`).
3. Paste the harness ledger from `preflight checklist` verbatim at the end
   of the deliverable.
