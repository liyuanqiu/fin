---
name: position-sizing
description: |
  Recommend a position size for a new or existing name based on conviction,
  asymmetry (upside vs. downside), portfolio context, and risk. Output: a
  proposed range, not a single number.
triggers:
  - position sizing, "how much should I"
  - "Kelly", risk parity, "what size"
  - 仓位, 大小
---

# Position Sizing

Propose a size for a position. **Range, not point estimate.**

## Step 1 — Inputs

Required:
- Ticker
- Direction (long / short)
- Conviction: high / medium / low
- Thesis: pull from `data/theses/<TICKER>.md` if exists, else ask
- Asymmetry: estimated upside (% to target) and downside (% to
  stop-loss / re-evaluate trigger)
- Portfolio context: total NAV, current equity exposure, biggest
  single position

Pull NAV from `data/portfolio-state.json` (refresh if stale).

## Step 2 — Frameworks (use 2–3, triangulate)

### Conviction-based bands (default)
| Conviction | Range (% NAV) |
|---|---|
| High | 4–8% |
| Medium | 2–4% |
| Low / starter | 0.5–1.5% |

### Fractional Kelly (defensive variant)
Full Kelly is too aggressive for equities. Use ½ Kelly or ¼ Kelly:

```
f = p - q/b
where:
  p = probability of upside outcome
  q = 1 - p
  b = upside / downside ratio

Recommended size = ¼ × f × NAV  (cap at conviction band)
```

Be honest about how soft `p` is. If you can't argue p > 60% with
data, default to conviction bands instead.

### Risk-based (1% rule)
Size such that the loss to your stop-loss is ≤ 1% of portfolio:

```
Position size = (1% × NAV) / (entry price − stop price) × entry price
```

This naturally puts smaller positions on more volatile names.

## Step 3 — Constraints

Apply caps in order:
1. **Single-name cap** — typically ≤ 10% of NAV (lower for
   non-anchored convictions)
2. **Sector cap** — total exposure to one sector ≤ 25–30%
3. **Liquidity** — can you exit in 3 days without moving the
   stock? For small/micro-caps, daily volume × 0.1% × 3 days is
   a rough max.
4. **Correlation** — if you already own correlated names, treat
   the basket as one position for sizing

## Step 4 — Output

```markdown
# Sizing — <TICKER>
*NAV: $<X> | Current equity exposure: <Y%>*

## Inputs
- Direction: long / short
- Conviction: <level> — justification: <one line>
- Upside / Downside: +<X>% / -<Y>% (asymmetry: <ratio>:1)
- Thesis horizon: <months>

## Framework Outputs
| Framework | Suggested Size | Range ($) |
|---|---:|---:|
| Conviction band | <X%> | $<L> – $<H> |
| ½ Kelly | <X%> | $<X> |
| 1% risk | <X%> | $<X> |

## Constraints
- Single-name cap: <X%> → max $<Y>
- Sector exposure post-trade: <Z%>
- Liquidity: <ok / tight / problem — with detail>

## Recommendation
**Size range:** <X%> – <Y%> of NAV → $<low> – $<high>

**Start:** <starter or full> position
- Starter: <X%> now, add on confirmation
- Full: <Y%> at entry

**Stop / re-evaluate:** $<P> (current basis from thesis)

## What would change the sizing
- If conviction drops to <level>: cut to <X%>
- If portfolio sector exposure grows: tighten cap
```

## Guardrails

- **Don't conjure a precise p in Kelly.** If you have to make it up,
  use conviction bands instead.
- **Asymmetry depends on the thesis, not the chart.** Upside should
  be sourced from the DCF / fair-value range; downside from the stop
  trigger in the thesis.
- **Correlation matters.** Don't add a 6% position to the 5th name
  in the same theme without acknowledging the basket size.
- **Never recommend leverage or options-as-sizing** without explicit
  user request — and even then, surface risk asymmetry first.
- **"Full Kelly" is a math result, not a recommendation.** Don't
  surface it as a size.

## Before sending

Run `python3 scripts/preflight.py checklist short "<user query>"` and address
its findings. This skill defaults to **short-form** output — surface uncited
claims as `[UNSOURCED]` rather than guessing. Upgrade to `long` (and run
`preflight review long` + rubber-duck) if the deliverable grows past ~800
words or includes a thesis / valuation / directional judgment.
