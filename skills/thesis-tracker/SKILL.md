---
name: thesis-tracker
description: |
  Maintain falsifiable investment theses per position. Each thesis is a
  state file at data/theses/<TICKER>.md. Skill creates, updates, and
  reviews theses. Auto-persisted (state files exempt from "no files"
  rule).
triggers:
  - thesis, update thesis, "is my thesis intact"
  - "add data point to <TICKER>"
  - "review my positions"
  - 观点, 立论
---

# Thesis Tracker

A **falsifiable** thesis stored as `data/theses/<TICKER>.md`. State file
— write automatically on creation and on every update.

## Schema

```markdown
# <TICKER> — <Company>

**Position:** Long / Short / Watch
**Opened:** <YYYY-MM-DD>
**Conviction:** High / Medium / Low
**Time horizon:** <e.g., 18 months>
**Target price (range):** $<low>–$<high>
**Stop / re-evaluate trigger:** <e.g., "thesis fails if FCF margin <15% for 2 consecutive Qs">

## Thesis Statement
*One or two sentences. Must include a falsifiable mechanism.*

## Pillars

### Pillar 1: <Short name>
- **Claim:** <Quantitative, time-bounded statement>
- **Why I believe it:** <evidence with citation>
- **What disproves it:** <specific outcome that would invalidate>
- **Status:** On track / Watch / Broken
- **Updated:** <YYYY-MM-DD>

### Pillar 2: <Short name>
...

### Pillar 3: <Short name>
...

## Key Risks
1. **<Risk name>:** <description> — mitigant: <if any>
2. ...

## Catalysts (next 12 months)
| Date / Window | Event | Direction | Notes |
|---|---|---|---|
| | | | |

## Update Log
*Newest first. Every material data point goes here.*

### <YYYY-MM-DD> — <One-line headline>
- **Source:** <citation>
- **Pillar(s) affected:** <which>
- **Impact:** Strengthens / Weakens / Neutral on Pillar X
- **Action consideration:** None / Trim / Add / Exit
- **Updated conviction:** High / Medium / Low

### <YYYY-MM-DD> — ...

## Scorecard (current)
| Pillar | Original Expectation | Latest Data | Status | Trend |
|---|---|---|---|---|
| 1 | | | | |
| 2 | | | | |
| 3 | | | | |

## Open Questions
- Things I don't know yet but need to find out
```

## Step 1 — Determine action

User intent:
- **Create new thesis** → user is initiating coverage / opening position
- **Update with data point** → integrate new info into update log + adjust scorecard
- **Health check** → review without new data; assess whether thesis is still intact
- **Bulk review** → run health check across all `data/theses/*.md`

## Step 2 — Read or create

```bash
ls data/theses/
```

If file exists, `view` it. If not, gather context (run earlier
analyses, pull recent earnings, fundamentals).

## Step 3 — Apply the change

### For a new data point:

1. Add a dated entry to the **Update Log** at the top
2. Update the **Scorecard** row(s) affected
3. Re-assess each pillar's status (On track / Watch / Broken)
4. Re-assess **Conviction** — adjust if material
5. Re-assess **Stop trigger** — has it been hit?

### For a health check:

For each pillar:
- Find the most recent supporting / disconfirming data point
- Reassess status
- Note anything stale (>1 quarter without an update)

For the position overall:
- Is the conviction still warranted?
- Has the stop trigger been hit?
- Is the catalyst calendar still relevant?

## Step 4 — Persist

Write the updated markdown to `data/theses/<TICKER>.md`. **No need to
ask** — state files are auto-written per project rule.

## Step 5 — Surface

In chat: present the **changes you made** and the **current scorecard**.
Do not dump the whole file unless asked.

## Guardrails

- **Falsifiability is the point.** If a pillar can't be disproven by
  any conceivable outcome, it's not a pillar — push back.
- **Track disconfirming evidence as rigorously as confirming.** When a
  new data point weakens a pillar, write it down.
- **Don't silently change opinions.** Every update has a date, source,
  and explicit pillar impact.
- **Stop triggers are commitments.** If one fires, surface immediately.

## Output to chat (template after update)

```
Updated data/theses/<TICKER>.md.

Change: <one-line summary>
Pillar(s) affected: <which>, now <status>
Conviction: <prior> → <new>
Stop trigger status: <not hit / approaching / HIT>

Scorecard:
| Pillar | Status | Trend |
|---|---|---|
...
```

## Before sending

Run `python3 scripts/preflight.py checklist short "<user query>"` and address
its findings. This skill defaults to **short-form** output — surface uncited
claims as `[UNSOURCED]` rather than guessing. Upgrade to `long` (and run
`preflight review long` + rubber-duck) if the deliverable grows past ~800
words or includes a thesis / valuation / directional judgment.
