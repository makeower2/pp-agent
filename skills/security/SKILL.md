---
name: security
description: Security review: secrets (tree + git history), code vulnerabilities, dependencies, configs; severity-ranked report with fixes.
argument-hint: "[path, default '.']"
disable-model-invocation: true
---
# /pp-agent:security

Scope: $ARGUMENTS (default current project).

1. Run (read-only, offline): `CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}" python3 "${CLAUDE_PLUGIN_ROOT}/scripts/pp.py" full-security <path> --out security-report.md` — secrets in tree and recent git history (masked), .gitignore hygiene, code heuristics (SQLi, XSS, SSRF, CSRF, TLS, eval, path traversal, CORS, CI injection...), offline dependency hygiene. Exit-style counts are printed.
2. Delegate verification to `pp-agent:security`: each candidate must be confirmed by reading context; mark confirmed / likely / unverified-heuristic; drop false positives.
3. Severity order: Critical, High, Medium, Low, Informational. Each finding: description, location, evidence (masked), impact, fix, verification status.
4. Leaked secret → rotate/revoke first, then remove, then (optionally) rewrite history. Say clearly that a process that uses a key must be able to read it.
5. Fixes follow config `security.auto_fix` (default: propose, apply after yes), then re-run tests.
CVE lookup is NOT done offline: suggest `pip-audit`, `npm audit`, `osv-scanner` (they contact public advisory databases).
