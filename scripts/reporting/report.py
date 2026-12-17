"""Render findings -> Markdown grouped by severity. Redaction is the scanners' job; this re-masks defensively."""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from ppcommon import iso

ORDER = ["critical", "high", "medium", "low", "informational"]
LEAK = re.compile(r"\b(sk-ant-[A-Za-z0-9_\-]{8,}|ghp_[A-Za-z0-9]{8,}|AKIA[0-9A-Z]{12,}|sk-[A-Za-z0-9]{20,})")

def redact(s):
    return LEAK.sub(lambda m: m.group(0)[:4] + "…[redacted]", str(s))

def render(findings, title="PP-Agent report", meta=None):
    meta = meta or {}
    by = {k: [] for k in ORDER}
    for f in findings:
        by.setdefault(f.get("severity", "informational").lower(), []).append(f)
    lines = [f"# {title}", "", f"_Generated: {iso()}_", ""]
    for k, v in meta.items():
        lines.append(f"- **{k}**: {v}")
    lines += ["", "## Summary", "", "| Severity | Count |", "|---|---|"]
    lines += [f"| {k.capitalize()} | {len(by.get(k, []))} |" for k in ORDER]
    for k in ORDER:
        if not by.get(k):
            continue
        lines += ["", f"## {k.capitalize()}", ""]
        for i, f in enumerate(by[k], 1):
            loc = f"{f.get('file','?')}:{f.get('line',0)}" if f.get("line") else f.get("file", "?")
            lines += [f"### {k[0].upper()}{i}. {f.get('rule','finding')}",
                      f"- **Description**: {redact(f.get('description') or f.get('rule'))}",
                      f"- **Location**: `{loc}`" + (f" (commit {f['commit']})" if f.get("commit") else ""),
                      f"- **Evidence**: `{redact(f.get('evidence',''))}`",
                      f"- **Impact**: {redact(f.get('impact','Depends on context; verify exploitability.'))}",
                      f"- **Recommended fix**: {redact(f.get('fix','See docs/security.md'))}",
                      f"- **Verification status**: {f.get('verification', f.get('confidence','unverified'))}", ""]
    return "\n".join(lines) + "\n"
