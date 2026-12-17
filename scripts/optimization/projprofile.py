"""Zero-token project profile for the first-session survey: what the project is made of, hygiene signals, git state."""
import json, subprocess, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))

LANG = {".py": "Python", ".js": "JavaScript", ".jsx": "JavaScript", ".ts": "TypeScript", ".tsx": "TypeScript", ".dart": "Dart", ".go": "Go", ".rs": "Rust",
        ".java": "Java", ".kt": "Kotlin", ".cs": "C#", ".php": "PHP", ".rb": "Ruby", ".swift": "Swift", ".c": "C", ".cpp": "C++", ".sql": "SQL",
        ".html": "HTML", ".css": "CSS", ".sh": "Shell", ".vue": "Vue", ".md": "Markdown"}
MANIFESTS = {"package.json": "Node", "requirements.txt": "pip", "pyproject.toml": "Python project", "pubspec.yaml": "Flutter/Dart", "go.mod": "Go modules",
             "Cargo.toml": "Cargo", "pom.xml": "Maven", "build.gradle": "Gradle", "composer.json": "Composer", "Gemfile": "Bundler", "Dockerfile": "Docker",
             "docker-compose.yml": "Docker Compose", "wrangler.toml": "Cloudflare Workers", "supabase": "Supabase"}


def _git(root, *a):
    try:
        r = subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, timeout=10)
        return r.stdout.strip() if r.returncode == 0 else None
    except Exception:
        return None


def profile(root, files):
    root = Path(root)
    ext = Counter(LANG[p.suffix.lower()] for p in files if p.suffix.lower() in LANG and p.suffix.lower() != ".md")
    rel = {p.relative_to(root).as_posix() for p in files}
    names = {Path(r).name for r in rel} | {r.split("/")[0] for r in rel}
    manifests = sorted({v for k, v in MANIFESTS.items() if k in names})
    has = lambda *xs: any(any(r.lower().startswith(x) or f"/{x}" in r.lower() for r in rel) for x in xs)
    sig = dict(readme=any(Path(r).name.lower().startswith("readme") for r in rel),
               tests=has("test", "tests", "__tests__", "spec") or any(".test." in r or "_test." in r or ".spec." in r for r in rel),
               ci=has(".github/workflows", ".gitlab-ci"), license=any(Path(r).name.upper().startswith("LICENSE") for r in rel),
               gitignore=".gitignore" in names, lockfile=bool(names & {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "Pipfile.lock", "pubspec.lock", "Cargo.lock", "go.sum"}))
    g = {}
    if _git(root, "rev-parse", "--is-inside-work-tree") == "true":
        branch = _git(root, "rev-parse", "--abbrev-ref", "HEAD") or _git(root, "symbolic-ref", "--short", "HEAD") or "unknown"  # no commits yet -> symbolic-ref
        st = _git(root, "status", "--porcelain") or ""
        g = dict(branch=branch, uncommitted=len([l for l in st.splitlines() if l.strip()]), commits=_git(root, "rev-list", "--count", "HEAD") or "0")
    top = ", ".join(f"{k} {v}" for k, v in ext.most_common(4)) or "no recognised source files"
    missing = [k for k, v in sig.items() if not v]
    return dict(name=root.name, files=len(files), languages=top, stack=manifests, git=g, missing_signals=missing)


def as_text(p):
    g = p["git"]
    gt = f"git {g['branch']}, {g['commits']} commits, {g['uncommitted']} uncommitted" if g else "not a git repository"
    return (f"{p['name']}: {p['files']} files; {p['languages']}; stack: {', '.join(p['stack']) or 'n/a'}; {gt}; "
            f"missing: {', '.join(p['missing_signals']) or 'nothing obvious'}")
