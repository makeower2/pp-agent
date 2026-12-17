# Contributing
- Run `python3 -m unittest discover -s tests -t .` and `python3 scripts/pp.py validate-plugin` before a PR (and `claude plugin validate .` if you have the CLI).
- Keep the main skill short; put detail in `skills/pp-agent/modules/` (lazy). Don't repeat shared rules in agents — they live in `skills/protocol`.
- No runtime dependencies without discussion; no network outside `scripts/web/`; never log or print full secrets; test fixtures must build fake credentials at runtime.
- Every new feature needs a test, and docs must say what is real vs prepared.
