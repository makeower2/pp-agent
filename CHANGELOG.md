# Changelog

## 0.1.6 — 2026-12-17
### Added
- **PDF output:** `pp.py pdf` converts Markdown to a real PDF (stdlib only; embedded TrueType, Czech diacritics, headings, lists, tables, code, page numbers). New `pdf` skill; the orchestrator and the session-start hook make Claude put every substantial answer (advice, findings, plans) into a PDF in `pp-agent-reports/` and summarise it in chat. Lines that look like secrets are removed before writing. Config: `output.pdf_reports`, `output.pdf_dir`.
- Without a system TrueType font the PDF falls back to built-in Helvetica (diacritics folded to ASCII). Files are ~1 MB because whole fonts are embedded (no subsetting yet).

## 0.1.5 — 2026-12-17
### Added
- **First look:** in the first session of every project the hook gives Claude a zero-token project profile (languages, stack, git state, missing hygiene) plus the first-run findings and tells it to open its first reply with a short survey and suggestions, no matter what the user types. Opt out: `autonomy.initial_survey=false`.
- Autopilot offers to run the first check immediately after being enabled.

## 0.1.4 — 2026-12-17
### Added
- New: **Autopilot** — one-time opt-in offer at first session; after "yes" the `autopilot` skill creates a weekly scheduled task (desktop-app scheduled task, or generated cron/systemd/CI definition) that checks changed files, verifies findings, runs project tests and reports suggestions; `safe-fix` or `report-only` scope, never commits/pushes. State/prompt builder in `scripts/automation/autopilot.py`; 8 new tests. Live behaviour of the scheduled run not yet observed.

## 0.1.3 — 2026-12-17
### Added
- New: `pp-agent-chat.zip` — a claude.ai/desktop-chat *skill* edition generated from the agents and scripts (`scripts/build_chat_skill.py`, docs in `docs/chat-skill.md`, attached to future releases). Tested in a clean sandbox; live chat behaviour not yet tested.

## 0.1.2 — 2026-12-17
### Changed
- Automatic session-start check now works on large existing projects: in git repos it uses `git ls-files` (honours `.gitignore`, so `node_modules`/build output no longer count toward the cap); default `max_files` raised to 20000; non-git projects over the cap are skipped quietly (tests added).

## 0.1.1 — 2026-12-17
### Fixed
- Code audit false positives: REST calls such as `api('DELETE', 'x/' + id` were reported as SQL injection, `RegExp.exec()` as `eval`, and `ECB` matched inside identifiers. On a real project high-severity noise dropped from 44 to 3 findings; real SQL concatenation/interpolation is still detected (new tests).
- Bash-tool runs now prefer the same plugin data folder as hooks (`pp-agent-pp-agent`) when `CLAUDE_PLUGIN_DATA` is unset.
### Changed
- Version bumped so `claude plugin update` picks up the fixes.

## 0.1.0 — 2026-12-17
Initial release: orchestrator skill + 24 specialist skills + internal protocol skill, 21 agents, security scanners (secrets in tree/history, code heuristics, offline dependency hygiene), usage dashboard + budget hook, automatic session-start and post-edit checks, result cache, voucher generator (PNG/JPG/PDF), web snapshots, schedule generator, config CLI, CI workflows, bilingual (CS/EN) docs. MIT licensed.
