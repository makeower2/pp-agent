# Routing table (load when classifying)

| Task signal | Agent (`pp-agent:<name>`) |
|---|---|
| facts, sources, comparison, competitor/web, prices online | research (pricing for price work) |
| ideas, naming, concepts, "what else could we do" | creative |
| business model, margin, ROI, scenarios | business |
| price setting, bundles, discounts | pricing |
| copy, campaigns, newsletters, social | marketing |
| vouchers / gift cards with files | voucher |
| secrets, vulnerabilities, dependencies, leaks | security |
| architecture, stack, API/data design | architect |
| implement, fix, refactor | developer |
| review quality, tech debt | code-auditor |
| write/run tests | testing |
| UI/UX, accessibility | ui-ux |
| datasets, statistics, charts | data |
| docs, reports, PDF/DOCX/XLSX | documents |
| SEO, website analysis | seo |
| schema, queries, migrations | database |
| slow, memory, profiling | performance |
| APIs, webhooks, MCP | integration |
| scripts, scheduled jobs | automation |
| plan, milestones, priorities | project-manager |
| lessons, project notes | learning |

Complexity: 1 = one file/answer → no agent or one; 2 = several steps/one domain → one agent (+ checker if risky); 3 = multi-domain → 2-4 agents, parallel only when independent.
Typical combos: "analyse project + security + fixes" = security → developer → testing (sequential, fixes only if allowed); "launch idea" = research ∥ business ∥ creative → synthesis.
Agent model hints are fixed per agent file (cheap `haiku` for planning/learning, `sonnet` otherwise). PP-Agent cannot switch the session model; the user does that with /model.
