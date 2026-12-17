"""Offline dependency hygiene. Does NOT query vulnerability databases (no network).
For CVE lookups run pip-audit / npm audit / osv-scanner (see docs/security.md)."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from ppcommon import iter_files

def f(rule, sev, file, ev, fix):
    return dict(rule=rule, severity=sev, file=file, line=0, evidence=ev, fix=fix, verification="offline-heuristic")

def check(root):
    root = Path(root).resolve()
    out, names = [], {p.name for p in iter_files(root, 5_000_000)}
    for p in iter_files(root, 5_000_000):
        rel = p.relative_to(root).as_posix()
        if p.name == "package.json":
            try:
                d = json.loads(p.read_text())
            except Exception:
                continue
            for sec in ("dependencies", "devDependencies"):
                for n, v in (d.get(sec) or {}).items():
                    if v in ("*", "latest", ""):
                        out.append(f("unpinned-dependency", "medium", rel, f"{n}@{v}", "Pin a version range and commit a lockfile."))
                    if re.match(r"(git|https?)(\+|:)", str(v)):
                        out.append(f("dependency-from-url", "medium", rel, f"{n} -> URL/git source", "Prefer registry releases or pin a commit hash."))
            for hook in ("preinstall", "install", "postinstall"):
                if hook in (d.get("scripts") or {}):
                    out.append(f("install-script", "low", rel, f"scripts.{hook} present", "Review install scripts; consider --ignore-scripts for untrusted code."))
            if not names & {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "bun.lockb"}:
                out.append(f("no-lockfile", "medium", rel, "no JS lockfile found", "Commit a lockfile for reproducible, auditable installs."))
        elif p.name.startswith("requirements") and p.suffix == ".txt":
            for ln, line in enumerate(p.read_text(errors="replace").splitlines(), 1):
                s = line.strip()
                if not s or s.startswith(("#", "-")):
                    continue
                if "==" not in s and "@" not in s:
                    out.append(f("unpinned-dependency", "low", f"{rel}:{ln}", s.split(";")[0], "Pin with == (ideally with hashes)."))
                if re.match(r"(git\+|https?://)", s):
                    out.append(f("dependency-from-url", "medium", f"{rel}:{ln}", "URL/git source", "Pin a commit hash or use a registry release."))
        elif p.name == "Dockerfile":
            t = p.read_text(errors="replace")
            for m in re.finditer(r"(?im)^FROM\s+(\S+)", t):
                img = m.group(1)
                if img.endswith(":latest") or (":" not in img and "@" not in img and img.lower() != "scratch"):
                    out.append(f("floating-image-tag", "low", rel, img, "Pin an image tag or digest."))
            if not re.search(r"(?im)^USER\s+(?!root)", t):
                out.append(f("container-runs-as-root", "medium", rel, "no non-root USER", "Add a non-root USER."))
    return out
