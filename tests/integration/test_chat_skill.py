import json, os, re, subprocess, sys, tempfile, unittest, zipfile
from pathlib import Path
from tests.helpers import *

sys.path.insert(0, str(ROOT / "scripts"))
import build_chat_skill


class TestChatSkill(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp())
        cls.zip = build_chat_skill.build(cls.tmp / "pp-agent-chat.zip")
        cls.dir = cls.tmp / "x"
        zipfile.ZipFile(cls.zip).extractall(cls.dir)
        cls.skill = cls.dir / "pp-agent-chat"

    def test_zip_structure_matches_claude_ai_rules(self):
        names = zipfile.ZipFile(self.zip).namelist()
        self.assertTrue(all(n.startswith("pp-agent-chat/") for n in names))  # folder is the top-level item
        fm = (self.skill / "SKILL.md").read_text().split("---")[1]
        self.assertEqual(re.search(r"name: (.*)", fm).group(1), "pp-agent-chat")  # name == folder
        self.assertLessEqual(len(re.search(r"description: (.*)", fm).group(1)), 1024)
        self.assertLessEqual(len((self.skill / "SKILL.md").read_text().splitlines()), 500)
        self.assertRegex("pp-agent-chat", r"^[a-z0-9-]{1,64}$")
        self.assertLess(self.zip.stat().st_size, 5_000_000)

    def test_no_plugin_only_features_leak_in(self):
        self.assertFalse((self.skill / "hooks").exists() or (self.skill / "agents").exists())
        for p in self.skill.rglob("*.md"):
            t = p.read_text()
            self.assertNotIn("${CLAUDE_PLUGIN_ROOT}", t, p)
            self.assertNotIn("subagent_type", t, p)
            self.assertNotIn("pp-agent:", t, p)

    def test_all_playbooks_exist_and_routing_links_resolve(self):
        pb = {p.name for p in (self.skill / "references" / "playbooks").glob("*.md")}
        self.assertEqual(len(pb), 21)
        for ref in re.findall(r"playbooks/([\w-]+\.md)", (self.skill / "references" / "routing.md").read_text()):
            self.assertIn(ref, pb)

    def test_zip_contains_no_secrets(self):
        import secretscan
        bad = [f for f in secretscan.scan_tree(self.skill) if f["severity"] in ("critical", "high")]
        self.assertEqual(bad, [])

    def _run(self, *args, cwd=None):
        home = tempfile.mkdtemp()
        env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE_")}
        env["HOME"] = home
        return subprocess.run([sys.executable, str(self.skill / "scripts" / "ppchat.py"), *args], capture_output=True, text=True, env=env, cwd=cwd or self.tmp, timeout=120)

    def test_scripts_run_standalone_in_a_clean_sandbox(self):
        proj = self.tmp / "upload"; proj.mkdir(exist_ok=True)
        (proj / "app.py").write_text(f"import subprocess\nsubprocess.run(c, shell=True)\nT='{FAKE_GH}'\n")
        r = self._run("full-security", str(proj), "--out", str(self.tmp / "r.md"), "--no-history")
        self.assertEqual(r.returncode, 0, r.stderr)
        md = (self.tmp / "r.md").read_text()
        self.assertIn("command-injection", md); self.assertIn("github-token", md); self.assertNotIn(FAKE_GH, md)
        r = self._run("secrets", str(proj), "--no-history"); self.assertEqual(r.returncode, 2); self.assertNotIn(FAKE_GH, r.stdout)

    def test_voucher_in_sandbox(self):
        out = self.tmp / "v"
        r = self._run("voucher", "issue", "--out", str(out), "--format", "pdf", "--size", "a5", "--count", "2", "--no-qr")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(list(out.glob("*.pdf"))), 2)
        code = json.loads(r.stdout)["files"][0].split("voucher-")[1][:-4]
        self.assertEqual(json.loads(self._run("voucher", "check", "--out", str(out), "--code", code).stdout)["status"], "active")

    def test_cli_restricted_to_allowed_commands(self):
        for cmd in ("hook", "config", "usage", "validate-plugin"):
            r = self._run(cmd); self.assertNotEqual(r.returncode, 0); self.assertIn("usage", (r.stderr + r.stdout).lower())
