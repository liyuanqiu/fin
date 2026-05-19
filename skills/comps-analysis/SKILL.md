---
name: comps-analysis
description: |
  Build a trading-comparables table for a target name vs. a peer set —
  trading multiples (P/E, EV/EBITDA, EV/Sales, P/B, P/S, FCF yield) with
  growth and margin context. Chat output by default.
triggers:
  - comps, peer comparison, trading multiples
  - "how does <TICKER> compare to peers"
  - "EV/EBITDA vs peers", "P/E vs peers"
---

# Comps Analysis

Spread valuation multiples across a peer set with consistent definitions.

## Step 1 — Define peer set

User may provide; otherwise propose based on:
- Same sector + similar size
- Same business model / customer base
- 4–10 names; one paragraph justifying the set

## Step 2 — Pull data

```bash
for T in TARGET PEER1 PEER2 ...; do
  python3 scripts/yfin.py info "$T"
  python3 scripts/yfin.py multiples "$T"
done
```

For deeper growth/margin context:
```bash
python3 scripts/edgar.py fundamentals <T>
```

## Step 3 — Spread the table

```markdown
# <Target> Comparables — <run date>

## Peer Set
*<Justification — same sector, size band, business model>*

## Operating Profile
| Ticker | Mkt Cap | Revenue (TTM) | Rev growth (YoY) | GM | OM | FCF Margin |
|---|---:|---:|---:|---:|---:|---:|
| <TARGET> | | | | | | |
| Peer 1 | | | | | | |
| ... | | | | | | |
| **Mean (peers)** | | | | | | |
| **Median (peers)** | | | | | | |

## Trading Multiples
| Ticker | EV/Sales | EV/EBITDA | Trailing P/E | Fwd P/E | P/B | FCF Yield |
|---|---:|---:|---:|---:|---:|---:|
| <TARGET> | | | | | | |
| Peer 1 | | | | | | |
| ... | | | | | | |
| **Mean (peers)** | | | | | | |
| **Median (peers)** | | | | | | |

## Target vs. Peers
| Multiple | Target | Peer Median | Premium/(Discount) |
|---|---:|---:|---:|
| EV/Sales | | | |
| EV/EBITDA | | | |
| Fwd P/E | | | |

## Read
- Where the target trades vs. peers, and why (growth premium? margin
  discount? quality? capital structure?)
- Which multiple is the **right** one for this business model
  (asset-heavy: P/B; growth: EV/Sales; mature cash-cow: P/E + FCF
  yield)
- Outliers flagged with explanation (e.g., negative EBITDA → N/M)
```

## Guardrails

- **Trailing vs. forward must be labeled.** Mixing them is the #1
  comp-table error.
- **Mark N/M (not meaningful) explicitly** when ratio is negative,
  near-zero denominator, or distorted by one-time items.
- **Sector matters.** EV/EBITDA isn't useful for banks; P/B isn't
  useful for software.
- **Date-stamp the price/multiple snapshot.** Multiples are live by
  definition.
- Cite the source for every cell (yfinance for trailing, yfinance
  info.forwardPE for forward).

## Rubber-duck

Yes — peer-median computations are routinely off when peers have N/M
entries that should be excluded vs. zeros that should not.

## Before sending

Run `python3 scripts/preflight.py checklist short "<user query>"` and address
its findings. This skill defaults to **short-form** output — surface uncited
claims as `[UNSOURCED]` rather than guessing. Upgrade to `long` (and run
`preflight review long` + rubber-duck) if the deliverable grows past ~800
words or includes a thesis / valuation / directional judgment.
