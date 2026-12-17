# Status (version 0.1.2, verified 2026-12-17)

**Verified here:** `python3 -m unittest discover -s tests -t .` → 63 tests OK (Python 3.14, Pillow 12); `claude plugin validate . --strict` (Claude Code 2.1.347) → *Validation passed*, all 3 hooks, 26 skill folders and 21 agents enumerated; only directory-listing warnings remain: icon only (license is MIT).
**Not verified:** a live session with real model runs (the build sandbox's `claude -p` was not logged in) — i.e. how well the orchestrator picks agents, and **no token/cost benchmark across modes has been measured**; no numbers are claimed. Windows; QR embedding (needs `segno`, not installed here; code path untested); GitHub Actions workflows (YAML parsed, never run).

| Status | Items |
|---|---|
| DONE | manifest + marketplace, orchestrator + 24 specialist skills + internal protocol skill, 21 agents, protocol skill, config + schema + CLI, hooks (session/budget/guard), secret scan (tree+history), code & dependency heuristics, reports, usage dashboard from transcripts, cache + changed-files, footprint estimate, voucher PNG/JPG/PDF + registry, web snapshots, schedule generator, tests, CI/CodeQL/Dependabot/release(draft)/SBOM, docs |
| LIMITED | security checks are heuristic; deps are offline-only; usage lacks per-module split; limits other than tokens/cost are policy hints; ADAPTIVE is orchestrator guidance, not code |
| PREPARED | integrations/MCP (generated per request), external scheduling (generated, not installed), voucher QR (optional dep) |
| NOT IMPLEMENTED | automatic model switching (not supported), background daemon (not possible), native QR encoder, CVE lookup |
| NEEDS EXTERNAL SERVICE | web pages (internet), CVE audits (advisory DBs), scheduled runs (cron/CI + API billing) |
| NEEDS USER APPROVAL | GitHub repo creation/push, first release, installing schedules |
