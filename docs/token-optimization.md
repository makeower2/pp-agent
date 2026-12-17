# Token & cost optimization

## Modes (default `BALANCED`)
| Mode | Agents (max/parallel) | Output | Verification |
|---|---|---|---|
| MAXIMUM_ECONOMY | 1 / 1 | terse | minimal (security-relevant checks still run) |
| BALANCED | 3 / 2 | concise | standard |
| QUALITY | 6 / 3 | detailed | thorough, second sources |
| ADAPTIVE | 6 / 3 | concise | by complexity (1→economy, 2→balanced, 3/high-risk→quality) |

**Not possible:** switching the model automatically. Agent files pin cheap `haiku` for planning/learning and `sonnet` elsewhere; you control the main model with `/model`.

## Mechanisms that exist
- Lazy loading: the 24 specialist skills are manual-only (`disable-model-invocation`), modules are read on demand, agent bodies load on use. Always-on cost ≈ 850 tokens (estimate, `pp.py footprint`).
- Script-first work (zero model tokens): scans, diffs, hashing, rendering.
- Cache (`pp.py cache get|put|changed`) with TTL per kind; changed-files-only audits (`audit --changed`).
- Budget hook: before each prompt, compares today/month usage with `limits.*`; on exceed it injects a short instruction (pause non-urgent work, inform user, offer to raise limit, keep security checks). Incremental transcript index keeps this fast.

## Usage dashboard (`/pp-agent:report usage` or `pp.py usage`)
Real: input, output, cache read, cache creation, calls, by day, by model, main thread vs subagents — parsed from `~/.claude/projects/**/*.jsonl` (streamed duplicates removed). Estimated: cost (your price table). **Not available:** per-module/per-agent-type split; standalone API usage (not in transcripts, so never double-counted); historical data before your transcripts' retention.

## Measuring modes yourself
Run the same task in each mode in fresh sessions, then `pp.py usage --days 1 --json` before/after. No benchmark numbers are shipped, because none have been measured yet (see status).
