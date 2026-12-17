---
name: architect
description: Software architecture: design options, trade-offs, data model, API, tech choices.
argument-hint: "[system or feature]"
disable-model-invocation: true
---
# /pp-agent:architect

Task: $ARGUMENTS

Delegate to the `pp-agent:architect` subagent (Agent tool, `subagent_type: pp-agent:architect`) with a self-contained brief: the task above, relevant project context (only what is needed), required output size, and the helper prefix `CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}" python3 "${CLAUDE_PLUGIN_ROOT}/scripts/pp.py"` (as `$PP`). For a small task do it directly instead of spawning. 
Return the agent's conclusion first; keep FACT / ESTIMATE / HYPOTHESIS labels. If the request cannot be met exactly, read `${CLAUDE_PLUGIN_ROOT}/skills/pp-agent/modules/helpfulness.md` and do the nearest safe alternative.
