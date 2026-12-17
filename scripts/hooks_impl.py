"""Hook handlers. Read JSON on stdin, answer on stdout/exit code per Claude Code hook protocol.
Principles: fail OPEN on internal errors (never brick the session), never log secrets, no network, no telemetry."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
sys.path.insert(0, str(Path(__file__).resolve().parent / "optimization"))
sys.path.insert(0, str(Path(__file__).resolve().parent / "security"))
from ppcommon import load_config

DANGEROUS = [
    (r"\brm\s+(-[a-zA-Z]*r[a-zA-Z]*f|-[a-zA-Z]*f[a-zA-Z]*r)[a-zA-Z]*\s+(/|~|\$HOME|/\*|\.\s*$|\.\.)", "recursive force delete of root/home/parent"),
    (r"\bmkfs(\.\w+)?\s", "formats a filesystem"),
    (r"\bdd\s+[^|;]*of=/dev/(sd|nvme|hd|disk)", "raw write to a block device"),
    (r":\(\)\s*\{\s*:\|:&\s*\};:", "fork bomb"),
    (r"\bgit\s+push\b[^;|&]*(--force\b|-f\b)", "force push"),
    (r"\bgit\s+reset\s+--hard\b", "discards uncommitted work"),
    (r"\bchmod\s+-R\s+0?777\s+/", "world-writable system tree"),
    (r"(curl|wget)[^|;&]*\|\s*(sudo\s+)?(ba|z)?sh\b", "pipes a remote script into a shell"),
    (r"\b(DROP|TRUNCATE)\s+(TABLE|DATABASE|SCHEMA)\b", "destructive SQL"),
    (r"\bDELETE\s+FROM\s+\w+\s*;?\s*$", "DELETE without WHERE"),
    (r"\bnpm\s+publish\b|\btwine\s+upload\b|\bgh\s+release\s+create\b", "publishes publicly"),
    (r"\bkubectl\s+delete\b|\bterraform\s+(destroy|apply)\b", "infrastructure change"),
    (r">\s*~?/?\.(ssh|aws|gnupg)/|\bcat\s+~?/?\.(ssh/id_|aws/credentials)", "touches credential stores"),
]
SECRET_RX = re.compile(r"(AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{50,}|sk-ant-[A-Za-z0-9_\-]{20,}|sk_live_[0-9A-Za-z]{16,}|-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY-----)")


def _ask(reason):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask", "permissionDecisionReason": "PP-Agent: " + reason}}))


def pre_tool(d):
    cfg = load_config()["security"]
    tool, ti = d.get("tool_name", ""), d.get("tool_input", {}) or {}
    if tool == "Bash" and cfg["block_dangerous_commands"]:
        cmd = ti.get("command", "")
        for rx, why in DANGEROUS:
            if re.search(rx, cmd, re.I if "SQL" in why else 0):
                _ask(f"{why}. Confirm explicitly before running.")
                return 0
    if tool in ("Write", "Edit", "MultiEdit") and cfg["guard_secret_writes"]:
        body = ti.get("content") or ti.get("new_string") or ""
        if SECRET_RX.search(body) and "pp-agent:allow-secret" not in body:
            _ask("content looks like a real credential (value not shown). Use an env var or secret manager instead.")
    return 0


def _summarize(findings, limit=5):
    sev = [f for f in findings if f["severity"] in ("critical", "high")]
    if not sev:
        return ""
    lines = [f"- [{f['severity']}] {f['rule']} {f['file']}:{f.get('line', 0)} ({f.get('evidence', '')[:60]})" for f in sev[:limit]]
    more = f" (+{len(sev) - limit} more)" if len(sev) > limit else ""
    return "\n".join(lines) + more


def _auto_scan_changed(cfg):
    """Zero-token scan of files changed since the last session start. Capped, outside-repo state."""
    import itertools, secretscan, codeaudit, cache
    from ppcommon import iter_files, project_dir
    root = project_dir().resolve()
    if root == Path.home().resolve() or root == Path("/"):
        return ""
    cap = cfg["autonomy"]["auto_checks"]["max_files"]
    pf = cache.project_files(root, cap)
    if pf is None:
        return ""
    ch = cache.changed_files("autostart", root, files=pf)
    files = [root / r for r in ch["changed"]]
    found = []
    for f in files:
        from ppcommon import read_text_safe
        txt = read_text_safe(f)
        if txt is not None:
            found += secretscan.scan_text(txt, f.relative_to(root).as_posix())
    found += codeaudit.audit(root, files)
    return _summarize(found)


def _initial_survey(cfg):
    """Once per project: zero-token profile text for the first reply; None if already done/disabled/not a project."""
    if not cfg["autonomy"].get("initial_survey", True):
        return None
    import cache, projprofile as profile
    from ppcommon import project_dir, project_state_dir
    root = project_dir().resolve()
    if root == Path.home().resolve() or root == Path("/"):
        return None
    flag = project_state_dir() / "surveyed.json"
    if flag.exists():
        return None
    pf = cache.project_files(root, cfg["autonomy"]["auto_checks"]["max_files"])
    if pf is None:
        flag.write_text("{}")
        return "large project (over the file cap): profile skipped; ask the user which folder to look at first."
    text = profile.as_text(profile.profile(root, pf))
    flag.write_text(json.dumps({"surveyed": True}))
    return text


def post_edit(d):
    import secretscan, codeaudit
    from ppcommon import read_text_safe
    cfg = load_config()
    if not cfg["autonomy"]["auto_checks"]["post_edit_scan"]:
        return 0
    fp = (d.get("tool_input") or {}).get("file_path")
    if not fp:
        return 0
    p = Path(fp)
    txt = read_text_safe(p) if p.is_file() else None
    if txt is None:
        return 0
    found = secretscan.scan_text(txt, p.name) + codeaudit.audit(p.parent, [p])
    s = _summarize(found)
    if s:
        msg = ("PP-Agent auto-check of the file you just edited found:\n" + s +
               "\nFix these now (or explain why they are false positives) before continuing; never print full secret values.")
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": msg}}))
    return 0


def session_start(d):
    cfg = load_config()
    msg = (f"PP-Agent active. Mode: {cfg['mode']}. "
           "Rules: pick the fewest agents that fit; label facts vs estimates; never print full secrets.")
    if cfg.get("autonomy", {}).get("auto_route", True):
        msg += (" AUTO-ROUTE: the user will not type slash commands. For any non-trivial request (analysis, research, security, "
                "business, marketing, vouchers, code, tests, docs, data, SEO, automation) invoke the pp-agent:pp-agent skill yourself "
                "and delegate to the matching pp-agent:* subagents without being asked. Trivial questions: answer directly. "
                "Still ask before destructive, public, paid or irreversible actions.")
    if cfg.get("output", {}).get("pdf_reports", True):
        msg += (" PDF OUTPUT: put every substantial answer (advice, findings, suggestions, plans, price lists, reports) into a PDF via the "
                "pp-agent:pdf skill and give the user a short chat summary plus the file path.")
    if cfg["autonomy"]["auto_checks"]["session_start_scan"]:
        try:
            s = _auto_scan_changed(cfg)
        except Exception:
            s = ""
        if s:
            msg += ("\nPP-Agent auto-check (files changed since last session) found high-severity candidates:\n" + s +
                    "\nTell the user briefly at your first reply, verify them, and offer fixes. Do not start scanning everything again.")
    try:
        survey = _initial_survey(cfg)
        if survey:
            msg += ("\nPP-AGENT FIRST LOOK (first session in this project, run it automatically even if the user only says hello): start your first reply with a "
                    "short 'PP-Agent first look' (max 12 lines): what the project is (from the profile below), the top findings above if any (verify by reading the "
                    "code, drop false positives), and 3-5 concrete, prioritised suggestions. Use no subagents unless a finding is serious. Then answer the user's "
                    "actual request.\nPROFILE: " + survey)
    except Exception:
        pass
    try:
        import autopilot
        from ppcommon import project_dir
        pd = project_dir().resolve()
        if pd != Path.home().resolve() and pd != Path("/") and autopilot.should_offer(cfg):
            autopilot.mark_offered()  # offer exactly once per user
            msg += ("\nPP-AUTOPILOT OFFER (first run only): in your first reply, after helping with the user's request, ask ONE short yes/no question: "
                    "'Should PP-Agent check this project automatically every Monday 08:30 and send you suggestions (reads files; may apply only safe, "
                    "test-covered fixes, never commits or pushes; uses tokens)?' If yes OR no, invoke the pp-agent:autopilot skill with the answer (it records a 'no' so you never ask again).")
    except Exception:
        pass
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": msg}}))
    return 0


def prompt_submit(d):
    import usage
    m = usage.hook_budget_context()
    if m:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": m}}))
    return 0


def handle(event):
    try:
        raw = sys.stdin.read()
        d = json.loads(raw) if raw.strip() else {}
        return {"pretool": pre_tool, "sessionstart": session_start, "prompt": prompt_submit, "postedit": post_edit}[event](d)
    except Exception as e:  # fail open, but say why on stderr (no payload content)
        print(f"pp-agent hook error: {type(e).__name__}", file=sys.stderr)
        return 0
