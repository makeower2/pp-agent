# Agents
All agents live in `agents/`, preload `skills/protocol` (labelling, no fabrication, masked secrets, confirmation rules, always-find-a-path), declare explicit `tools`, and end with a concise result.
| Agent | Model | Tools (summary) | Role |
|---|---|---|---|
| research | sonnet | read, web, pp.py | sourced, dated findings; web snapshots |
| creative | sonnet | read, search | options → critique → pick |
| business | sonnet | read, web | unit economics, scenarios, risks |
| pricing | sonnet | read, web, pp.py | cost-plus, competitor prices, bundles |
| marketing | sonnet | read, web | copy, campaigns (drafts only) |
| voucher | sonnet | read, write, bash | real voucher files + registry |
| security | sonnet | read, bash | verify scanner findings, severity report |
| architect | sonnet | read, search | decision records |
| developer | sonnet | read, edit, write, bash | implement + run checks |
| code-auditor | sonnet | read, bash | quality review, changed-files first |
| testing | sonnet | read, edit, write, bash | write/run tests |
| ui-ux | sonnet | read, edit, write | UI & accessibility |
| data | sonnet | read, write, bash | analysis, never touches source data |
| documents | sonnet | read, write, bash | reports/docs/files |
| seo | sonnet | read, web, pp.py | SEO audit |
| database | sonnet | read, bash | schema/query/migration proposals; never production |
| performance | sonnet | read, bash | measure → fix → measure |
| integration | sonnet | read, web, edit, write, bash | integrations; secrets via env only |
| automation | sonnet | read, edit, write, bash | scripts + external schedules |
| project-manager | haiku | read, write | plans, decision log |
| learning | haiku | read, write | proposals for project notes only |
Add an agent: create `agents/<name>.md` (name = filename, description, tools), add a row in `skills/pp-agent/modules/routing.md`, optionally a skill; run `pp.py validate-plugin`.
