"""Shared helpers for PP-Agent scripts. Python stdlib only, no network."""
import copy, hashlib, json, os, re, sys, time
from pathlib import Path

PLUGIN_ROOT = Path(os.environ.get("CLAUDE_PLUGIN_ROOT") or Path(__file__).resolve().parents[2])


def data_dir() -> Path:
    """Persistent per-user state dir (survives plugin updates)."""
    d = os.environ.get("CLAUDE_PLUGIN_DATA")
    if d:
        p = Path(d)
    else:  # Bash-tool runs lack the variable: reuse the folder Claude Code created for hooks, if present
        base = Path.home() / ".claude" / "plugins" / "data"
        found = sorted(base.glob("pp-agent*"), key=lambda x: (x.name != "pp-agent-pp-agent", x.name)) if base.exists() else []
        p = found[0] if found else base / "pp-agent"
    p.mkdir(parents=True, exist_ok=True)
    return p


def project_dir() -> Path:
    return Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())


def project_state_dir(create=True) -> Path:
    """Per-project state: kept in the user data dir (keyed by project path hash),
    NOT inside the repo, so nothing leaks into commits."""
    h = hashlib.sha256(str(project_dir().resolve()).encode()).hexdigest()[:12]
    p = data_dir() / "projects" / f"{project_dir().name}-{h}"
    if create:
        p.mkdir(parents=True, exist_ok=True)
    return p


def deep_merge(a, b):
    out = copy.deepcopy(a)
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def _load(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {}


def user_config_path() -> Path:
    return data_dir() / "config.json"


def project_config_path() -> Path:
    return project_dir() / ".pp-agent" / "config.json"


def load_config() -> dict:
    """default < user < project (project file may be committed; must hold no secrets)."""
    cfg = _load(PLUGIN_ROOT / "config" / "default.json")
    cfg = deep_merge(cfg, _load(user_config_path()))
    cfg = deep_merge(cfg, _load(project_config_path()))
    return cfg


def now() -> float:
    return time.time()


def iso(ts=None) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ts if ts is not None else time.time()))


def mask(secret: str) -> str:
    """Never reveal a secret: keep at most 4 leading chars + length."""
    s = str(secret)
    if len(s) <= 8:
        return "*" * len(s)
    return f"{s[:4]}…[{len(s)} chars]"


def eprint(*a):
    print(*a, file=sys.stderr)


def read_text_safe(path: Path, limit=1_000_000):
    try:
        with open(path, "rb") as f:
            raw = f.read(limit)
    except OSError:
        return None
    if b"\x00" in raw[:4096]:
        return None  # binary
    return raw.decode("utf-8", errors="replace")


SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".next", "target", ".tox", ".mypy_cache", ".idea", ".pp-agent-cache"}


def iter_files(root: Path, max_size=1_000_000):
    root = Path(root)
    if root.is_file():
        yield root
        return
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in fns:
            p = Path(dp) / fn
            try:
                if p.is_symlink() or p.stat().st_size > max_size:
                    continue
            except OSError:
                continue
            yield p
