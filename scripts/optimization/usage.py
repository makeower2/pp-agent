"""Token usage from Claude Code's own transcripts (~/.claude/projects/**/*.jsonl).
Real numbers only: what the transcripts record. Costs are ESTIMATES from the user-editable price table
(0 = unknown -> n/a). Separate API calls made by user code are NOT visible here, so nothing is double-counted."""
import json, os, sys, time
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from ppcommon import data_dir, load_config

FIELDS = ("input", "output", "cache_read", "cache_write", "calls")


def projects_root():
    base = os.environ.get("CLAUDE_CONFIG_DIR") or str(Path.home() / ".claude")
    return Path(base) / "projects"


def parse_file(path: Path):
    """-> {day: {model: {agent: {field: n}}}} ; dedupes streamed duplicates by message id."""
    seen, out = set(), {}
    is_sub_file = "subagents" in path.parts
    try:
        fh = open(path, encoding="utf-8", errors="replace")
    except OSError:
        return out
    with fh:
        for line in fh:
            if '"usage"' not in line:
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            m = d.get("message")
            if not isinstance(m, dict) or not isinstance(m.get("usage"), dict):
                continue
            key = m.get("id") or d.get("requestId") or d.get("uuid")
            if key in seen:
                continue
            seen.add(key)
            u = m["usage"]
            day = (d.get("timestamp") or "unknown")[:10]
            agent = "subagent:" + str(d.get("agentId") or path.stem) if (d.get("isSidechain") or is_sub_file) else "main"
            model = m.get("model") or "unknown"
            if model == "<synthetic>":
                continue
            b = out.setdefault(day, {}).setdefault(model, {}).setdefault(agent, dict.fromkeys(FIELDS, 0))
            b["input"] += u.get("input_tokens", 0) or 0
            b["output"] += u.get("output_tokens", 0) or 0
            b["cache_read"] += u.get("cache_read_input_tokens", 0) or 0
            b["cache_write"] += u.get("cache_creation_input_tokens", 0) or 0
            b["calls"] += 1
    return out


def _index_path():
    return data_dir() / "usage-index.json"


def scan(root=None, project_filter=None):
    """Incrementally index transcripts: only files whose (mtime,size) changed are re-parsed."""
    root = Path(root) if root else projects_root()
    idx_p = _index_path()
    try:
        idx = json.loads(idx_p.read_text())
    except Exception:
        idx = {}
    if idx.get("_root") != str(root):
        idx = {"_root": str(root)}
    files = {}
    if root.exists():
        for p in root.rglob("*.jsonl"):
            try:
                st = p.stat()
            except OSError:
                continue
            files[str(p)] = (st.st_mtime, st.st_size)
    new = {"_root": str(root)}
    for fp, (mt, sz) in files.items():
        old = idx.get(fp)
        if old and old["mtime"] == mt and old["size"] == sz:
            new[fp] = old
        else:
            new[fp] = {"mtime": mt, "size": sz, "data": parse_file(Path(fp))}
    try:
        idx_p.write_text(json.dumps(new))
    except OSError:
        pass
    sel = {k: v for k, v in new.items() if k != "_root" and (not project_filter or project_filter in k)}
    return sel


def aggregate(sel, since_day=None):
    tot = dict.fromkeys(FIELDS, 0)
    by_day, by_model, by_agent = (defaultdict(lambda: dict.fromkeys(FIELDS, 0)) for _ in range(3))
    for ent in sel.values():
        for day, models in ent["data"].items():
            if since_day and day < since_day:
                continue
            for model, agents in models.items():
                for agent, b in agents.items():
                    kind = "main" if agent == "main" else "subagent"
                    for f in FIELDS:
                        tot[f] += b[f]
                        by_day[day][f] += b[f]
                        by_model[model][f] += b[f]
                        by_agent[kind][f] += b[f]
    return tot, by_day, by_model, by_agent


def est_cost(b, model, cfg):
    pt = cfg.get("pricing_usd_per_mtok", {})
    p = pt.get(model) or pt.get("default") or {}
    if not any(p.get(k) for k in ("input", "output", "cache_read", "cache_write")):
        return None
    return (b["input"] * p.get("input", 0) + b["output"] * p.get("output", 0)
            + b["cache_read"] * p.get("cache_read", 0) + b["cache_write"] * p.get("cache_write", 0)) / 1e6


def cost_for(sel, cfg, since_day=None):
    total, known = 0.0, False
    for ent in sel.values():
        for day, models in ent["data"].items():
            if since_day and day < since_day:
                continue
            for model, agents in models.items():
                for b in agents.values():
                    c = est_cost(b, model, cfg)
                    if c is not None:
                        total += c
                        known = True
    return total if known else None


def total_tokens(b):
    return b["input"] + b["output"] + b["cache_write"]  # billable-ish fresh tokens; cache_read reported separately


