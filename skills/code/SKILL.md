---
name: code
description: Code quality review of a path or the changed files: bugs, duplication, inefficiency, tech debt.
argument-hint: "[path or 'changed']"
disable-model-invocation: true
---
# /pp-agent:code

Scope: $ARGUMENTS (empty = changed files since last run).

1. Changed-only mode: `CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}" python3 "${CLAUDE_PLUGIN_ROOT}/scripts/pp.py" cache changed audit` lists files changed since the last committed run (first run = everything).
2. Delegate to `pp-agent:code-auditor` with that file list (or the given path). For fixes afterwards, hand findings to `pp-agent:developer` then `pp-agent:testing`.
3. Report top issues with file:line, ranked; do not edit unless the user asked to fix.
