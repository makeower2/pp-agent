---
name: audit
description: Comprehensive project audit: security, code quality, tests, dependencies, performance, docs - one prioritised report.
argument-hint: "[path, default '.']"
disable-model-invocation: true
---
# /pp-agent:audit

Scope: $ARGUMENTS

1. Security part: run `/pp-agent:security` steps (`CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}" python3 "${CLAUDE_PLUGIN_ROOT}/scripts/pp.py" full-security`).
2. Parallel (max per mode) read-only agents: `pp-agent:code-auditor` (changed or all files), `pp-agent:testing` (run existing tests, report real result, coverage gaps), optionally `pp-agent:performance` / `pp-agent:architect` in QUALITY mode.
3. Merge into one report: Critical → Informational, each item with location, evidence, impact, fix, verification. Add "What was not checked".
4. Save with `CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}" python3 "${CLAUDE_PLUGIN_ROOT}/scripts/pp.py" report findings.json` if findings were structured, or as `audit-report.md`.