def budget_status(cfg=None):
    cfg = cfg or load_config()
    lim = cfg["limits"]
    if not any(lim.get(k) for k in ("daily_tokens", "monthly_tokens", "daily_cost_usd", "monthly_cost_usd")):
        return []  # no limits configured: never touch transcripts
    today = time.strftime("%Y-%m-%d", time.gmtime())
    month = today[:7] + "-01"
    sel = scan()
    out = []
    checks = (("daily_tokens", today, "tokens"), ("monthly_tokens", month, "tokens"),
              ("daily_cost_usd", today, "cost"), ("monthly_cost_usd", month, "cost"))
    for key, since, kind in checks:
        limit = lim.get(key, 0)
        if not limit:
            continue
        if kind == "tokens":
            tot = aggregate(sel, since)[0]
            used = total_tokens(tot)
        else:
            used = cost_for(sel, cfg, since)
            if used is None:
                out.append(dict(limit=key, state="unknown", note="cost limit set but pricing table is empty"))
                continue
        out.append(dict(limit=key, used=round(used, 4), max=limit, state="exceeded" if used >= limit else ("warn" if used >= 0.8 * limit else "ok")))
    return out


def fmt(n):
    return f"{n:,}".replace(",", " ")


def report(project=None, days=30, as_json=False):
    cfg = load_config()
    sel = scan(project_filter=project)
    since = time.strftime("%Y-%m-%d", time.gmtime(time.time() - days * 86400))
    tot, by_day, by_model, by_agent = aggregate(sel, since)
    cost = cost_for(sel, cfg, since)
    if as_json:
        return json.dumps(dict(since=since, total=tot, by_day=by_day, by_model=by_model, by_agent=by_agent, est_cost_usd=cost), indent=2)
    L = [f"# PP-Agent usage (last {days} days, from Claude Code transcripts)", "",
         f"Source: `{projects_root()}` ({len(sel)} transcript files{', filter: ' + project if project else ''}). Mode: **{cfg['mode']}**", "",
         "| Metric | Value |", "|---|---|",
         f"| Input tokens | {fmt(tot['input'])} |", f"| Output tokens | {fmt(tot['output'])} |",
         f"| Cache read | {fmt(tot['cache_read'])} |", f"| Cache creation | {fmt(tot['cache_write'])} |",
         f"| Model calls | {fmt(tot['calls'])} |",
         f"| Est. cost | {'$%.2f (ESTIMATE from your price table)' % cost if cost is not None else 'n/a - set pricing_usd_per_mtok in config'} |", ""]
    L += ["## By day", "", "| Day | In | Out | Cache read | Cache create | Calls |", "|---|---|---|---|---|---|"]
    for d in sorted(by_day)[-14:]:
        b = by_day[d]
        L.append(f"| {d} | {fmt(b['input'])} | {fmt(b['output'])} | {fmt(b['cache_read'])} | {fmt(b['cache_write'])} | {b['calls']} |")
    L += ["", "## By model", "", "| Model | In | Out | Cache read | Cache create | Calls |", "|---|---|---|---|---|---|"]
    for m, b in sorted(by_model.items(), key=lambda x: -x[1]['output']):
        L.append(f"| {m} | {fmt(b['input'])} | {fmt(b['output'])} | {fmt(b['cache_read'])} | {fmt(b['cache_write'])} | {b['calls']} |")
    L += ["", "## Main thread vs subagents", "", "| Kind | Out | Cache create | Calls |", "|---|---|---|---|"]
    for k, b in by_agent.items():
        L.append(f"| {k} | {fmt(b['output'])} | {fmt(b['cache_write'])} | {b['calls']} |")
    # inefficiency heuristics (real data only)
    notes = []
    if tot["cache_read"] + tot["input"] + tot["cache_write"]:
        ratio = tot["cache_read"] / (tot["cache_read"] + tot["input"] + tot["cache_write"])
        notes.append(f"Cache-read share of input-side tokens: {ratio:.0%} (higher is cheaper).")
        if ratio < 0.5 and tot["calls"] > 50:
            notes.append("Low cache-hit share: long pauses (>5 min / 1 h TTL) or frequently changing prefixes can cause this.")
    sub = by_agent.get("subagent")
    if sub and tot["output"] and sub["output"] / tot["output"] > 0.6:
        notes.append("Over 60% of output tokens come from subagents: consider MAXIMUM_ECONOMY/BALANCED or fewer parallel agents.")
    L += ["", "## Observations", ""] + [f"- {n}" for n in notes] if notes else []
    L += ["", "## Not available", "",
          "- Per-PP-Agent-module and per-agent-*type* consumption: Claude Code transcripts record agent ids, not module names. Only main-vs-subagent and model splits are exact.",
          "- Usage of standalone API calls made by your own code is not in these transcripts (hence no double counting); track it in your own provider console.",
          "- Costs are estimates; verify against your Anthropic/Claude plan billing."]
    st = budget_status(cfg)
    if st:
        L += ["", "## Budget limits", ""] + [f"- {s['limit']}: {s['state']}" + (f" ({s['used']} / {s['max']})" if 'used' in s else f" - {s.get('note','')}") for s in st]
    return "\n".join(L) + "\n"


def hook_budget_context():
    """Text for UserPromptSubmit hook, or '' if all fine."""
    try:
        bad = [s for s in budget_status() if s["state"] in ("exceeded", "warn")]
    except Exception:
        return ""
    if not bad:
        return ""
    parts = [f"{s['limit']} {s['state']} ({s['used']}/{s['max']})" for s in bad]
    msg = "PP-Agent budget: " + "; ".join(parts) + ". "
    if any(s["state"] == "exceeded" for s in bad):
        msg += ("Limit reached: pause non-urgent work (no new subagents, no automated jobs), tell the user, offer to raise the limit "
                "(`/pp-agent:settings`), and keep security checks active.")
    else:
        msg += "Approaching limit: prefer single-agent, terse output."
    return msg
