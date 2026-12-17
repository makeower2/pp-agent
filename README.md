# PP-Agent

A modular multi-agent toolkit for [Claude Code](https://code.claude.com): one entry skill that understands a plain-language task, picks **only the specialist agents it needs**, checks their results and returns one answer — plus a security center, a token/cost optimizer and helpers for external automation.

> **Status: 0.1.0 (pre-release).** Manifest and structure validate with `claude plugin validate`; the helper scripts have automated tests (see [docs/status.md](docs/status.md)). Agent *behaviour* inside a live Claude Code session has not been benchmarked yet. Licensed under MIT (see [LICENSE](LICENSE); alternatives considered in [docs/license-options.md](docs/license-options.md)).

## What you get

| Area | What it really does |
|---|---|
| `/pp-agent:pp-agent <task>` | Classifies the task, chooses 0–N agents by the active mode, delegates, verifies, answers once. |
| 21 specialist agents | research, creative, business, pricing, marketing, voucher, security, architect, developer, code-auditor, testing, ui-ux, data, documents, seo, database, performance, integration, automation, project-manager, learning. Each has its own role, tools (least privilege) and limits. |
| 25 slash commands (central + 24 specialist) | `/pp-agent:research`, `competitor`, `business`, `pricing`, `marketing`, `voucher`, `creative`, `security`, `code`, `architect`, `developer`, `test`, `design`, `data`, `documents`, `seo`, `database`, `performance`, `integrate`, `automate`, `project`, `audit`, `report`, `settings`; plus an internal `protocol` skill preloaded by agents. |
| Security center | Secret scan (tree + git history, masked output), `.gitignore` check, static code heuristics (SQLi, XSS, SSRF, CSRF, TLS, eval, path traversal, CI injection…), offline dependency hygiene, severity-ranked reports. Hooks ask before risky shell commands and credential-looking writes. |
| Token & cost tools | Modes (`BALANCED` default), real usage dashboard from Claude Code transcripts, budget limits enforced via a hook, result cache, changed-files-only analysis, lazy-loaded modules. |
| Vouchers | Real PNG/JPG/PDF files (A4/A5/digital) with unique checksummed codes, validity/redemption registry, optional QR. |
| Web intelligence | Polite single-page snapshots with robots.txt, change/price diff and history. No logins, CAPTCHA or paywall bypass. |
| Automation | Generates cron / systemd / GitHub Actions definitions with an explicit tool allowlist. Never installs anything itself. |

## Install

Step-by-step guide in Czech and English: [docs/install.md](docs/install.md). Short version:

```bash
claude plugin marketplace add makeower2/pp-agent
claude plugin install pp-agent@pp-agent
```
Requires Python ≥ 3.10 (`python3` on PATH). Optional: `python3 -m pip install pillow segno` (vouchers, QR codes). Everything else is standard library. Update: `claude plugin marketplace update pp-agent && claude plugin update pp-agent@pp-agent`.

## Zero-typing mode (default)
After install nothing has to be typed or configured: 
- **First session in a project:** Claude opens with a "PP-Agent first look" — what the project is, top findings, 3–5 prioritised suggestions — even if your first message is just "hi". Nothing is typed or configured before that.
- **PDF reports:** advice, findings and plans are saved as a PDF (`pp-agent-reports/`) and summarised in chat; opt out with `output.pdf_reports=false`.
- **Session start:** a hook scans files changed since your last session (zero model tokens, secrets masked) and, if it finds high-severity candidates, Claude mentions them in its first reply.
- **After every file edit:** a hook scans the edited file and tells Claude to fix credentials/vulnerabilities right away.
- **Every request:** Claude routes non-trivial tasks through PP-Agent on its own.
- **Guard rails:** risky commands and credential-looking writes trigger a confirmation.
- **Autopilot (opt-in):** on your first session Claude asks once whether to check the project automatically every Monday 08:30 and send you suggestions; after a yes it sets up the scheduled task itself (see [docs/autopilot.md](docs/autopilot.md)).

Limit: Claude Code only works while a session is open — PP-Agent cannot run on its own while Claude is closed, and unattended runs need an external scheduler you set up once (`/pp-agent:automate` generates it; nothing is installed silently because it uses your tokens). Turn pieces off in `autonomy.auto_checks` / `autonomy.auto_route`.

## Quick start

Slash commands are optional. By default (`autonomy.auto_route: true`) a session hook tells Claude to route non-trivial requests through PP-Agent on its own — just describe what you want. Turn off with `/pp-agent:settings set autonomy.auto_route false`.

```text
/pp-agent:pp-agent analyse this project, find security problems and propose fixes
/pp-agent:security .
/pp-agent:settings mode QUALITY
/pp-agent:report usage
```

## Honest limits

- PP-Agent cannot switch your session model or run in the background. Mode switching changes agent count/depth/verification, not the model. Recurring jobs need an external scheduler (`/pp-agent:automate`).
- Security scans are heuristics: candidates need verification. Offline dependency checks do not look up CVEs (use `pip-audit`, `npm audit`, `osv-scanner`).
- A process that uses an API key must be able to read it; PP-Agent finds and helps rotate leaked keys but cannot protect a key from the process that needs it.
- Usage numbers come from Claude Code's own transcripts. Per-module/per-agent-type consumption and standalone API usage are not available; costs are estimates from a price table you fill in.
- Integrations (MCP, webhooks, external APIs) are prepared/generated per request and are only "working" once tested with your credentials.

**Normal chat (claude.ai / desktop app)?** The plugin works in Claude Code only; for chat there is a separate skill ZIP: [docs/chat-skill.md](docs/chat-skill.md).

**Start here:** [Installation guide · Návod k instalaci (CS/EN)](docs/install.md) · [What it can do · Co umí (CS/EN)](docs/capabilities.md)

Docs: [architecture](docs/architecture.md) · [installation](docs/installation.md) · [configuration](docs/configuration.md) · [security](docs/security.md) · [token optimization](docs/token-optimization.md) · [agents](docs/agents.md) · [roadmap](docs/roadmap.md) · [status](docs/status.md)
