# Security

## Guarantees (tested)
- No telemetry, no hidden network: only `scripts/web/snapshot.py` uses sockets, only when invoked (`tests/security`).
- Scanner/report output masks secrets (`abcd…[N chars]`); hook messages never echo the matched value.
- Hooks fail open, only *ask* for confirmation (risky shell: recursive delete of `/`/`~`, force push, `reset --hard`, curl|sh, destructive SQL, publish, infra apply, credential stores; writes containing recognisable credentials).
- Web snapshots: robots.txt, SSRF guard (private/loopback blocked unless `--allow-private`), redirects re-checked, 401/403/429/CAPTCHA → stop.
- Agents have explicit, least-privilege `tools`; analysis agents have no Edit/Write.
- Automation output uses `claude -p … --allowedTools <allowlist> --max-turns N`, default read-only; nothing is installed automatically.

## What it cannot do
Hooks are guard rails, not a sandbox (a determined command can evade regexes). Heuristics miss things and flag false positives. Entropy/regex secret detection is not exhaustive. Offline dependency checks ≠ CVE scanning. A process that needs a key can read it.

## If a secret leaks
1. Revoke/rotate at the provider. 2. Remove from code, use env/secret manager. 3. Only then consider rewriting history (does not undo exposure). 4. Review provider logs.

## Audit your install
Read `hooks/hooks.json` (4 hooks: SessionStart, UserPromptSubmit, PreToolUse, PostToolUse — all `python3 scripts/pp.py hook …`), `scripts/hooks_impl.py`, and run `python3 -m unittest tests.security.test_security`.

## Reporting vulnerabilities
See [SECURITY.md](../SECURITY.md).

## Repo hygiene (CI)
Tests, secret scan of the repo itself, CodeQL (Python), Dependabot for Actions, plugin validation, SBOM (no runtime dependencies → minimal SBOM from the workflow), release checksums.
