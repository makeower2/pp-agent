import os, subprocess, sys, tempfile, json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
PP = ROOT / "scripts" / "pp.py"
for sub in ("lib", "security", "optimization", "reporting", "web", "vouchers", "automation", "validation", "."):
    sys.path.insert(0, str(ROOT / "scripts" / sub))

# harmless fake credentials assembled at runtime so this repo never contains scannable literals
FAKE_GH = "gh" + "p_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q7r8"
FAKE_AWS = "AK" + "IA" + "ZXCVBNMASDFGHJKL"
FAKE_ANTHROPIC = "sk-" + "ant-" + "api03-Zx9Qw8Er7Ty6Ui5Op4As3Df2Gh1Jk0"


def run_cli(*args, env=None, cwd=None, input=None):
    e = dict(os.environ, CLAUDE_PLUGIN_DATA=env["data"] if env else tempfile.mkdtemp(), **({k: v for k, v in (env or {}).items() if k != "data"}))
    return subprocess.run([sys.executable, str(PP), *args], capture_output=True, text=True, env=e, cwd=cwd, input=input, timeout=120)
