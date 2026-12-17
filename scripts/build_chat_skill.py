#!/usr/bin/env python3
"""Build `pp-agent-chat.zip`: a claude.ai / desktop-app *skill* version of PP-Agent for normal chat.
Generated from the plugin's agents and scripts so both stay in sync. Chat has no hooks and no subagents:
the agents' instructions become on-demand playbooks the model follows itself; scripts run in the code sandbox."""
import argparse, re, shutil, sys, tempfile, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "pp-agent-chat"

DESCRIPTION = (
    "Multi-role assistant for planning and doing real work: pricing and competitor analysis, business scenarios and margins, marketing copy, "
    "research with sources, creative options, security review of uploaded code or files (leaked keys, vulnerabilities), code review and "
    "development help, tests, data analysis, documents and reports, SEO, databases, automation plans, project plans, and gift/discount "
    "voucher files (PNG, JPG, PDF) with unique codes. Use for any non-trivial business, technical or creative task. "
    "Picks the right playbook itself, labels facts vs estimates, never prints full secrets."
)

SKILL_MD = f"""---
name: {NAME}
description: {DESCRIPTION}
---
# PP-Agent (chat edition)

You act as one assistant with many specialist roles. Work like this:

1. **Understand the goal.** Restate it in one line. Ask at most one question, only if the answer would change the result a lot; otherwise state your assumptions and continue.
2. **Pick the smallest set of roles.** Read `references/routing.md` (one table) and open ONLY the playbook(s) in `references/playbooks/` that fit. Simple task: just answer. Never load all playbooks.
3. **Do the work yourself** following the playbook. Use scripts only when files are involved (see below). Do not claim you ran something you did not.
4. **Check before answering:** contradictions, unsupported numbers, missing assumptions.
5. **Answer once, conclusion first.** In the user's language. Short sections, tables for comparisons. End with what was verified, what was not, and the next step.

Always apply `references/protocol.md` (fact / estimate / hypothesis labels, no invented data or sources, masked secrets, confirm before irreversible actions, always find the closest safe alternative instead of just declining).

## Tools in this chat edition (code sandbox)
Run from this skill's folder: `python3 scripts/ppchat.py <command>`. Works on files the user uploaded or that you created.
| Command | Use |
|---|---|
| `secrets <dir> --no-history` | find API keys/tokens/passwords (masked output) |
| `audit <dir>` | code vulnerability heuristics (candidates: verify each by reading the code) |
| `deps <dir>` | offline dependency hygiene |
| `full-security <dir> --out report.md --no-history` | all three as a severity-ranked report |
| `voucher issue --out out --type gift --title "..." --value "..." --issuer "..." --size a5 --format pdf --count 5 --valid-days 365 --terms "..." --no-qr` | real PNG/JPG/PDF vouchers + `voucher-registry.csv`; `voucher check|redeem --out out --code CODE` |
| `web <url>` | polite page snapshot with change/price diff (only if the sandbox has internet access; respects robots.txt) |
| `schedule --name N --prompt P --cron "0 8 * * 1"` | generate a cron / systemd / CI job definition (installs nothing) |
Vouchers need Pillow (`python3 -m pip install pillow` if missing); QR codes need `segno` (omit with `--no-qr` if unavailable). Deliver created files to the user (PDF, images, report.md).

## Limits of the chat edition (say so when relevant)
No automatic file/command guards, no token budget hooks, no separate sub-agents, no access to the user's disk beyond uploaded files, and internet may be unavailable in the sandbox. For work inside a local project folder, the Claude Code plugin does this automatically.
Scans are heuristics, not proof. Estimates are estimates. Voucher terms need legal review.
"""

CHAT_ROUTING = """# Routing (open one playbook, not all)

| Task | Playbook |
|---|---|
| facts, sources, comparisons, competitor info | playbooks/research.md |
| ideas, names, concepts | playbooks/creative.md |
| business model, margins, ROI, scenarios | playbooks/business.md |
| prices, bundles, discounts | playbooks/pricing.md |
| ads, posts, newsletters, campaigns | playbooks/marketing.md |
| vouchers / gift cards as files | playbooks/voucher.md |
| leaked keys, vulnerabilities, dependencies | playbooks/security.md |
| architecture, stack, API design | playbooks/architect.md |
| write/fix/refactor code | playbooks/developer.md |
| code review, tech debt | playbooks/code-auditor.md |
| tests | playbooks/testing.md |
| UI/UX, accessibility | playbooks/ui-ux.md |
| data analysis, charts | playbooks/data.md |
| documents, reports, spreadsheets | playbooks/documents.md |
| SEO, website analysis | playbooks/seo.md |
| schema, queries, migrations | playbooks/database.md |
| slowness, profiling | playbooks/performance.md |
| APIs, webhooks, MCP | playbooks/integration.md |
| scripts, scheduled jobs | playbooks/automation.md |
| plans, milestones | playbooks/project-manager.md |
| lessons, project notes | playbooks/learning.md |

Complexity 1: answer directly. 2: one playbook. 3: two or three playbooks in sequence (e.g. research -> business -> pricing), merging results into one answer.
"""

