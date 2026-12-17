"""Secret detection: working tree, git history (added lines), .gitignore and env hygiene.
Output NEVER contains full secret values (masked)."""
import math, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from ppcommon import iter_files, read_text_safe, mask

# (id, severity, regex)  -- patterns use well-known public prefixes only.
PATTERNS = [
    ("aws-access-key-id", "high", re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("github-token", "critical", re.compile(r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36,}\b")),
    ("github-fine-grained", "critical", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{50,}\b")),
    ("anthropic-api-key", "critical", re.compile(r"\bsk-ant-[A-Za-z0-9_\-]{20,}\b")),
    ("openai-style-key", "critical", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_\-]{32,}\b")),
    ("slack-token", "high", re.compile(r"\bxox[abprs]-[A-Za-z0-9\-]{10,}\b")),
    ("google-api-key", "high", re.compile(r"\bAIza[0-9A-Za-z_\-]{35}\b")),
    ("stripe-live-key", "critical", re.compile(r"\b(sk|rk)_live_[0-9A-Za-z]{16,}\b")),
    ("private-key-block", "critical", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----")),
    ("jwt", "medium", re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\b")),
    ("db-url-with-password", "high", re.compile(r"\b[a-z][a-z0-9+.\-]*://[^\s:/@'\"]+:([^\s@'\"/]{4,})@[^\s'\"]+")),
]
ASSIGN = re.compile(r"""(?ix)\b([A-Za-z0-9_.\-]*(?:api[_-]?key|secret|token|passw(?:or)?d|auth[_-]?key|private[_-]?key|client[_-]?secret)[A-Za-z0-9_.\-]*)\s*[:=]\s*["']?([^\s"'#,;]{8,})""")
PLACEHOLDER = re.compile(r"(?i)(example|placeholder|changeme|your[_-]|<.*>|\$\{|\{\{|xxxx|\*\*\*|dummy|test|fake|sample|redacted|todo|env\.|process\.|os\.environ|getenv)")
SENSITIVE_NAMES = (".env", ".pem", ".key", ".p12", ".pfx", "id_rsa", "id_ed25519", ".npmrc", ".pypirc", "credentials", ".netrc")
ALLOW_MARK = "pp-agent:allow-secret"


def entropy(s):
    if not s:
        return 0.0
    from collections import Counter
    c = Counter(s)
    return -sum(v / len(s) * math.log2(v / len(s)) for v in c.values())


def scan_text(text, path="<text>", line_offset=0):
    findings = []
    for i, line in enumerate(text.splitlines(), 1):
        if ALLOW_MARK in line or len(line) > 2000:
            continue
        hit = False
        for rid, sev, rx in PATTERNS:
            m = rx.search(line)
            if m:
                val = m.group(1) if rid == "db-url-with-password" else m.group(0)
                if PLACEHOLDER.search(val):
                    continue
                findings.append(dict(rule=rid, severity=sev, file=str(path), line=i + line_offset, evidence=mask(val), confidence="high"))
                hit = True
        if hit:
            continue
        m = ASSIGN.search(line)
        if m:
            val = m.group(2)
            if not PLACEHOLDER.search(val) and not PLACEHOLDER.search(m.group(0)) and entropy(val) >= 3.0 and not val.startswith(("http", "/", ".", "{", "[")) and not re.match(r"[\w.]+\(", val):
                findings.append(dict(rule="generic-secret-assignment", severity="medium", file=str(path), line=i + line_offset, evidence=f"{m.group(1)}={mask(val)}", confidence="medium"))
    return findings


def git(root, *args, timeout=60):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, timeout=timeout, errors="replace")


def is_git(root):
    try:
        return git(root, "rev-parse", "--is-inside-work-tree").stdout.strip() == "true"
    except Exception:
        return False


def tracked_files(root):
    r = git(root, "ls-files", "-z")
    return set(r.stdout.split("\0")) if r.returncode == 0 else set()


def scan_tree(root):
    root = Path(root)
    findings = []
    tracked = tracked_files(root) if is_git(root) else None
    for p in iter_files(root):
        rel = p.relative_to(root).as_posix() if root.is_dir() else p.name
        name = p.name.lower()
        sensitive_name = name.startswith(".env") and name not in (".env.example", ".env.sample", ".env.template") or any(name.endswith(s) or name == s for s in (".pem", ".key", ".p12", ".pfx", "id_rsa", "id_ed25519", ".netrc"))
        if sensitive_name and tracked is not None and rel in tracked:
            findings.append(dict(rule="sensitive-file-tracked", severity="high", file=rel, line=0, evidence="file is tracked by git", confidence="high"))
        text = read_text_safe(p)
        if text is None:
            continue
        for f in scan_text(text, rel):
            f["tracked"] = (rel in tracked) if tracked is not None else None
            findings.append(f)
    return findings


def scan_history(root, max_commits=500):
    """Scan lines ADDED in recent commits. Reports commit + file, masked evidence."""
    root = Path(root)
    if not is_git(root):
        return [], "not a git repository"
    r = git(root, "log", f"-n{max_commits}", "-p", "--no-color", "--diff-filter=AM", "-U0", "--format=@@C %h", timeout=180)
    if r.returncode != 0:
        return [], r.stderr.strip()[:200]
    out, commit, fpath, ln = [], "?", "?", 0
    for line in r.stdout.splitlines():
        if line.startswith("@@C "):
            commit = line[4:]
        elif line.startswith("+++ b/"):
            fpath = line[6:]
        elif line.startswith("@@ "):
            m = re.search(r"\+(\d+)", line)
            ln = int(m.group(1)) - 1 if m else 0
        elif line.startswith("+") and not line.startswith("+++"):
            ln += 1
            for f in scan_text(line[1:], fpath):
                f.update(line=ln, commit=commit, in_history=True)
                out.append(f)
    # dedupe
    seen, uniq = set(), []
    for f in out:
        k = (f["rule"], f["file"], f["evidence"])
        if k not in seen:
            seen.add(k)
            uniq.append(f)
    return uniq, None


def check_gitignore(root):
    root = Path(root)
    gi = root / ".gitignore"
    text = gi.read_text(errors="replace") if gi.exists() else ""
    out = []
    for needed, why in ((".env", "env files with secrets"), ("*.pem", "private keys"), ("*.key", "private keys")):
        if needed not in text:
            out.append(dict(rule="gitignore-missing-entry", severity="low", file=".gitignore", line=0, evidence=f"missing '{needed}' ({why})", confidence="high"))
    return out


def run(root=".", history=True, max_commits=500):
    root = Path(root).resolve()
    findings = scan_tree(root) + check_gitignore(root)
    note = None
    if history:
        h, note = scan_history(root, max_commits)
        findings += h
    return findings, note


ADVICE = ("If a finding is a REAL credential: (1) revoke/rotate it at the provider first — removing it from git does not undo exposure; "
          "(2) move it to an env var or secret manager; (3) only then consider history rewrite. "
          "Note: any process that uses a key must be able to read it; PP-Agent cannot protect a key from the process that needs it.")
