"""Structural validation of the plugin itself (complements `claude plugin validate`)."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from ppcommon import PLUGIN_ROOT as R

REQUIRED_SKILLS = "pp-agent research competitor business pricing marketing voucher creative security code architect developer test design data documents seo database performance integrate automate project audit report settings autopilot pdf".split()


def fm(path):
    t = path.read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n", t, re.S)
    if not m:
        return None, t
    d = {}
    for line in m.group(1).splitlines():
        if re.match(r"^[A-Za-z_-]+:", line):
            k, _, v = line.partition(":")
            d[k.strip()] = v.strip().strip('"')
    return d, t


def run():
    e = []
    mp = R / ".claude-plugin" / "plugin.json"
    try:
        man = json.loads(mp.read_text())
    except Exception as x:
        return [f"plugin.json: {x}"]
    if man.get("name") != "pp-agent":
        e.append("plugin.json name must be pp-agent")
    extra = [p.name for p in (R / ".claude-plugin").iterdir() if p.name not in ("plugin.json", "marketplace.json")]
    if extra:
        e.append(f".claude-plugin contains unexpected files: {extra}")
    for n in REQUIRED_SKILLS:
        p = R / "skills" / n / "SKILL.md"
        if not p.exists():
            e.append(f"missing skill {n}"); continue
        d, t = fm(p)
        if not d or not d.get("description"):
            e.append(f"skill {n}: frontmatter/description missing")
        elif len(d["description"]) > 900:
            e.append(f"skill {n}: description too long (token cost)")
        if len(t.splitlines()) > 120:
            e.append(f"skill {n}: > 120 lines, move detail into a lazily loaded module file")
    for p in sorted((R / "agents").glob("*.md")):
        d, t = fm(p)
        if not d or not d.get("name") or not d.get("description"):
            e.append(f"agent {p.name}: name/description missing")
        elif d["name"] != p.stem:
            e.append(f"agent {p.name}: name != filename")
        if d and any(k in d for k in ("permissionMode", "hooks", "mcpServers")):
            e.append(f"agent {p.name}: field not supported in plugin agents")
        if d and not d.get("tools"):
            e.append(f"agent {p.name}: must declare explicit tools (least privilege)")
    try:
        h = json.loads((R / "hooks" / "hooks.json").read_text())
        for ev, groups in h["hooks"].items():
            for g in groups:
                for hk in g["hooks"]:
                    if "${CLAUDE_PLUGIN_ROOT}" not in hk.get("command", ""):
                        e.append(f"hook {ev}: command must use ${{CLAUDE_PLUGIN_ROOT}}")
    except Exception as x:
        e.append(f"hooks.json: {x}")
    sys.path.insert(0, str(R / "scripts"))
    import config_cli
    from ppcommon import deep_merge
    from validate_config import validate
    d = json.loads((R / "config" / "default.json").read_text())
    e += [f"default.json {x}" for x in validate(d, config_cli.schema())]
    if d.get("mode") != "BALANCED":
        e.append("default mode must be BALANCED")
    return e
