---
name: report
description: Render or summarise a report from findings (JSON) or from this session's work; also shows token usage report.
argument-hint: "[findings.json | usage | summary]"
disable-model-invocation: true
---
# /pp-agent:report

Request: $ARGUMENTS

- `usage` → `CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}" python3 "${CLAUDE_PLUGIN_ROOT}/scripts/pp.py" usage --days 30` (real numbers from Claude Code transcripts; costs only if the price table is filled; states what is unavailable).
- a `.json` findings file → `CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}" python3 "${CLAUDE_PLUGIN_ROOT}/scripts/pp.py" report <file> --title "..."`.
- otherwise write a concise Markdown report of the work in this session: what was done, files changed, tests really run + results, open problems, next steps. Use status words: DONE / LIMITED / PREPARED / NOT IMPLEMENTED / NEEDS EXTERNAL SERVICE / NEEDS USER APPROVAL. Never include secrets.
