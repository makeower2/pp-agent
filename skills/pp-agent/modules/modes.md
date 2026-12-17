# Consumption modes (config key `mode`; limits in `modes.<MODE>`)

- **MAXIMUM_ECONOMY**: ≤1 agent, no parallelism, terse output, minimal verification, reuse cache aggressively. Security checks still run when the task touches secrets/auth/data.
- **BALANCED** (default): ≤3 agents, ≤2 parallel, concise output, standard verification. Quality and security beat cosmetic savings.
- **QUALITY**: ≤6 agents, ≤3 parallel, deeper analysis, second-source checks, independent review of risky changes.
- **ADAPTIVE**: choose per task: complexity 1 → economy rules, 2 → balanced, 3 or high risk → quality. Stop adding analysis when the expected new information is small.

Always: lazy-load modules, filter tool output (grep/head, not whole files), analyse only changed files (`pp.py cache changed <scope>`), reuse cached verified results (check freshness TTL), don't repeat identical queries, summarize instead of replaying history.
Limits in config (`limits.*`): if a limit is exceeded the UserPromptSubmit hook says so — then pause non-urgent work, tell the user, offer to change the limit (`/pp-agent:settings`), keep security checks. Change mode: `pp.py config mode QUALITY`.
