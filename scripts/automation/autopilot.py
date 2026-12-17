"""Autopilot: opt-in weekly unattended project check. State + the self-contained prompt for the scheduled run.
Nothing is scheduled here: the `autopilot` skill creates the schedule (desktop-app scheduled task, or cron) AFTER the user says yes."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from ppcommon import data_dir, load_config, iso

CRON_RX = re.compile(r"^\s*\S+\s+\S+\s+\S+\s+\S+\s+\S+\s*$")
SCOPES = ("report-only", "safe-fix")


def _p():
    return data_dir() / "autopilot.json"


def state():
    try:
        return json.loads(_p().read_text())
    except Exception:
        return {"offered": False, "declined": False, "projects": {}}


def _save(s):
    _p().write_text(json.dumps(s, indent=2))


def should_offer(cfg=None):
    cfg = cfg or load_config()
    ap = cfg.get("autopilot", {})
    s = state()
    return bool(ap.get("offer_once", True)) and not ap.get("enabled") and not s["offered"] and not s["projects"]


def mark_offered():
    s = state(); s["offered"] = True; s["offered_at"] = iso(); _save(s); return s


def decline():
    s = state(); s["offered"] = True; s["declined"] = True; _save(s); return s


def enable(project, cron=None, scope=None, backend="app-scheduled-task"):
    cfg = load_config()["autopilot"]
    cron = cron or cfg["cron"]; scope = scope or cfg["scope"]
    if not CRON_RX.match(cron):
        raise ValueError("cron must have 5 fields")
    if scope not in SCOPES:
        raise ValueError(f"scope must be one of {SCOPES}")
    s = state(); s["offered"] = True; s["declined"] = False
    s["projects"][str(Path(project).resolve())] = dict(cron=cron, scope=scope, backend=backend, enabled_at=iso())
    _save(s); return s


def disable(project=None):
    s = state()
    if project:
        s["projects"].pop(str(Path(project).resolve()), None)
    else:
        s["projects"] = {}
    _save(s); return s


def run_prompt(project, scope="safe-fix"):
    """Self-contained prompt for the unattended run (the run has no memory of any conversation)."""
    if scope not in SCOPES:
        raise ValueError(f"scope must be one of {SCOPES}")
    fix = ("SAFE-FIX scope: you MAY edit files, but only (a) add missing secret-file patterns to .gitignore, and (b) fix a CONFIRMED finding when the fix is "
           "mechanical, local, at most 10 lines, and the project's tests pass before and after. Everything else: propose only. Leave all edits uncommitted "
           "and list them (git diff --stat). Never commit, push, delete files, change dependencies, or touch config/production data."
           if scope == "safe-fix" else
           "REPORT-ONLY scope: do not modify any project file. Propose fixes as diffs in the report.")
    return f"""AUTOPILOT RUN (PP-Agent weekly project check). Project folder: {project}
Goal: check this project by yourself and write concrete, prioritised suggestions. Nobody is watching: never wait for input; if something needs approval, skip it and say so in the report.

Setup: PP="$(ls -d "$HOME"/.claude/plugins/cache/pp-agent/pp-agent/*/scripts/pp.py 2>/dev/null | sort -V | tail -1)"; if empty, the PP-Agent plugin is not installed: stop and report that. Prefix helper calls with CLAUDE_PLUGIN_DATA="$HOME/.claude/plugins/data/pp-agent-pp-agent" CLAUDE_PROJECT_DIR="{project}".
Steps (cd to the project first):
1. python3 "$PP" cache changed autopilot   (files changed since the previous autopilot run; first run = everything)
2. python3 "$PP" secrets . (first run with history, later --no-history); python3 "$PP" audit . --changed; python3 "$PP" deps .
3. Read the code around every high/critical finding; drop false positives; mark each remaining one confirmed / likely / unverified.
4. If the project has an obvious test command (npm test, pytest, go test, cargo test, ...), run it once and report the REAL result (never invent results).
5. {fix}
6. Save the full report as Markdown to "$HOME/.claude/plugins/data/pp-agent-pp-agent/reports/autopilot-<date>.md" (create the folder). Do not write reports into the project.
7. Final message (this is what the user reads): 5 lines max overview, then the top 5 findings with file:line, impact and the proposed or applied fix, then what was NOT checked. Same language as the project's README/comments.
Rules: never print full secrets (masked values only); no network access beyond what these steps need; label FACT / ESTIMATE / HYPOTHESIS; a clean result is a valid result - say "nothing new found" briefly instead of padding.
Scope: {scope}.
"""
