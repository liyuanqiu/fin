---
name: initiating-coverage
description: |
  Full initiation report on a name not previously covered. Long-form
  (5,000–12,000 words equivalent) — company background, industry, financial
  model summary, valuation triangulation, thesis pillars, risks, target
  price range. Output: chat-rendered (or markdown file on explicit request).
triggers:
  - initiate, initiation, new coverage
  - "do a full write-up on <TICKER>"
  - "deep dive on <TICKER>"
  - 新覆盖
---

# Initiating Coverage

Full initiation report for a name new to your coverage. Long, structured,
and thoroughly cited.

## Step 1 — Scope and disposition

Confirm:
- Ticker
- Direction you're exploring (long thesis / short thesis / agnostic)
- Time horizon (12–24 months default)
- Position sizing context (% portfolio you'd consider — informs how
  much rigor)

## Step 2 — Data pulls (do these first, in parallel)

```bash
python3 scripts/edgar.py submissions <TICKER>           # filing history
python3 scripts/edgar.py filing <TICKER> 10-K           # most recent annual
python3 scripts/edgar.py filing <TICKER> DEF\ 14A       # proxy (mgmt, comp)
python3 scripts/edgar.py fundamentals <TICKER>          # XBRL summary
python3 scripts/yfin.py info <TICKER>                   # profile + key stats
python3 scripts/yfin.py multiples <TICKER>
python3 scripts/yfin.py history <TICKER> --period 10y
python3 scripts/yfin.py insider <TICKER>                # ownership
python3 scripts/edgar.py insider <TICKER> -n 50
python3 scripts/yfin.py earnings_dates <TICKER>
```

Then `view` / `web_fetch`:
- Latest 10-K (Business, Risk Factors, MD&A, Financials)
- Latest 10-Q (most recent quarter)
- Most recent 8-K of substance
- Latest proxy (DEF 14A): management bios, compensation,
  ownership
- Investor day deck if recent
- 2–3 most recent earnings call transcripts

## Step 3 — Structure

```markdown
# <Company> (<TICKER>) — Initiation
*Sector: <X> | Market cap: $<Y>B | Price: $<Z> [yfin quote, <TIME>]*

## 1. Investment View (1–2 paragraphs)
The thesis in plain language. Position (long / short / pass).
Conviction (high / medium / low). Time horizon.

## 2. Business Overview
- What they do (one paragraph for a smart non-expert)
- Revenue mix: by segment, geography, customer type
- Business model: how they make money (per-unit economics if relevant)
- Recent history: 5y revenue / margin trajectory

## 3. Industry & Competition
- TAM and growth (cite source; reject Wall Street's TAM if implausible)
- Market structure: oligopoly / fragmented
- 3–5 competitors with one-line positioning each
- Where the moat is (or isn't)
  - Use `competitive-analysis` skill output here

## 4. Management & Capital Allocation
- CEO/CFO background and tenure
- Insider ownership (heldPercentInsiders from yfin info)
- Recent Form 4 activity (last 12 months — net buy or sell?)
- M&A history (good, bad, transformative?)
- Buyback / dividend history
- Compensation structure (from proxy)

## 5. Financial Profile
- 5y income statement trajectory (revenue, GM, OM, NI, EPS)
- Balance sheet posture (net cash vs. net debt, leverage)
- Cash flow conversion (CFO/NI, FCF/NI)
- Working capital / capex intensity
- ROIC / ROE trend
- Pull all the above from `scripts/edgar.py fundamentals`

## 6. Thesis Pillars
3–5 pillars. Each one:
- Specific, **quantitative** claim
- Why you believe it (with citation)
- What would **disprove** it (falsifiability — required)
- Time horizon for resolution

## 7. Valuation
Triangulate across at least 2 methods:
- **Comps** (use `comps-analysis` skill; trailing + forward P/E,
  EV/EBITDA, EV/Sales vs. peer median)
- **DCF** (use `dcf-model` skill; show base/bull/bear cases)
- **Sum-of-parts** if segments are heterogeneous
- **History-relative** (current multiple vs. own 5y range)

Present a fair-value range, not a point estimate.

## 8. Risks
- 5–8 specific risks
- For each: probability (high/med/low), impact (high/med/low),
  mitigant

## 9. Catalysts
- Use `catalyst-calendar` skill output for upcoming events
- For each: bullish or bearish skew, what to watch

## 10. What Would Change My Mind
- Disconfirming evidence to watch for
- Specific KPIs that would break the thesis

## 11. Position Sizing & Risk Management
- Use `position-sizing` skill for a sizing recommendation
- Stop-loss / re-evaluate trigger
```

## Step 4 — Persist as thesis

After the initiation, if user is taking a position or watch-listing:
write `data/theses/<TICKER>.md` using the `thesis-tracker` schema.
This is a state file — automatic.

## Step 5 — Rubber-duck

Initiation reports MUST go through rubber-duck review before delivery.
Length and complexity make consistency errors likely.

## Guardrails

- **No buy/sell recommendation in the regulatory sense.** Investment
  view = "long thesis / short thesis / pass," not "buy" or "sell."
- **Every number cites a source.** Initiation reports are precisely
  where fabricated numbers do the most damage.
- **Falsifiability is required** for each pillar. If you can't write
  "this thesis is broken if X happens," the pillar is too vague.
- **Token discipline on filings.** Don't dump 200-page 10-K into
  context; pull MD&A, segment notes, risk factors via `view_range`.

## Before sending

Run `python3 scripts/preflight.py checklist long "<user query>"`. This skill
defaults to **long-form** output, so before sending you must also:

1. Pipe the draft to `python3 scripts/preflight.py review long` and address
   every finding (or document an intentional skip in the ledger).
2. Run the `rubber-duck` task agent over the draft; record the result in the
   ledger with evidence (`ok — no blocking findings` / `ok — applied: ...`).
3. Paste the harness ledger from `preflight checklist` verbatim at the end
   of the deliverable.
