# Tool Registry — `scripts/`

This is the canonical index of crystallized data tools available to the
`fin` harness. Per the project's "API First, Crystallize into Local
Tools" rule, **whenever you add a new script, register it here.**

Each entry: name, purpose, invocation example, output description.

---

## `scripts/preflight.py` — harness routing + pre-send checklist

**Not a data tool. The harness control layer.** Required on every turn.

```bash
# First call of every turn:
python3 scripts/preflight.py route "<user query verbatim>"

# Before sending any deliverable:
python3 scripts/preflight.py checklist <short|long> "<user query>"

# Long-form deliverables only — mechanical draft inspection (stdin):
python3 scripts/preflight.py review long < draft.md

# Debug — dump all loaded skills/agents and their triggers:
python3 scripts/preflight.py list
```

**Output:** Human-readable text to stdout. `route` writes a run record
to `.cache/preflight/last_route.json` which `checklist` reads to verify
the route step. `review` exits non-zero when findings are present.

See `.github/copilot-instructions.md` (Preflight + Pre-send checks
sections) for the binding rules.

---

## `scripts/cache.py` — shared filesystem cache

Backing store for every API client. Don't call directly from analysis;
the data clients use it internally. CLI for maintenance only:

```bash
python3 scripts/cache.py stats          # summary by source
python3 scripts/cache.py clear          # nuke everything
python3 scripts/cache.py clear edgar    # nuke one source
```

---

## `scripts/edgar.py` — SEC EDGAR

Filings, XBRL fundamentals, full-text search, insider transactions.
Requires `EDGAR_UA` in `.env`. Free, no API key.

```bash
python3 scripts/edgar.py cik NVDA
python3 scripts/edgar.py submissions NVDA          # last 50 filings
python3 scripts/edgar.py filing NVDA 10-Q          # latest 10-Q + URL
python3 scripts/edgar.py filing NVDA 8-K
python3 scripts/edgar.py fundamentals NVDA         # XBRL: rev, NI, EPS, assets ...
python3 scripts/edgar.py insider NVDA -n 25        # last 25 Form 4s
python3 scripts/edgar.py fulltext "going concern" --forms 10-K 10-Q
```

**Output:** JSON to stdout. Filings cache forever (immutable);
submissions/fundamentals cache 24h; full-text 7d. Citations should point
at the EDGAR URL in the response, not the cache.

---

## `scripts/yfin.py` — yfinance

Quotes, OHLC, options, dividends, earnings dates, analyst ratings,
multiples. Requires `pip install yfinance`. Free, no API key.

```bash
python3 scripts/yfin.py quote NVDA AAPL MSFT       # realtime, NEVER cached
python3 scripts/yfin.py history NVDA --period 5y --interval 1d
python3 scripts/yfin.py info NVDA                  # profile + key stats
python3 scripts/yfin.py options NVDA               # list expirations
python3 scripts/yfin.py options NVDA 2025-01-17    # full chain
python3 scripts/yfin.py dividends NVDA
python3 scripts/yfin.py earnings_dates NVDA
python3 scripts/yfin.py recommendations NVDA
python3 scripts/yfin.py multiples NVDA             # trailing PE/PB/EV-EBITDA/...
```

**Output:** JSON to stdout. `quote` and `options` are not cached
(realtime). Everything else caches 12–24h.

**Quote citation format:**
```
$445.20 as of 2024-11-15T16:00-05:00 [scripts/yfin.py quote NVDA]
```

---

## `scripts/fred.py` — FRED macro

Treasury yields, CPI, unemployment, GDP, M2, FX, VIX, credit spreads.
Requires `FRED_API_KEY` in `.env` (free key).

```bash
python3 scripts/fred.py latest DGS10               # 10y yield latest obs
python3 scripts/fred.py series CPIAUCSL --start 2020-01-01
python3 scripts/fred.py info DGS10
python3 scripts/fred.py search "high yield spread"
```

**Curated series IDs:**

| ID | Meaning |
|---|---|
| `DGS10` / `DGS2` / `DGS30` | UST 10y / 2y / 30y constant maturity |
| `DFF` | Fed Funds rate |
| `T10Y2Y` | 10y–2y spread (recession indicator) |
| `CPIAUCSL` / `CPILFESL` | CPI / Core CPI (SA) |
| `UNRATE` | Unemployment rate |
| `PAYEMS` | Nonfarm payrolls |
| `GDPC1` | Real GDP |
| `M2SL` | M2 |
| `VIXCLS` | VIX close |
| `BAMLH0A0HYM2` | HY OAS |
| `DEXUSEU` / `DEXJPUS` | FX (USD/EUR, JPY/USD) |

Cache: 24h for observations, 7d for metadata/search.

---

## `scripts/fidelity_parse.py` — Fidelity CSV parser

Normalizes Fidelity exports. Reads from `data/fidelity/*.csv`. Persists
last-known holdings snapshot to `data/portfolio-state.json` as a state
file.

```bash
python3 scripts/fidelity_parse.py list             # what CSVs exist
python3 scripts/fidelity_parse.py positions        # parse latest Positions_*.csv
python3 scripts/fidelity_parse.py positions data/fidelity/Positions_2024-11-15.csv
python3 scripts/fidelity_parse.py activity         # parse latest Activity / History CSV
```

**Output:** JSON to stdout. The Positions parser also **writes**
`data/portfolio-state.json` (state file).

⚠️ **Reminder:** the CSV's `Current Value`, `Last Price`, and
`Total Gain/Loss` columns are SNAPSHOT-stale. Use them only for
cost basis and lot info; always re-fetch live prices via
`scripts/yfin.py quote` for current-value calculations.

---

## Adding a new tool

When you add a script to `scripts/`:

1. Implement direct API calls (no MCP)
2. Wire it into `scripts/cache.py` for cacheable endpoints
3. Provide a CLI with subcommands and `--help`
4. JSON to stdout
5. **Add an entry to this file** — name, purpose, invocation,
   output description, citation format