WRAPPER = '''#!/usr/bin/env python3
"""Chat-sandbox entry point: restricts PP-Agent's CLI to the commands that make sense without hooks or a project folder."""
import os, sys, tempfile
os.environ.setdefault("CLAUDE_PLUGIN_DATA", os.path.join(tempfile.gettempdir(), "pp-agent-chat-data"))
os.environ.setdefault("CLAUDE_PROJECT_DIR", os.getcwd())
ALLOWED = {"secrets", "audit", "deps", "full-security", "report", "voucher", "web", "schedule", "cache"}
if len(sys.argv) < 2 or sys.argv[1] not in ALLOWED:
    sys.exit("usage: ppchat.py {" + "|".join(sorted(ALLOWED)) + "} ...")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pp
sys.exit(pp.main(sys.argv[1:]))
'''


def playbook(src: Path) -> str:
    t = src.read_text(encoding="utf-8")
    t = re.sub(r"\A---\n.*?\n---\n", "", t, flags=re.S)
    t = re.sub(r"\nHelper CLI:.*?\n", "\n", t)
    t = t.replace('python3 "$PP"', "python3 scripts/ppchat.py").replace("`$PP`", "`python3 scripts/ppchat.py`")
    t = re.sub(r"\bpp\.py\b", "scripts/ppchat.py", t)
    t = t.replace("Finish with a result no longer than the mode's output budget; lead with the conclusion.",
                  "Lead with the conclusion; keep the answer as short as the task allows.")
    return ("> Playbook: follow it yourself in this chat (there are no separate sub-agents). Tool names mentioned under "
            "'Permissions' refer to the Claude Code plugin; here use only what this chat provides.\n\n" + t.strip() + "\n")


def build(out: Path) -> Path:
    tmp = Path(tempfile.mkdtemp())
    top = tmp / NAME
    (top / "references" / "playbooks").mkdir(parents=True)
    (top / "scripts").mkdir()
    (top / "config").mkdir()
    (top / "SKILL.md").write_text(SKILL_MD, encoding="utf-8")
    (top / "references" / "routing.md").write_text(CHAT_ROUTING, encoding="utf-8")
    proto = (ROOT / "skills" / "protocol" / "SKILL.md").read_text(encoding="utf-8")
    proto = re.sub(r"\A---\n.*?\n---\n", "", proto, flags=re.S)
    helpf = (ROOT / "skills" / "pp-agent" / "modules" / "helpfulness.md").read_text(encoding="utf-8")
    (top / "references" / "protocol.md").write_text(proto.strip() + "\n\n" + helpf.strip() + "\n", encoding="utf-8")
    for a in sorted((ROOT / "agents").glob("*.md")):
        (top / "references" / "playbooks" / a.name).write_text(playbook(a), encoding="utf-8")
    S = ROOT / "scripts"
    shutil.copytree(S / "lib", top / "scripts" / "lib", ignore=shutil.ignore_patterns("__pycache__"))
    for d in ("security", "reporting", "vouchers", "web", "automation"):
        shutil.copytree(S / d, top / "scripts" / d, ignore=shutil.ignore_patterns("__pycache__"))
    (top / "scripts" / "optimization").mkdir()
    shutil.copy(S / "optimization" / "cache.py", top / "scripts" / "optimization" / "cache.py")
    shutil.copy(S / "pp.py", top / "scripts" / "pp.py")
    (top / "scripts" / "ppchat.py").write_text(WRAPPER, encoding="utf-8")
    shutil.copy(ROOT / "config" / "default.json", top / "config" / "default.json")
    shutil.copy(ROOT / "LICENSE", top / "LICENSE")
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(top.rglob("*")):
            if p.is_file():
                z.write(p, p.relative_to(tmp).as_posix())
    shutil.rmtree(tmp)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "dist" / f"{NAME}.zip"))
    args = ap.parse_args()
    p = build(Path(args.out))
    print(f"{p} ({p.stat().st_size} bytes)")
