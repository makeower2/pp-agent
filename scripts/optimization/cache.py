"""Result cache + changed-file detection. Keys are caller-chosen strings; stored under the per-project state dir
(outside the repo). Entries expire by TTL class from config (web/analysis/research)."""
import hashlib, itertools, json, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from ppcommon import project_state_dir, load_config, iter_files, project_dir


def _p(name):
    return project_state_dir() / name


def _load(name):
    try:
        return json.loads(_p(name).read_text())
    except Exception:
        return {}


def _key(k):
    return hashlib.sha256(k.encode()).hexdigest()[:24]


def put(key, value, kind="analysis"):
    cfg = load_config()["cache"]
    if not cfg["enabled"]:
        return False
    db = _load("cache.json")
    db[_key(key)] = dict(key=key, kind=kind, ts=time.time(), value=value)
    if len(db) > cfg["max_entries"]:
        for k, _ in sorted(db.items(), key=lambda kv: kv[1]["ts"])[: len(db) - cfg["max_entries"]]:
            del db[k]
    _p("cache.json").write_text(json.dumps(db))
    return True


def get(key, kind="analysis"):
    cfg = load_config()["cache"]
    if not cfg["enabled"]:
        return None
    e = _load("cache.json").get(_key(key))
    if not e:
        return None
    ttl = cfg["ttl_hours"].get(e.get("kind", kind), 24) * 3600
    if time.time() - e["ts"] > ttl:
        return None
    return dict(value=e["value"], age_h=round((time.time() - e["ts"]) / 3600, 2), kind=e["kind"])


def clear():
    p = _p("cache.json")
    if p.exists():
        p.unlink()


def file_hash(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def project_files(root, cap=None):
    """Project files: `git ls-files` (tracked + untracked, honours .gitignore) in git repos, else a capped walk.
    Returns None if the project has more than `cap` files (caller skips instead of scanning huge trees)."""
    root = Path(root)
    try:
        r = subprocess.run(["git", "-C", str(root), "ls-files", "-co", "--exclude-standard", "-z"], capture_output=True, timeout=15)
        if r.returncode == 0:
            names = [n for n in r.stdout.decode("utf-8", "replace").split("\0") if n]
            if cap is not None and len(names) > cap:
                return None
            return [root / n for n in names if (root / n).is_file() and not (root / n).is_symlink()]
    except Exception:
        pass
    files = list(itertools.islice(iter_files(root), (cap or 10**9) + 1))
    return None if cap is not None and len(files) > cap else files


def changed_files(scope="default", root=None, commit=True, files=None):
    """Files new/modified since the last recorded run for `scope`. commit=False peeks without updating."""
    root = Path(root or project_dir()).resolve()
    snap = _load("snapshots.json")
    prev = snap.get(scope, {})
    cur = {}
    for p in (files if files is not None else iter_files(root)):
        try:
            st = p.stat()
        except OSError:
            continue
        rel = p.relative_to(root).as_posix()
        old = prev.get(rel)
        if old and old["m"] == st.st_mtime and old["s"] == st.st_size:
            cur[rel] = old
        else:
            cur[rel] = dict(m=st.st_mtime, s=st.st_size, h=file_hash(p))
    changed = [r for r, v in cur.items() if r not in prev or prev[r]["h"] != v["h"]]
    removed = [r for r in prev if r not in cur]
    if commit:
        snap[scope] = cur
        _p("snapshots.json").write_text(json.dumps(snap))
    return dict(first_run=not prev, changed=sorted(changed), removed=sorted(removed), total=len(cur))
