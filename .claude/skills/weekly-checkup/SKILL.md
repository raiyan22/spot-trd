---
name: weekly-checkup
description: Read-only weekly health report for spot-trd - missed daily cards, skipped plans, failed cloud runs, and whether everything still passes. Use when the user asks for a weekly checkup, or from a scheduled task.
---

# Weekly checkup (read-only)

Change nothing: no journal entries, no `spot` commands, no commits, no rule or parameter ideas (v2 is frozen).
Read the current default branch, because the cloud card pushes there daily.

1. **Missed days:** list any date in the last 7 days with no row in `journal/decisions.csv` (`mode` says which journal is live).
2. **Decisions:** count the week's outcomes (waiting, buy plan, skipped) and which gate blocked entries.
3. **Trades:** from the live journal, list new plans, fills, skips and closed trades. Report realized P&L only, and never
   count a deposit as profit. Flag an open trade first, with its stop.
4. **Cloud jobs:** failed runs of `spot.yml` and `reply.yml` this week, with the reason
   (`gh api "repos/{owner}/{repo}/actions/runs?status=failure&per_page=20"`).
5. **Health:** run the `verify` skill.

Report in under 15 lines of plain language: anything that needs the user first, then the week's facts. Times in UTC+6.
If nothing happened, say so. Never promise profit or suggest forcing trades. Propose a fix for anything broken, but wait
for the user's approval.
