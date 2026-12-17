---
name: settings
description: Show or change PP-Agent settings: consumption mode, limits, modules, cache, security, automation scope.
argument-hint: "[show | mode X | set key value]"
disable-model-invocation: true
---
# /pp-agent:settings

Request: $ARGUMENTS

Commands (all validate against config/schema.json; secrets are refused):
- show: `CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}" python3 "${CLAUDE_PLUGIN_ROOT}/scripts/pp.py" config show` · one key: `CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}" python3 "${CLAUDE_PLUGIN_ROOT}/scripts/pp.py" config get limits`
- mode: `CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}" python3 "${CLAUDE_PLUGIN_ROOT}/scripts/pp.py" config mode MAXIMUM_ECONOMY|BALANCED|QUALITY|ADAPTIVE`
- set: `CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}" python3 "${CLAUDE_PLUGIN_ROOT}/scripts/pp.py" config set limits.daily_tokens 2000000` · modules: `CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}" python3 "${CLAUDE_PLUGIN_ROOT}/scripts/pp.py" config set modules.seo false` · per-project: add `--project` (writes `.pp-agent/config.json`, safe to commit - no secrets)
- check: `CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}" python3 "${CLAUDE_PLUGIN_ROOT}/scripts/pp.py" config check`
Layers: plugin defaults < user (`$CLAUDE_PLUGIN_DATA/config.json`) < project. Limits: 0 = unlimited; cost limits need `pricing_usd_per_mtok` filled with YOUR prices. Credentials for integrations belong in environment variables or Claude Code plugin userConfig, never here. Explain what the user's change does before applying; print the result.
