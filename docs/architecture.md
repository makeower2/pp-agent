# Architecture

```
user task ─► skills/pp-agent (orchestrator, ~30 lines)
               ├─ modules/routing|modes|safety|helpfulness   (read only when needed)
               ├─ Agent tool ─► agents/<name>.md             (isolated context, own tools, preloads skills/protocol)
               └─ Bash ─► scripts/pp.py <subcommand>         (deterministic work, no model tokens)
hooks/hooks.json ─► scripts/pp.py hook …   SessionStart (1 line) · UserPromptSubmit (budget) · PreToolUse (guard)
```

## Four engines → concrete parts
| Engine | Implemented by |
|---|---|
| Intelligence | `skills/pp-agent` + `modules/routing.md`, 21 agents, shared `skills/protocol` (FACT/ESTIMATE/HYPOTHESIS labelling) |
| Security | `scripts/security/{secretscan,codeaudit,deps}.py`, `hooks_impl.py`, `skills/security`, agent `security` |
| Automation | `scripts/automation/schedule.py`, `skills/automate`, agent `automation`; external schedulers only |
| Efficiency | `scripts/optimization/{usage,cache,footprint}.py`, modes, budget hook, `disable-model-invocation` on all specialist skills |

## Design decisions
- **Persistent context is tiny**: only the orchestrator skill and agent descriptions are listed (~850 tokens est., `pp.py footprint`). The 24 specialist skills are `disable-model-invocation: true` and cost nothing until invoked.
- **Script-first**: scanning, hashing, diffing, rendering run in Python, not in the model.
- **State outside the repo**: `${CLAUDE_PLUGIN_DATA}` (survives updates). Per-project state is keyed by project path; optional committed `.pp-agent/config.json` holds non-secret overrides.
- **Fail open hooks**: an internal hook error never blocks your session; hooks only `ask`, never silently deny.
- **No telemetry, no hidden network.** Only `scripts/web/snapshot.py` opens sockets, only when you invoke it; a test enforces this.
- Subagents cannot spawn subagents in Claude Code, so orchestration is done by the main thread via the skill.
