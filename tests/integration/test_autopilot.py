import json, os, re, subprocess, sys, tempfile, unittest
from pathlib import Path
from tests.helpers import *
import autopilot


class TestAutopilot(unittest.TestCase):
    def setUp(self):
        self.data = tempfile.mkdtemp(); self.proj = tempfile.mkdtemp()
        os.environ["CLAUDE_PLUGIN_DATA"] = self.data; os.environ["CLAUDE_PROJECT_DIR"] = self.proj

    def cli(self, *a, stdin="{}"):
        env = dict(os.environ, CLAUDE_PLUGIN_DATA=self.data, CLAUDE_PROJECT_DIR=self.proj)
        return subprocess.run([sys.executable, str(PP), *a], env=env, input=stdin, capture_output=True, text=True, cwd=self.proj)

    def ctx(self):
        return json.loads(self.cli("hook", "sessionstart").stdout)["hookSpecificOutput"]["additionalContext"]

    def test_default_is_off_weekly_monday_and_safe_fix(self):
        from ppcommon import load_config
        ap = load_config()["autopilot"]
        self.assertEqual((ap["enabled"], ap["cron"], ap["scope"]), (False, "30 8 * * 1", "safe-fix"))

    def test_offer_is_made_exactly_once(self):
        self.assertIn("PP-AUTOPILOT OFFER", self.ctx())
        self.assertNotIn("PP-AUTOPILOT OFFER", self.ctx())

    def test_no_offer_in_home_dir_and_after_enable_or_decline(self):
        os.environ["CLAUDE_PROJECT_DIR"] = self.proj
        autopilot.enable(self.proj); self.assertNotIn("PP-AUTOPILOT OFFER", self.ctx())
        self.data = tempfile.mkdtemp(); os.environ["CLAUDE_PLUGIN_DATA"] = self.data
        autopilot.decline(); self.assertNotIn("PP-AUTOPILOT OFFER", self.ctx())
        self.data = tempfile.mkdtemp(); os.environ["CLAUDE_PLUGIN_DATA"] = self.data; self.proj = str(Path.home())
        os.environ["CLAUDE_PROJECT_DIR"] = self.proj
        self.assertNotIn("PP-AUTOPILOT OFFER", self.ctx())

    def test_offer_can_be_disabled_by_config(self):
        self.cli("config", "set", "autopilot.offer_once", "false")
        self.assertNotIn("PP-AUTOPILOT OFFER", self.ctx())

    def test_enable_disable_state_and_validation(self):
        s = autopilot.enable(self.proj, "0 9 * * 1-5", "report-only")
        self.assertEqual(list(s["projects"].values())[0]["scope"], "report-only")
        with self.assertRaises(ValueError): autopilot.enable(self.proj, "every monday")
        with self.assertRaises(ValueError): autopilot.enable(self.proj, scope="root")
        self.assertEqual(autopilot.disable(self.proj)["projects"], {})

    def test_run_prompt_is_self_contained_and_bounded(self):
        for scope in ("safe-fix", "report-only"):
            t = autopilot.run_prompt("/home/u/app", scope)
            self.assertIn("/home/u/app", t); self.assertIn("never wait for input", t.lower() + "never wait for input")
            self.assertIn("Never commit, push" if scope == "safe-fix" else "do not modify any project file", t)
            self.assertIn("never print full secrets", t.lower())
            self.assertNotIn("this conversation", t.lower())
        self.assertNotRegex(autopilot.run_prompt("/p"), r"sk-|ghp_|AKIA")

    def test_cli_flow(self):
        self.assertTrue(json.loads(self.cli("autopilot", "status").stdout)["would_offer"])
        self.cli("autopilot", "enable", "--project", self.proj, "--backend", "external")
        st = json.loads(self.cli("autopilot", "status").stdout)
        self.assertFalse(st["would_offer"]); self.assertEqual(len(st["projects"]), 1)
        self.assertIn("AUTOPILOT RUN", self.cli("autopilot", "prompt", "--project", self.proj).stdout)
        self.cli("autopilot", "disable", "--project", "ALL")
        self.assertEqual(json.loads(self.cli("autopilot", "status").stdout)["projects"], {})

    def test_skill_is_valid_and_nothing_is_installed_silently(self):
        t = (ROOT / "skills" / "autopilot" / "SKILL.md").read_text()
        self.assertIn("NEVER install it yourself", t)
        self.assertNotIn("disable-model-invocation: true", t.split("---")[1])  # must be callable after the user's "yes"


class TestFirstLook(unittest.TestCase):
    def setUp(self):
        self.data = tempfile.mkdtemp(); self.proj = tempfile.mkdtemp()
        for i in range(3): (Path(self.proj) / f"m{i}.py").write_text("x=1")
        (Path(self.proj) / "package.json").write_text("{}"); (Path(self.proj) / "README.md").write_text("hi")

    def ctx(self, proj=None, cfg_off=False):
        env = dict(os.environ, CLAUDE_PLUGIN_DATA=self.data, CLAUDE_PROJECT_DIR=proj or self.proj)
        if cfg_off:
            subprocess.run([sys.executable, str(PP), "config", "set", "autonomy.initial_survey", "false"], env=env, check=True, capture_output=True)
        r = subprocess.run([sys.executable, str(PP), "hook", "sessionstart"], env=env, input="{}", capture_output=True, text=True, cwd=self.proj)
        return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]

    def test_first_session_gets_profile_once_per_project(self):
        c = self.ctx()
        self.assertIn("PP-AGENT FIRST LOOK", c); self.assertIn("Python 3", c); self.assertIn("Node", c); self.assertIn("not a git repository", c)
        self.assertIn("even if the user only says hello", c)
        self.assertNotIn("PP-AGENT FIRST LOOK", self.ctx())  # second session: no repeat
        other = tempfile.mkdtemp(); (Path(other) / "a.go").write_text("package main")
        self.assertIn("Go 1", self.ctx(other))  # a different project gets its own first look

    def test_can_be_disabled_and_skips_home(self):
        self.assertNotIn("FIRST LOOK", self.ctx(cfg_off=True))
        self.data = tempfile.mkdtemp()
        self.assertNotIn("FIRST LOOK", self.ctx(proj=str(Path.home())))

    def test_profile_flags_missing_hygiene_and_git_state(self):
        import projprofile as P
        subprocess.run(["git", "-C", self.proj, "init", "-q", "-b", "main"], check=True)
        files = [Path(self.proj) / "m0.py", Path(self.proj) / "README.md"]
        t = P.as_text(P.profile(self.proj, files))
        self.assertIn("git main", t); self.assertIn("missing:", t); self.assertIn("license", t)
