---
name: design
description: UI/UX design and accessibility review, component and design-system proposals.
argument-hint: "[screen or flow]"
disable-model-invocation: true
---
# /pp-agent:design

Task: $ARGUMENTS

Delegate to the `pp-agent:ui-ux` subagent (Agent tool, `subagent_type: pp-agent:ui-ux`) with a self-contained brief: the task above, relevant project context (only what is needed), required output size, and the helper prefix `CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}" python3 "${CLAUDE_PLUGIN_ROOT}/scripts/pp.py"` (as `$PP`). For a small task do it directly instead of spawning. 
Return the agent's conclusion first; keep FACT / ESTIMATE / HYPOTHESIS labels. If the request cannot be met exactly, read `${CLAUDE_PLUGIN_ROOT}/skills/pp-agent/modules/helpfulness.md` and do the nearest safe alternative.
