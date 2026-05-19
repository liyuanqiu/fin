# Agent Index

End-to-end roles. Each agent chains multiple skills under a single
system prompt. Invoke via Copilot CLI when the user's request maps
cleanly to one of these.

| Agent | When to invoke | Chains |
|---|---|---|
| `earnings-reviewer` | A covered name reported | `earnings-analysis`, `thesis-tracker` |
| `market-researcher` | Sector / thematic primer | `sector-overview`, `competitive-analysis`, `comps-analysis`, `idea-generation` |
| `opportunity-scout` | Surface new ideas | `idea-generation`, `comps-analysis`, light `competitive-analysis` |
| `portfolio-doctor` | Portfolio review (monthly/quarterly) | `fidelity-import`, `thesis-tracker` (bulk), `portfolio-rebalance`, `tax-loss-harvesting` |

## Invocation patterns

For single-skill requests, just load the relevant `skills/<name>/SKILL.md`
— no agent needed.

For multi-skill / end-to-end work, load the agent prompt first; it
will orchestrate the skill calls and stop-points.

User triggers that map to agents:

- "Review my portfolio" / "portfolio health check" → `portfolio-doctor`
- "Analyze \<TICKER\>'s latest quarter" / "full earnings update" → `earnings-reviewer`
- "Primer on \<sector\>" / "deep dive on \<theme\>" → `market-researcher`
- "Find me some ideas in \<X\>" / "screen for \<X\>" → `opportunity-scout`
