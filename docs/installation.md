# Installation

**From GitHub (after you publish the repo):**
```bash
claude plugin marketplace add makeower2/pp-agent
claude plugin install pp-agent@pp-agent
```
In a session use `/reload-plugins` after changes. **Local development:** `claude --plugin-dir /path/to/pp-agent`.

**Requirements:** Claude Code ≥ 2.1.323 (manifest `engines`), Python ≥ 3.10 as `python3`, git (for history scans). Optional: Pillow, segno.
**Verify:** `python3 scripts/pp.py validate-plugin && python3 -m unittest discover -s tests -t .`  and `claude plugin validate .`
**Uninstall:** `claude plugin uninstall pp-agent` (plugin data in `~/.claude/plugins/data/` is removed unless kept).
Windows: use `python` aliasing to `python3` or edit `hooks/hooks.json` (not tested on Windows).
