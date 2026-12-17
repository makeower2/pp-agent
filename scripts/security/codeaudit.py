"""Lightweight static audit (regex heuristics). Produces *candidates* needing verification, not proof."""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from ppcommon import iter_files, read_text_safe

EXT = {".py", ".js", ".jsx", ".ts", ".tsx", ".php", ".rb", ".java", ".go", ".cs", ".sh", ".yml", ".yaml", ".html", ".vue", ".rs", ".sql", ".tf"}
R = lambda p: re.compile(p)
RULES = [
    ("sql-injection", "high", "SQL built by string concat/format/interpolation with variables", R(r"""(?i)\b(select\b[^;\n"']{0,120}\bfrom\b|insert\s+into\b|update\s+[\w.`"]+\s+set\b|delete\s+from\b)[^\n]{0,160}?(["'`]\s*\+\s*[\w(]|\$\{|\{[\w.\[\]'"]+\}|["']\s*%\s*[\w(]|\.format\()""")),
    ("command-injection", "high", "Shell command with shell=True / os.system / exec on dynamic input", R(r"""shell\s*=\s*True|os\.system\(|child_process\.exec\(|\beval\(\s*[a-zA-Z_]|subprocess\.getoutput""")),
    ("code-eval", "high", "Dynamic code evaluation", R(r"""(?<![.\w])(eval|exec)\(\s*[^)'"\s/]|new Function\(|pickle\.loads?\(|yaml\.load\((?!.*Loader=)""")),
    ("xss-sink", "medium", "Unescaped HTML sink", R(r"""innerHTML\s*=|dangerouslySetInnerHTML|document\.write\(|v-html=|\|\s*safe\b|mark_safe\(""")),
    ("ssrf-candidate", "medium", "Server-side fetch of possibly user-controlled URL", R(r"""(requests\.(get|post)|urlopen|fetch|axios\.(get|post)|http\.Get)\(\s*(request|req|params|input|user|url)\b""")),
    ("weak-crypto", "medium", "Weak hash/cipher", R(r"""(?i)\b(md5|sha1)\s*\(|hashlib\.(md5|sha1)\(|createHash\(['"](md5|sha1)['"]\)|(?-i:\bDES\b|\bECB\b)""")),
    ("tls-verify-off", "high", "TLS verification disabled", R(r"""verify\s*=\s*False|rejectUnauthorized\s*:\s*false|InsecureSkipVerify\s*:\s*true|NODE_TLS_REJECT_UNAUTHORIZED\s*=\s*['"]?0|curl\s[^\n]*\s-k\b""")),
    ("insecure-random", "low", "Non-cryptographic RNG (check if used for tokens/ids)", R(r"""Math\.random\(\)|\brandom\.(random|randint|choice)\(""")),
    ("csrf-disabled", "medium", "CSRF protection disabled", R(r"""csrf_exempt|csrf\(\)\.disable|WTF_CSRF_ENABLED\s*=\s*False""")),
    ("cors-wildcard", "medium", "Permissive CORS", R(r"""Access-Control-Allow-Origin['"]?\s*[:,]\s*['"]?\*|origin\s*:\s*['"]\*['"]|allow_origins\s*=\s*\[\s*['"]\*""")),
    ("debug-enabled", "low", "Debug mode enabled", R(r"""\bDEBUG\s*=\s*True|app\.run\([^)]*debug\s*=\s*True""")),
    ("hardcoded-bind-all", "low", "Binds to all interfaces", R(r"""host\s*=\s*['"]0\.0\.0\.0['"]|listen\(\s*['"]?0\.0\.0\.0""")),
    ("path-traversal", "medium", "File path from request input", R(r"""open\(\s*(request|req|params|input)\b|send_file\(\s*(request|req)\b|path\.join\([^)]*(req|request)\.""")),
    ("jwt-none-or-no-verify", "high", "JWT decoded without verification", R(r"""verify_signature['"]?\s*:\s*False|algorithms\s*=\s*\[\s*['"]none['"]|jwt\.decode\([^)]*verify\s*=\s*False""")),
    ("gh-actions-injection", "high", "GitHub Actions: untrusted input in run:", R(r"""\$\{\{\s*github\.(event\.(issue|pull_request|comment|head_commit)\.[a-z_.]*(title|body|message|ref)|head_ref)""")),
    ("curl-pipe-shell", "medium", "Pipes remote script to shell", R(r"""(curl|wget)[^\n|]*\|\s*(sudo\s+)?(ba)?sh\b""")),
]
FIX = {
    "sql-injection": "Use parameterized queries / ORM bindings.",
    "command-injection": "Pass argv lists without a shell; validate input against an allowlist.",
    "code-eval": "Remove dynamic evaluation; use safe parsers (json, yaml.safe_load).",
    "xss-sink": "Use auto-escaping templates / textContent; sanitize with a vetted library.",
    "ssrf-candidate": "Allowlist hosts, block private/link-local ranges, disable redirects.",
    "weak-crypto": "Use SHA-256+/bcrypt/argon2 for passwords, AES-GCM for encryption.",
    "tls-verify-off": "Enable verification; pin or trust a proper CA instead.",
    "insecure-random": "Use secrets / crypto.randomBytes for security-relevant values.",
    "csrf-disabled": "Enable CSRF tokens or SameSite cookies for state-changing requests.",
    "cors-wildcard": "Restrict to explicit origins; never combine * with credentials.",
    "debug-enabled": "Disable in production via environment configuration.",
    "hardcoded-bind-all": "Bind to 127.0.0.1 unless exposure is intended and firewalled.",
    "path-traversal": "Resolve and verify the path stays inside an allowed base directory.",
    "jwt-none-or-no-verify": "Always verify signature and pin algorithms.",
    "gh-actions-injection": "Pass untrusted values via env: and quote them; never interpolate into run:.",
    "curl-pipe-shell": "Download, verify checksum/signature, then execute.",
}


def audit(root, only=None):
    root = Path(root).resolve()
    out = []
    files = only if only is not None else iter_files(root)
    for p in files:
        p = Path(p)
        if p.suffix.lower() not in EXT and p.name not in ("Dockerfile",):
            continue
        text = read_text_safe(p)
        if text is None:
            continue
        rel = p.relative_to(root).as_posix() if root in p.resolve().parents else str(p)
        for i, line in enumerate(text.splitlines(), 1):
            if len(line) > 600 or "pp-agent:allow" in line:
                continue
            for rid, sev, desc, rx in RULES:
                if rx.search(line):
                    out.append(dict(rule=rid, severity=sev, file=rel, line=i, description=desc,
                                    evidence=line.strip()[:160], fix=FIX[rid], verification="unverified-heuristic"))
    return out
