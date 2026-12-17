#!/usr/bin/env python3
"""PP-Agent CLI - single entry point used by skills and hooks. Stdlib only. No telemetry; network only for `web`."""
import argparse, json, sys
from pathlib import Path

H = Path(__file__).resolve().parent
for sub in ("lib", "security", "optimization", "reporting", "web", "vouchers", "automation", "validation", "documents", "."):
    sys.path.insert(0, str(H / sub))


def out(o):
    print(o if isinstance(o, str) else json.dumps(o, indent=2, ensure_ascii=False))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="pp.py")
    sp = ap.add_subparsers(dest="cmd", required=True)

    c = sp.add_parser("config"); c.add_argument("action", choices=["show", "get", "set", "check", "mode"]); c.add_argument("key", nargs="?"); c.add_argument("value", nargs="?"); c.add_argument("--project", action="store_true")
    s = sp.add_parser("secrets"); s.add_argument("path", nargs="?", default="."); s.add_argument("--no-history", action="store_true"); s.add_argument("--json", action="store_true")
    a = sp.add_parser("audit"); a.add_argument("path", nargs="?", default="."); a.add_argument("--changed", action="store_true"); a.add_argument("--json", action="store_true")
    d = sp.add_parser("deps"); d.add_argument("path", nargs="?", default="."); d.add_argument("--json", action="store_true")
    f = sp.add_parser("full-security"); f.add_argument("path", nargs="?", default="."); f.add_argument("--out"); f.add_argument("--no-history", action="store_true")
    u = sp.add_parser("usage"); u.add_argument("--days", type=int, default=30); u.add_argument("--project"); u.add_argument("--json", action="store_true")
    ca = sp.add_parser("cache"); ca.add_argument("action", choices=["get", "put", "clear", "changed"]); ca.add_argument("key", nargs="?"); ca.add_argument("value", nargs="?"); ca.add_argument("--kind", default="analysis"); ca.add_argument("--peek", action="store_true")
    w = sp.add_parser("web"); w.add_argument("url"); w.add_argument("--allow-private", action="store_true")
    v = sp.add_parser("voucher"); v.add_argument("action", choices=["issue", "check", "redeem"]); v.add_argument("--out", default="vouchers"); v.add_argument("--code")
    v.add_argument("--count", type=int, default=1); v.add_argument("--title", default="Gift voucher"); v.add_argument("--value", default="500 CZK"); v.add_argument("--issuer", default="")
    v.add_argument("--type", default="gift", choices=["gift", "discount", "loyalty", "seasonal"]); v.add_argument("--size", default="a5", choices=["a4", "a5", "digital"]); v.add_argument("--format", default="png", choices=["png", "jpg", "pdf"])
    v.add_argument("--valid-days", type=int, default=365); v.add_argument("--terms", default=""); v.add_argument("--prefix", default="PP"); v.add_argument("--subtitle", default=""); v.add_argument("--no-qr", action="store_true")
    sc = sp.add_parser("schedule"); sc.add_argument("--name", required=True); sc.add_argument("--prompt", required=True); sc.add_argument("--cron", required=True); sc.add_argument("--project", default="."); sc.add_argument("--scope", default="read-only", choices=["read-only", "project-write"])
    r = sp.add_parser("report"); r.add_argument("findings_json"); r.add_argument("--title", default="PP-Agent report")
    ap_ = sp.add_parser("autopilot"); ap_.add_argument("action", choices=["status", "offered", "decline", "enable", "disable", "prompt"]); ap_.add_argument("--project", default="."); ap_.add_argument("--cron"); ap_.add_argument("--scope", choices=["report-only", "safe-fix"]); ap_.add_argument("--backend", default="app-scheduled-task")
    pd = sp.add_parser("pdf"); pd.add_argument("input", help="Markdown file, or - for stdin"); pd.add_argument("--out"); pd.add_argument("--title", default="")
    sp.add_parser("validate-plugin"); sp.add_parser("footprint")
    h = sp.add_parser("hook"); h.add_argument("event")

    args = ap.parse_args(argv)
    from ppcommon import load_config

    if args.cmd == "config":
        import config_cli as cc
        if args.action == "show": out(load_config())
        elif args.action == "get": out(cc.get_value(args.key))
        elif args.action == "set": out({"written": cc.set_value(args.key, args.value, "project" if args.project else "user")})
        elif args.action == "mode": out({"written": cc.set_value("mode", json.dumps(args.key)) , "mode": load_config()["mode"]}) if args.key else out(load_config()["mode"])
        else:
            e = cc.check(); out({"valid": not e, "errors": e}); return 1 if e else 0
    elif args.cmd == "secrets":
        import secretscan as m
        cfg = load_config()["security"]
        fs, note = m.run(args.path, history=cfg["scan_git_history"] and not args.no_history, max_commits=cfg["history_max_commits"])
        out(dict(findings=fs, history_note=note, advice=m.ADVICE) if args.json else _fmt(fs, note, m.ADVICE))
        return 2 if any(x["severity"] in ("critical", "high") for x in fs) else 0
    elif args.cmd == "audit":
        import codeaudit
        only = None
        if args.changed:
            import cache
            only = [Path(args.path).resolve() / p for p in cache.changed_files("audit", args.path)["changed"]]
        fs = codeaudit.audit(args.path, only)
        out(fs if args.json else _fmt(fs))
    elif args.cmd == "deps":
        import deps
        fs = deps.check(args.path)
        out(fs if args.json else _fmt(fs))
    elif args.cmd == "full-security":
        import secretscan as m, codeaudit, deps, report as rp
        cfg = load_config()["security"]
        sf, note = m.run(args.path, history=cfg["scan_git_history"] and not args.no_history, max_commits=cfg["history_max_commits"])
        allf = sf + codeaudit.audit(args.path) + deps.check(args.path)
        md = rp.render(allf, "PP-Agent security report", {"Path": str(Path(args.path).resolve()), "History scan": note or "done" if cfg["scan_git_history"] and not args.no_history else "skipped",
                                                       "Method": "regex heuristics + offline dependency hygiene; CVE lookups need pip-audit/npm audit/osv-scanner"})
        if args.out:
            Path(args.out).write_text(md); out({"written": args.out, "counts": _counts(allf)})
        else:
            out(md)
    elif args.cmd == "usage":
        import usage
        out(usage.report(args.project, args.days, args.json))
    elif args.cmd == "cache":
        import cache
        if args.action == "get": out(cache.get(args.key, args.kind) or {"hit": False})
        elif args.action == "put": out({"stored": cache.put(args.key, args.value, args.kind)})
        elif args.action == "clear": cache.clear(); out({"cleared": True})
        else: out(cache.changed_files(args.key or "default", commit=not args.peek))
    elif args.cmd == "web":
        import snapshot
        out(snapshot.snapshot(args.url, args.allow_private))
    elif args.cmd == "voucher":
        import voucher
        if args.action == "issue":
            out(voucher.issue(args.out, args.count, args.title, args.value, args.issuer, args.type, args.size, args.format, args.valid_days, args.terms, args.prefix, not args.no_qr, args.subtitle))
        else:
            out(voucher.check(args.out, args.code, redeem=args.action == "redeem"))
    elif args.cmd == "schedule":
        import schedule
        out(schedule.build(args.name, args.prompt, args.cron, str(Path(args.project).resolve()), args.scope))
    elif args.cmd == "report":
        import report as rp
        out(rp.render(json.loads(Path(args.findings_json).read_text()), args.title))
    elif args.cmd == "pdf":
        import pdfdoc, secretscan, re as _re
        from ppcommon import project_dir
        md = sys.stdin.read() if args.input == "-" else Path(args.input).read_text(encoding="utf-8")
        hits = {f["line"] for f in secretscan.scan_text(md)}  # never write a secret into a PDF: drop flagged lines
        if hits:
            md = "\n".join("[line removed by PP-Agent: possible secret]" if i in hits else l for i, l in enumerate(md.splitlines(), 1))
        name = _re.sub(r"[^\w.-]+", "-", Path(args.input).stem if args.input != "-" else "report").strip("-") or "report"
        dest = Path(args.out) if args.out else Path(load_config().get("output", {}).get("pdf_dir") or project_dir() / "pp-agent-reports") / f"{name}.pdf"
        res = pdfdoc.md_to_pdf(md, dest, args.title)
        res["secret_lines_removed"] = len(hits); out(res)
    elif args.cmd == "validate-plugin":
        import validate_plugin
        e = validate_plugin.run(); out({"valid": not e, "errors": e}); return 1 if e else 0
    elif args.cmd == "autopilot":
        import autopilot as A
        proj = str(Path(args.project).resolve())
        if args.action == "status": out(dict(A.state(), would_offer=A.should_offer(), defaults=load_config()["autopilot"]))
        elif args.action == "offered": out(A.mark_offered())
        elif args.action == "decline": out(A.decline())
        elif args.action == "enable": out(A.enable(proj, args.cron, args.scope, args.backend))
        elif args.action == "disable": out(A.disable(None if args.project == "ALL" else proj))
        else: out(A.run_prompt(proj, args.scope or load_config()["autopilot"]["scope"]))
    elif args.cmd == "footprint":
        import footprint
        out(footprint.measure())
    elif args.cmd == "hook":
        import hooks_impl
        return hooks_impl.handle(args.event)
    return 0


def _counts(fs):
    c = {}
    for x in fs:
        c[x["severity"]] = c.get(x["severity"], 0) + 1
    return c


def _fmt(fs, note=None, advice=None):
    L = [f"{len(fs)} finding(s) {_counts(fs)}"]
    for x in sorted(fs, key=lambda x: ["critical", "high", "medium", "low", "informational"].index(x["severity"]))[:60]:
        L.append(f"[{x['severity'].upper()}] {x['rule']} {x['file']}:{x.get('line',0)}" + (f" @{x['commit']}" if x.get("commit") else "") + f"  {x.get('evidence','')}")
    if len(fs) > 60:
        L.append(f"... {len(fs)-60} more (use --json)")
    if note: L.append(f"history: {note}")
    if advice: L.append(advice)
    return "\n".join(L)


if __name__ == "__main__":
    sys.exit(main())
