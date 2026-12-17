import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))
sys.path.insert(0, str(Path(__file__).resolve().parent / "validation"))
from ppcommon import load_config, user_config_path, project_config_path, deep_merge, PLUGIN_ROOT
from validate_config import validate

import re
SECRET_RX = re.compile(r"(^|[_.-])(api[_-]?key|key|secret|token|password|passwd|private[_-]?key|credentials?)$", re.I)


def schema():
    return json.loads((PLUGIN_ROOT / "config" / "schema.json").read_text())


def set_value(dotted, raw, scope="user"):
    parts = dotted.split(".")
    if SECRET_RX.search(parts[-1]):
        raise SystemExit("refused: config files are plain text. Store secrets in environment variables / Claude Code userConfig, never here.")
    try:
        val = json.loads(raw)
    except ValueError:
        val = raw
    if parts == ["mode"] and isinstance(val, str):
        val = val.upper().replace(" ", "_")
    path = user_config_path() if scope == "user" else project_config_path()
    cur = json.loads(path.read_text()) if path.exists() else {}
    node = cur
    for p in parts[:-1]:
        node = node.setdefault(p, {})
    node[parts[-1]] = val
    merged = deep_merge(load_config(), cur)  # validate the effective result
    errs = validate(merged, schema())
    if errs:
        raise SystemExit("invalid: " + "; ".join(errs))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(cur, indent=2) + "\n")
    return str(path)


def get_value(dotted=None):
    cfg = load_config()
    for p in (dotted.split(".") if dotted else []):
        cfg = cfg[p]
    return cfg


def check():
    return validate(load_config(), schema())
