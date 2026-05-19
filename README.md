# `fin` — Personal US Equity Research Harness

A Copilot CLI–based investment research harness for an individual US-equity
investor. Inspired by Anthropic's
[`financial-services`](https://github.com/anthropics/financial-services)
plugin set, adapted to Copilot CLI and free data sources only.

## What this is

- A `.github/copilot-instructions.md` that turns Copilot CLI into a senior
  equity-research associate
- A library of 15 **skills** (domain workflows) and 4 **agents**
  (end-to-end roles) under `skills/` and `agents/`
- A `scripts/` folder of crystallized data tools — SEC EDGAR, yfinance,
  FRED, Fidelity CSV parser, cache layer — with `scripts/TOOLS.md` as the
  tool registry
- `data/` for your inputs (Fidelity CSV exports) and durable state
  (theses, watchlist, portfolio snapshots)
- `.cache/` for external API responses (auto-managed)

No MCP. Direct API calls, crystallized into local scripts. See
[`.github/copilot-instructions.md`](.github/copilot-instructions.md) for
the full operating rules.

## Skills (15)

**Research & ideas**: `idea-generation`, `sector-overview`,
`initiating-coverage`, `morning-note`, `catalyst-calendar`

**Earnings**: `earnings-preview`, `earnings-analysis`

**Modeling**: `dcf-model`, `comps-analysis`, `competitive-analysis`

**Portfolio (Fidelity-specific)**: `fidelity-import`, `thesis-tracker`,
`portfolio-rebalance`, `tax-loss-harvesting`, `position-sizing`

## Agents (4)

- `earnings-reviewer` — full post-earnings workflow on one ticker
- `market-researcher` — sector / theme primer with peer comps
- `opportunity-scout` — screen → shortlist → quick-take theses
- `portfolio-doctor` — read Fidelity export → thesis check → rebalance
  ideas → TLH candidates → consolidated review

## Usage

Talk to it. The harness enforces its workflow via `scripts/preflight.py`
(see [`scripts/TOOLS.md`](scripts/TOOLS.md)) — the LLM is instructed to
call `preflight route` as the first action of every turn and
`preflight checklist` before sending any deliverable. Long-form
deliverables also get a mechanical `preflight review` pass plus a
rubber-duck critique, and end with a harness ledger.

```
"Analyze NVDA's latest quarter."
"Screen for quality compounders with insider buying."
"Import my Fidelity positions and tell me what's drifted."
"Build a DCF for GOOGL with conservative assumptions."
"Review my portfolio — full doctor visit."
"Update my thesis on COST with this data point: same-store sales +6.5% in Oct."
```

Output goes to chat by default. Persistent state (theses, watchlist,
cached data) is written automatically. Files for you to download (xlsx,
markdown reports) are only created when you ask.

## Setup

```bash
# Python environment
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# EDGAR requires a User-Agent contact email
cp .env.example .env
# edit .env: EDGAR_UA="Your Name your@email.com"
# FRED_API_KEY="..." (free key from https://fred.stlouisfed.org/docs/api/api_key.html)

# Drop your Fidelity Positions CSV here:
#   data/fidelity/Positions_YYYY-MM-DD.csv
# (fidelity.com → Accounts → Positions → Download)
```

Then open this repo in Copilot CLI and start asking.

## Data sources (free)

| Need | Source | Script |
|---|---|---|
| 10-K / 10-Q / 8-K / Form 4 / XBRL | SEC EDGAR | `scripts/edgar.py` |
| Quotes, OHLC, options, dividends | yfinance | `scripts/yfin.py` |
| Macro (rates, CPI, unemployment, M2) | FRED | `scripts/fred.py` |
| Earnings transcripts | IR pages / Motley Fool | `web_fetch` |
| Your positions & cost basis | Fidelity CSV | `scripts/fidelity_parse.py` |

See [`scripts/TOOLS.md`](scripts/TOOLS.md) for the canonical tool registry.

## Lineage

Skill structure (YAML frontmatter + body), the agent/skill split, the
"cite every number" guardrail, and several SKILL.md workflows are
borrowed from Anthropic's Apache 2.0-licensed
[`financial-services`](https://github.com/anthropics/financial-services)
repo. The institutional MCP connectors (FactSet, Bloomberg, CapIQ,
Daloopa, Morningstar, S&P) are replaced with free direct-API alternatives.
