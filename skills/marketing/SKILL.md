---
name: marketing
description: Marketing strategy and ready-to-use copy: ads, social posts, newsletters, campaigns, slogans.
argument-hint: "[what to promote]"
disable-model-invocation: true
---
# /pp-agent:marketing

Task: $ARGUMENTS

Delegate to the `pp-agent:marketing` subagent (Agent tool, `subagent_type: pp-agent:marketing`) with a self-contained brief: the task above, relevant project context (only what is needed), required output size, and the helper prefix `CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}" python3 "${CLAUDE_PLUGIN_ROOT}/scripts/pp.py"` (as `$PP`). For a small task do it directly instead of spawning. 
Return the agent's conclusion first; keep FACT / ESTIMATE / HYPOTHESIS labels. If the request cannot be met exactly, read `${CLAUDE_PLUGIN_ROOT}/skills/pp-agent/modules/helpfulness.md` and do the nearest safe alternative.
