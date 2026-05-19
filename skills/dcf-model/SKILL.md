---
name: dcf-model
description: |
  Build a DCF (discounted cash flow) valuation for a name. Default output
  is a chat-rendered summary (key inputs, projection table, fair value
  range, sensitivities). xlsx output ONLY on explicit user request.
triggers:
  - DCF, intrinsic value, discounted cash flow
  - "value <TICKER>", "fair value", "build a DCF for"
  - 估值, 现金流折现
---

# DCF Model

Construct a transparent DCF for a single name. **Personal-investor
version** — far leaner than the institutional banker version.

## Output mode

- **Default:** chat-rendered model — inputs table, 5–10y projection
  table, valuation summary, 2D sensitivity. Show every formula
  inline so the user can replicate.
- **On explicit request only** ("save as xlsx", "Excel DCF",
  "download the model"): build a real Excel file via openpyxl,
  save to `data/models/<TICKER>_DCF_<YYYY-MM-DD>.xlsx`, then call
  `python3 scripts/recalc.py` (if exists) or note the user should
  open + save in Excel to force recalc.

## Step 1 — Frame the model

State explicitly:
- Projection period: 5y / 10y (default 5y for mature companies, 10y
  for high-growth)
- Currency / units ($M default)
- Fiscal year convention (calendar / fiscal)
- Base year (most recent reported full year)

## Step 2 — Pull historicals

```bash
python3 scripts/edgar.py fundamentals <TICKER>
python3 scripts/yfin.py info <TICKER>              # for shares, beta
python3 scripts/yfin.py quote <TICKER>              # current price
python3 scripts/fred.py latest DGS10               # risk-free rate
```

Get last 5 years of: revenue, gross profit, operating income, D&A,
working capital, capex, taxes.

## Step 3 — Set assumptions

Present an assumptions table for user review **before** projecting:

```markdown
| Assumption | Value | Source / Rationale |
|---|---|---|
| Revenue growth Y1 | X% | Consensus, last quarter actual |
| Revenue growth Y2-Y5 | X% fade to Y% | Mean reversion + thesis |
| Operating margin (terminal) | X% | 5y avg / management target / peer median |
| Effective tax rate | X% | 5y avg / company guide |
| D&A % revenue | X% | 5y avg |
| Capex % revenue | X% | 5y avg / capex cycle |
| ΔNWC % Δrevenue | X% | 5y avg |
| Terminal growth (g) | X% | ≤ long-term GDP nominal (~2.5%) |
| Risk-free rate | X% | FRED DGS10 |
| Equity risk premium | 5–6% | Damodaran 2024 |
| Beta | X | yfinance info.beta |
| Cost of debt (after-tax) | X% | filings / interest expense / debt |
| D/E weights | X% / Y% | book or market values, specify which |
| WACC | X% | computed below |
```

**Stop here and confirm with user** before projecting. Especially
flag any assumption that materially diverges from history.

## Step 4 — Project

Build year-by-year:

```
Year                     Y0    Y1    Y2    Y3    Y4    Y5   Terminal
Revenue                  R0   R0*(1+g1)  ...
Operating Income (EBIT)        Rev*OM
Tax                            EBIT*t
NOPAT                          EBIT*(1-t)
+ D&A                          Rev*(DA%)
- Capex                        Rev*(Capex%)
- ΔNWC                         ΔRev*(NWC%)
= UFCF                         (line sum)

Discount factor                1/(1+WACC)^year
PV of UFCF                     UFCF * DF

Terminal Value (at end Y5)     UFCFn+1 / (WACC - g)
PV of TV                       TV / (1+WACC)^5
```

Show the numbers in a table. Every cell should derive from the
assumptions — no plug numbers.

## Step 5 — Valuation summary

```
Sum PV UFCF (Y1-Y5)             $X
+ PV Terminal Value             $X
= Enterprise Value              $X
- Net debt (Total debt - Cash)  $X
= Equity Value                  $X
÷ Shares outstanding             X
= Implied Fair Value / share    $X

Current price (live)            $X  [yfin quote, <timestamp>]
Implied upside / (downside)     +/-X%
```

## Step 6 — Sensitivities

2D table: WACC × Terminal growth → fair value per share. Show ±150
bps on each axis.

|             | g=1.5% | g=2.0% | g=2.5% | g=3.0% | g=3.5% |
|-------------|--------|--------|--------|--------|--------|
| WACC=7.5%   |        |        |        |        |        |
| WACC=8.5%   |        |        |        |        |        |
| WACC=9.5%   |        |        |        |        |        |
| WACC=10.5%  |        |        |        |        |        |
| WACC=11.5%  |        |        |        |        |        |

## Step 7 — Three cases

Re-run with user-confirmed Bear / Base / Bull assumptions (typically
varying revenue growth, terminal margin, and terminal g). Present
the three fair-value ranges.

## Step 8 — Surface

```markdown
**DCF for <TICKER> — <run date>**
*5-year projection, terminal value via Gordon growth.*

[Assumptions table]
[Projection table]
[Valuation summary]
[Sensitivity table]

**Fair value range (Bear / Base / Bull): $X / $Y / $Z**
**Current: $C → upside / (downside): -X% / +Y% / +Z%**

What drives the range:
- <key sensitivity 1>
- <key sensitivity 2>

What I'm least sure about:
- <assumption with biggest tail>
```

## Guardrails

- **Every projection is a formula, not a typed number.** Even in chat
  mode, show the formula and the inputs.
- **Terminal growth ≤ long-term nominal GDP.** Reject 4%+ terminal g
  unless the user explicitly overrides.
- **Stop and confirm assumptions before projecting.** Don't waste
  effort building a 5-year model with assumptions the user would
  reject.
- **Pull live price.** Current-price comparisons must use a live
  quote, not anything from a Fidelity CSV.

## xlsx mode (only on explicit request)

If user asks for an Excel file:
- Use openpyxl
- Every calc cell is a formula (`=D5*(1+E5)`) — never a Python-computed
  value written as a number
- Blue / black / green color coding (hardcoded input / formula /
  external link)
- Sections: Inputs, Assumptions, Projection, Valuation, Sensitivity
- Save to `data/models/<TICKER>_DCF_<YYYY-MM-DD>.xlsx`
- Note: openpyxl writes formulas but doesn't evaluate them. The
  user must open in Excel to see calculated values.

## Rubber-duck

DCFs benefit from rubber-duck (consistency between assumptions and
projection, WACC computation, terminal value math). Run before
surfacing.

## Before sending

Run `python3 scripts/preflight.py checklist long "<user query>"`. This skill
defaults to **long-form** output, so before sending you must also:

1. Pipe the draft to `python3 scripts/preflight.py review long` and address
   every finding (or document an intentional skip in the ledger).
2. Run the `rubber-duck` task agent over the draft; record the result in the
   ledger with evidence (`ok — no blocking findings` / `ok — applied: ...`).
3. Paste the harness ledger from `preflight checklist` verbatim at the end
   of the deliverable.
