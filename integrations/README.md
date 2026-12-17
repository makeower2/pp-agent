# Integrations
Nothing here is enabled by default and no integration is bundled. `/pp-agent:integrate` designs one on request, states cost and what data leaves your machine, and marks it **WORKING** (tested with your credentials) or **PREPARED**.
Rules: credentials only via env vars or Claude Code plugin `userConfig` (`sensitive: true`); hosts you intend to call go in `security.allowed_network_hosts`; MCP servers are added to your project's `.mcp.json` by you after review.
