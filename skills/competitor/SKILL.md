---
name: competitor
description: Competitor analysis with sourced, dated findings and price/change tracking of public pages.
argument-hint: "[competitor or market + URLs]"
disable-model-invocation: true
---
# /pp-agent:competitor

Task: $ARGUMENTS

1. Identify competitors (ask for URLs only if none can be found). Max 5 in BALANCED.
2. For each public page: `CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}" python3 "${CLAUDE_PLUGIN_ROOT}/scripts/pp.py" web <url>` — polite snapshot (robots.txt respected, no login/CAPTCHA bypass). `changed: true` shows a diff and `prices_before`; repeated runs build history.
3. Delegate synthesis to `pp-agent:research` (+ `pp-agent:pricing` if prices matter, `pp-agent:marketing` for marketing comparison).
4. Report per competitor: source URL, date checked, scope, limits (JS-rendered/blocked pages), FACT vs ESTIMATE. If a site refuses access, say so and use other public sources — never bypass.
Recurring monitoring needs an external scheduler: `/pp-agent:automate`.
