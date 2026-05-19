---
name: competitive-analysis
description: |
  Map the competitive position of a company — Porter's Five Forces, moat
  sources, value chain position, share dynamics. Chat output.
triggers:
  - competitive position, moat, "five forces"
  - "what's the moat", "barrier to entry"
  - 护城河, 竞争格局
---

# Competitive Analysis

Map why a business does (or doesn't) earn above-market returns.

## Step 1 — Establish the business

```bash
python3 scripts/edgar.py filing <TICKER> 10-K
python3 scripts/yfin.py info <TICKER>
```

Read the 10-K **Business** section. Identify:
- What they actually sell
- To whom
- Revenue mix (segment, geo)
- Pricing model (subscription / transaction / one-time)

## Step 2 — Apply Five Forces

```markdown
## Porter's Five Forces — <TICKER>

### 1. Competitive Rivalry — <high/medium/low>
- Number of competitors, concentration (top-3 share)
- Differentiation across competitors
- Pricing behavior (rational? cyclical price wars?)

### 2. Supplier Power — <high/medium/low>
- Concentration of inputs (single source? commodity?)
- Switching cost on inputs
- Vertical integration

### 3. Buyer Power — <high/medium/low>
- Customer concentration (top-10 % revenue from 10-K)
- Switching cost for customers
- Information / price transparency

### 4. Threat of Substitutes — <high/medium/low>
- Adjacent products that solve the same job-to-be-done
- Price/performance trajectory of substitutes

### 5. Threat of New Entrants — <high/medium/low>
- Capital intensity
- Regulatory barriers
- Network effects / scale economies
- Brand / distribution moat
```

## Step 3 — Moat sources

Score each of these (Strong / Moderate / Weak / None):

| Moat Source | Score | Evidence |
|---|---|---|
| Network effects | | |
| Switching costs | | |
| Scale economies | | |
| Cost advantage (inputs / process) | | |
| Intangibles (brand, IP) | | |
| Regulatory / licensing | | |
| Distribution / lock-in | | |

## Step 4 — Test the moat

Hard test — back into the financials:
- ROIC > WACC for 5+ years? (compute roughly from XBRL)
- Margin stability through cycles?
- Pricing power: has the company raised prices without losing share?
- Reinvestment runway: is incremental ROIC still attractive?

## Step 5 — Value chain position

Quick map:
```
Suppliers → <Company> → Channel → End customer
```
For each link: who has the leverage? Where is the rent captured?

## Step 6 — Output

```markdown
# <TICKER> Competitive Position

## Five Forces summary
*One sentence each.*

## Moat sources
*Top 1–2 sources, with evidence.*

## Moat strength: <Wide / Narrow / None>
*Justification, with 2–3 specific data points.*

## Where the moat is vulnerable
- <Threat 1>
- <Threat 2>

## How this affects the thesis
- Pricing power
- Margin trajectory
- Multiple justification
```

## Guardrails

- **Moat must be evidenced.** "Strong brand" isn't a moat unless you
  can show pricing power, customer retention, or share defense.
- **High margins ≠ moat.** Could be cyclical / one-off.
- **Don't anchor on the company's self-description.** Their 10-K
  Business section will sell you the moat narrative. Stress test it.

## Rubber-duck

Optional — competitive analyses are usually qualitative enough that
factual errors are rare. Use judgment.

## Before sending

Run `python3 scripts/preflight.py checklist long "<user query>"`. This skill
defaults to **long-form** output, so before sending you must also:

1. Pipe the draft to `python3 scripts/preflight.py review long` and address
   every finding (or document an intentional skip in the ledger).
2. Run the `rubber-duck` task agent over the draft; record the result in the
   ledger with evidence (`ok — no blocking findings` / `ok — applied: ...`).
3. Paste the harness ledger from `preflight checklist` verbatim at the end
   of the deliverable.
