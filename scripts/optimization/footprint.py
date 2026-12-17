"""Static estimate of PP-Agent's always-on context cost (what is loaded before you use anything).
Estimate: ~4 characters per token (rough; real tokenisation differs)."""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from ppcommon import PLUGIN_ROOT as R


def _fm(p):
    m = re.match(r"---\n(.*?)\n---\n", p.read_text(encoding="utf-8"), re.S)
    return dict(l.split(":", 1) for l in (m.group(1).splitlines() if m else []) if re.match(r"^[A-Za-z_-]+:", l))


def measure():
    always, lazy = [], []
    for p in sorted((R / "skills").glob("*/SKILL.md")):
        fm = _fm(p); name = p.parent.name
        listed = fm.get("disable-model-invocation", "").strip() != "true" and fm.get("user-invocable", "").strip() != "false"
        row = (f"skill:{name}", len(fm.get("description", "")) + len(name), len(p.read_text()))
        (always if listed else lazy).append(row)
    for p in sorted((R / "agents").glob("*.md")):
        fm = _fm(p)
        always.append((f"agent:{p.stem}", len(fm.get("description", "")) + len(p.stem), len(p.read_text())))
    mods = [(f"module:{p.name}", 0, len(p.read_text())) for p in (R / "skills" / "pp-agent" / "modules").glob("*.md")]
    a = sum(x[1] for x in always)
    return dict(always_loaded_chars=a, always_loaded_tokens_est=a // 4, always_loaded_items=[x[0] for x in always],
                load_on_demand_skills=len(lazy), load_on_demand_chars=sum(x[2] for x in lazy + mods),
                note="ESTIMATE: listing text (name+description) of model-invocable skills and agents, plus the one-line SessionStart message; "
                     "agent bodies and skill bodies load only when used. Check your Claude Code version's own `claude plugin details <name>` for its projection.")
