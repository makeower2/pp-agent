---
name: pricing
description: Pricing models: cost calculation, competitor prices, bundles, discounts, margins (estimates labelled).
argument-hint: "[product + costs]"
disable-model-invocation: true
---
# /pp-agent:pricing

Task: $ARGUMENTS

Delegate to `pp-agent:pricing`. Need: unit cost, target margin, currency, competitor URLs. Missing inputs: make labelled ESTIMATE assumptions and continue, listing what to confirm. Competitor prices come from `CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}" python3 "${CLAUDE_PLUGIN_ROOT}/scripts/pp.py" web <url>` (dated). Output: cost build-up, 2-3 price models with margin %, bundles/discounts, recommendation.
