# Configuration

Layers (later wins): `config/default.json` → user `${CLAUDE_PLUGIN_DATA}/config.json` → project `.pp-agent/config.json` (safe to commit; **no secrets**). Validated against `config/schema.json`.

```bash
python3 scripts/pp.py config show | get limits | check
python3 scripts/pp.py config mode QUALITY
python3 scripts/pp.py config set limits.daily_tokens 2000000
python3 scripts/pp.py config set modules.seo false --project
```
| Key | Meaning |
|---|---|
| `mode` | `MAXIMUM_ECONOMY` · `BALANCED` (default) · `QUALITY` · `ADAPTIVE` |
| `modes.<M>` | max_agents, max_parallel, output style, verification depth |
| `modules.*` | enable/disable specialist areas (advisory for the orchestrator) |
| `limits.*` | `daily/monthly_tokens`, `daily/monthly_cost_usd` (need your prices), `api_calls_per_day`, `max_parallel_agents`, `max_automated_jobs`, `max_output_lines`; `0` = unlimited. Token/cost limits are enforced by a UserPromptSubmit hook that tells the model to pause non-urgent work; the others are instructions to the orchestrator. |
| `pricing_usd_per_mtok` | **Your** per-million-token prices (empty by default → cost "n/a"). |
| `cache` | enabled, TTL hours per kind (web/analysis/research), max entries |
| `logging` | level, file logging off by default, redaction on |
| `security` | `block_dangerous_commands`, `guard_secret_writes`, `scan_git_history`, `auto_fix` = `off`/`propose`/`safe-only`, `allowed_network_hosts` (reserved) |
| `automation` | default scope `read-only`, actions that always need confirmation |
| `autonomy` | `auto_route` (default true: the SessionStart hook tells Claude to use PP-Agent by itself, no slash commands needed), level / edit policy (guidance to the orchestrator; Claude Code permissions always apply) |
| `web` | robots respect, user-agent, timeout, size cap, per-host delay |
| `integrations` | non-secret settings only |

Secrets: environment variables or Claude Code `userConfig` with `sensitive: true`. The CLI refuses keys named like `*_key`, `*_secret`, `*_token`, `*_password`.
Limitation: `modules.*`, `autonomy.*`, `max_parallel_agents`, `max_output_lines` are policy hints read by the orchestrator, not hard enforcement.

`autonomy.initial_survey` (default true): the first reply in each new project starts with a "PP-Agent first look" (profile + findings + suggestions), even if you only say hello. `autonomy.auto_checks`: `session_start_scan`, `post_edit_scan` (both default true), `max_files` (20000; larger projects/home directory are skipped at session start).

`autopilot`: `enabled` (informational), `cron` (default `30 8 * * 1`, local time), `scope` (`safe-fix` default | `report-only`), `projects`, `offer_once` (default true; set false to never show the offer). State lives in `${CLAUDE_PLUGIN_DATA}/autopilot.json`. See [autopilot.md](autopilot.md).

`output`: `pdf_reports` (default true: substantial answers are also saved as PDF), `pdf_dir` (default empty = `<project>/pp-agent-reports/`). Tip: add `pp-agent-reports/` to `.gitignore` if you do not want the PDFs committed.
