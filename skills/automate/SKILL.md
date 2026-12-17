---
name: automate
description: Create repeatable workflows and externally scheduled jobs (cron/systemd/GitHub Actions) with triggers, permissions and stop conditions.
argument-hint: "[what to automate and how often]"
disable-model-invocation: true
---
# /pp-agent:automate

Task: $ARGUMENTS

Claude Code does not run in the background. Recurring jobs need an external scheduler; this skill generates the definition, it never installs it.
1. Define: trigger, conditions, permissions (default scope read-only), stop condition, failure handling, cost per run.
2. Generate: `CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}" python3 "${CLAUDE_PLUGIN_ROOT}/scripts/pp.py" schedule --name <n> --prompt "<what claude -p should do>" --cron "0 8 * * 1" --project . --scope read-only` → cron line, systemd unit, GitHub Actions snippet, with an explicit `--allowedTools` allowlist and `--max-turns`.
3. For script work delegate to `pp-agent:automation`. Respect `limits.max_automated_jobs`.
4. Show the result; install only after the user says yes and does it (or approves the exact command). Unattended runs consume tokens/API budget - say so.
