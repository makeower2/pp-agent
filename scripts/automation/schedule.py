"""Generate (never silently install) external-scheduler definitions that run a PP-Agent job.
Claude Code does not run in the background; real recurring jobs need cron / systemd / launchd / Task Scheduler / CI.
Jobs run `claude -p` non-interactively with an explicit, minimal allowedTools list."""
import shlex, sys
from pathlib import Path

SCOPES = {
    "read-only": "Read,Grep,Glob,Bash(git log:*),Bash(git status:*),Bash(python3 *pp.py*)",
    "project-write": "Read,Grep,Glob,Edit,Write,Bash(git log:*),Bash(git status:*),Bash(python3 *pp.py*)",
}


def build(name, prompt, cron, project, scope="read-only", max_turns=15, log=None):
    if scope not in SCOPES:
        raise ValueError("scope must be read-only or project-write")
    log = log or f"{Path.home()}/.local/state/pp-agent/{name}.log"
    cmd = (f"cd {shlex.quote(project)} && claude -p {shlex.quote(prompt)} --allowedTools {shlex.quote(SCOPES[scope])} "
           f"--max-turns {int(max_turns)} >> {shlex.quote(log)} 2>&1")
    return dict(
        name=name, scope=scope, trigger=f"cron: {cron}", ends="after --max-turns or when the task completes; one process per run",
        permissions=f"--allowedTools {SCOPES[scope]} (anything else is denied in non-interactive mode)",
        cron_line=f"{cron} {cmd}",
        systemd_service=f"[Unit]\nDescription=PP-Agent job {name}\n[Service]\nType=oneshot\nExecStart=/bin/bash -lc {shlex.quote(cmd)}\n",
        github_actions=("# needs repository secret ANTHROPIC_API_KEY (billed API usage) - review before enabling\n"
                        f"on:\n  schedule:\n    - cron: '{cron}'\njobs:\n  {name}:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n"
                        "      - run: npm i -g @anthropic-ai/claude-code\n"
                        f"      - run: claude -p {shlex.quote(prompt)} --allowedTools {shlex.quote(SCOPES[scope])} --max-turns {int(max_turns)}\n"
                        "        env:\n          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}\n"),
        note="Nothing was installed. Copy the definition you want; each run consumes tokens/API cost and counts toward limits.automation jobs.",
    )
