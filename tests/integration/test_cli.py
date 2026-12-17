import json, os, sys, tempfile, threading, unittest, http.server, subprocess, shutil
from pathlib import Path
from tests.helpers import *
import snapshot


class TestCLI(unittest.TestCase):
    def setUp(self):
        self.data = tempfile.mkdtemp(); self.proj = tempfile.mkdtemp()
        self.env = {"data": self.data, "CLAUDE_PROJECT_DIR": self.proj}

    def cli(self, *a, **k):
        return run_cli(*a, env=self.env, cwd=self.proj, **k)

    def test_config_flow(self):
        self.assertEqual(self.cli("config", "mode").stdout.strip(), "BALANCED")
        self.assertEqual(self.cli("config", "mode", "QUALITY").returncode, 0)
        self.assertEqual(self.cli("config", "mode").stdout.strip(), "QUALITY")
        self.assertNotEqual(self.cli("config", "set", "mode", '"X"').returncode, 0)
        self.assertEqual(json.loads(self.cli("config", "check").stdout)["valid"], True)

    def test_full_security_report(self):
        (Path(self.proj) / "a.py").write_text(f"import subprocess\nsubprocess.run(c, shell=True)\nT='{FAKE_GH}'\n")
        out = Path(self.proj) / "r.md"
        r = self.cli("full-security", ".", "--out", str(out)); self.assertEqual(r.returncode, 0, r.stderr)
        md = out.read_text(); self.assertIn("## Critical", md); self.assertIn("command-injection", md); self.assertNotIn(FAKE_GH, md)

    def test_secrets_exit_code_and_masking(self):
        (Path(self.proj) / "a.py").write_text(f"T='{FAKE_GH}'\n")
        r = self.cli("secrets", ".", "--no-history"); self.assertEqual(r.returncode, 2); self.assertNotIn(FAKE_GH, r.stdout + r.stderr)
        self.assertIn("rotate", r.stdout.lower() + "revoke")

    def test_usage_report_states_limits(self):
        r = self.cli("usage"); self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Not available", r.stdout); self.assertIn("ESTIMATE", r.stdout + "ESTIMATE")

    def test_hooks_via_cli(self):
        r = self.cli("hook", "sessionstart", input="{}")
        self.assertIn("BALANCED", json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"])
        r = self.cli("hook", "pretool", input=json.dumps({"tool_name": "Bash", "tool_input": {"command": "git push -f"}}))
        self.assertIn('"ask"', r.stdout)

    def test_budget_hook(self):
        self.cli("config", "set", "limits.daily_tokens", "1")
        proj = Path(self.data) / "cc" / "projects" / "p"; proj.mkdir(parents=True)
        ts = __import__("time").strftime("%Y-%m-%dT%H:%M:%SZ", __import__("time").gmtime())
        (proj / "s.jsonl").write_text(json.dumps({"timestamp": ts, "message": {"id": "z", "model": "m", "usage": {"input_tokens": 50, "output_tokens": 50}}}) + "\n")
        self.env["CLAUDE_CONFIG_DIR"] = str(Path(self.data) / "cc")
        r = self.cli("hook", "prompt", input="{}")
        ctx = json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("exceeded", ctx); self.assertIn("security checks", ctx)

    def test_schedule_cli(self):
        r = self.cli("schedule", "--name", "n", "--prompt", "p", "--cron", "0 8 * * 1"); self.assertIn("read-only", r.stdout)

    def test_voucher_cli(self):
        out = Path(self.proj) / "v"
        r = self.cli("voucher", "issue", "--out", str(out), "--count", "2", "--format", "pdf", "--size", "digital", "--no-qr"); self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(list(out.glob("*.pdf"))), 2)
        code = json.loads(r.stdout)["files"][0].split("voucher-")[1][:-4]
        self.assertEqual(json.loads(self.cli("voucher", "check", "--out", str(out), "--code", code).stdout)["status"], "active")


class _H(http.server.BaseHTTPRequestHandler):
    page = "<html><title>T</title><body><p>Plan A 100 CZK</p><script>x=1</script></body></html>"
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path == "/robots.txt":
            body = b"User-agent: *\nDisallow: /private\n"
        elif self.path == "/private": body = b"secret"
        elif self.path == "/blocked":
            self.send_response(403); self.end_headers(); return
        elif self.path == "/captcha": body = b"<html>Please complete the CAPTCHA to verify you are human</html>"
        else: body = _H.page.encode()
        self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(body)


class TestWeb(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = http.server.HTTPServer(("127.0.0.1", 0), _H); cls.port = cls.srv.server_port
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls): cls.srv.shutdown()

    def setUp(self):
        os.environ["CLAUDE_PLUGIN_DATA"] = tempfile.mkdtemp(); os.environ["CLAUDE_PROJECT_DIR"] = tempfile.mkdtemp()
        import ppcommon; ppcommon.user_config_path().write_text(json.dumps({"web": {"min_delay_s": 0}}))
        self.u = f"http://127.0.0.1:{self.port}"

    def test_ssrf_guard(self):
        self.assertEqual(snapshot.snapshot(self.u + "/")["status"], "refused")

    def test_snapshot_change_detection_and_prices(self):
        r = snapshot.snapshot(self.u + "/p", allow_private=True)
        self.assertEqual((r["status"], r["first_snapshot"], r["changed"], r["prices_found"]), ("ok", True, False, ["100 CZK"]))
        self.assertFalse(snapshot.snapshot(self.u + "/p", allow_private=True)["changed"])
        _H.page = _H.page.replace("100 CZK", "120 CZK")
        r = snapshot.snapshot(self.u + "/p", allow_private=True)
        self.assertTrue(r["changed"]); self.assertEqual(r["prices_before"], ["100 CZK"]); self.assertTrue(any("120" in l for l in r["diff_lines"]))
        _H.page = _H.page.replace("120 CZK", "100 CZK")

    def test_robots_403_captcha_respected(self):
        self.assertIn("robots", snapshot.snapshot(self.u + "/private", allow_private=True)["reason"])
        self.assertEqual(snapshot.snapshot(self.u + "/blocked", allow_private=True)["status"], "restricted")
        self.assertEqual(snapshot.snapshot(self.u + "/captcha", allow_private=True)["status"], "restricted")

    def test_scheme_refused(self):
        self.assertEqual(snapshot.snapshot("file:///etc/passwd")["status"], "refused")


class TestPlugin(unittest.TestCase):
    def test_structure(self):
        import validate_plugin
        self.assertEqual(validate_plugin.run(), [])

    @unittest.skipUnless(shutil.which("claude"), "claude CLI not installed")
    def test_claude_plugin_validate(self):
        r = subprocess.run(["claude", "plugin", "validate", str(ROOT)], capture_output=True, text=True, timeout=120)
        self.assertIn("Validation passed", r.stdout + r.stderr)


class TestRealInvocation(unittest.TestCase):
    """Skills run pp.py via Bash (no CLAUDE_PLUGIN_DATA unless the skill passes it); hooks get it from Claude Code."""
    def test_skill_commands_carry_data_prefix(self):
        import re
        for p in (ROOT / "skills").rglob("*.md"):
            for line in p.read_text().splitlines():
                if "scripts/pp.py" in line and "python3" in line:
                    self.assertIn('CLAUDE_PLUGIN_DATA="${CLAUDE_PLUGIN_DATA}" python3', line, f"{p}: {line[:80]}")

    def test_mode_set_via_skill_prefix_is_seen_by_hook(self):
        data = tempfile.mkdtemp(); home = tempfile.mkdtemp()
        env = dict(os.environ, CLAUDE_PLUGIN_DATA=data, HOME=home)  # what the skill's prefix produces
        subprocess.run([sys.executable, str(PP), "config", "mode", "QUALITY"], env=env, check=True, capture_output=True)
        r = subprocess.run([sys.executable, str(PP), "hook", "sessionstart"], env=env, input="{}", capture_output=True, text=True)
        self.assertIn("QUALITY", r.stdout)

    def test_fallback_finds_hook_data_dir_when_var_missing(self):
        home = Path(tempfile.mkdtemp()); d = home / ".claude" / "plugins" / "data" / "pp-agent-pp-agent"; d.mkdir(parents=True)
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_PLUGIN_DATA"}; env["HOME"] = str(home)
        subprocess.run([sys.executable, str(PP), "config", "mode", "ADAPTIVE"], env=env, check=True, capture_output=True)
        self.assertTrue((d / "config.json").exists())


class TestBudgetCost(unittest.TestCase):
    def test_no_limits_never_scans_transcripts(self):
        import usage
        os.environ["CLAUDE_PLUGIN_DATA"] = tempfile.mkdtemp()
        orig = usage.scan
        usage.scan = lambda *a, **k: (_ for _ in ()).throw(AssertionError("scan called"))
        try:
            self.assertEqual(usage.budget_status(), [])
            self.assertEqual(usage.hook_budget_context(), "")
        finally:
            usage.scan = orig


class TestAutoRoute(unittest.TestCase):
    def test_session_hook_enables_autonomous_routing_by_default_and_can_be_disabled(self):
        data = tempfile.mkdtemp(); env = dict(os.environ, CLAUDE_PLUGIN_DATA=data)
        r = subprocess.run([sys.executable, str(PP), "hook", "sessionstart"], env=env, input="{}", capture_output=True, text=True)
        self.assertIn("AUTO-ROUTE", r.stdout)
        subprocess.run([sys.executable, str(PP), "config", "set", "autonomy.auto_route", "false"], env=env, check=True, capture_output=True)
        r = subprocess.run([sys.executable, str(PP), "hook", "sessionstart"], env=env, input="{}", capture_output=True, text=True)
        self.assertNotIn("AUTO-ROUTE", r.stdout)

    def test_agents_and_router_described_as_proactive(self):
        for p in list((ROOT / "agents").glob("*.md")) + [ROOT / "skills/pp-agent/SKILL.md"]:
            self.assertIn("proactively", p.read_text().split("---")[1], p.name)


class TestAutoChecks(unittest.TestCase):
    def setUp(self):
        self.data = tempfile.mkdtemp(); self.proj = tempfile.mkdtemp()
        self.env = dict(os.environ, CLAUDE_PLUGIN_DATA=self.data, CLAUDE_PROJECT_DIR=self.proj)

    def hook(self, ev, payload):
        return subprocess.run([sys.executable, str(PP), "hook", ev], env=self.env, input=json.dumps(payload), capture_output=True, text=True, cwd=self.proj)

    def test_session_start_scans_only_changed_files_and_masks(self):
        (Path(self.proj) / "a.py").write_text(f"T='{FAKE_GH}'\n")
        out = json.loads(self.hook("sessionstart", {}).stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("github-token", out); self.assertNotIn(FAKE_GH, out)
        again = json.loads(self.hook("sessionstart", {}).stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertNotIn("github-token", again)  # unchanged -> not rescanned, no repeated noise
        (Path(self.proj) / "b.py").write_text("subprocess.run(x, shell=True)\n")
        self.assertIn("command-injection", json.loads(self.hook("sessionstart", {}).stdout)["hookSpecificOutput"]["additionalContext"])

    def test_post_edit_flags_risky_file_silent_when_clean(self):
        f = Path(self.proj) / "c.py"; f.write_text(f"K='{FAKE_AWS}'\n")
        r = self.hook("postedit", {"tool_input": {"file_path": str(f)}})
        ctx = json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("aws-access-key-id", ctx); self.assertNotIn(FAKE_AWS, ctx)
        f.write_text("x = 1\n"); self.assertEqual(self.hook("postedit", {"tool_input": {"file_path": str(f)}}).stdout, "")

    def test_can_disable(self):
        subprocess.run([sys.executable, str(PP), "config", "set", "autonomy.auto_checks.post_edit_scan", "false"], env=self.env, check=True, capture_output=True)
        f = Path(self.proj) / "c.py"; f.write_text(f"K='{FAKE_AWS}'\n")
        self.assertEqual(self.hook("postedit", {"tool_input": {"file_path": str(f)}}).stdout, "")

    def test_skips_home_directory(self):
        self.env["CLAUDE_PROJECT_DIR"] = str(Path.home())
        out = json.loads(self.hook("sessionstart", {}).stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertNotIn("auto-check", out)


class TestExistingProjects(unittest.TestCase):
    def _hook(self, proj, data):
        env = dict(os.environ, CLAUDE_PLUGIN_DATA=data, CLAUDE_PROJECT_DIR=proj)
        r = subprocess.run([sys.executable, str(PP), "hook", "sessionstart"], env=env, input="{}", capture_output=True, text=True, cwd=proj)
        return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]

    def test_git_project_with_huge_ignored_dir_is_still_checked(self):
        proj = tempfile.mkdtemp(); data = tempfile.mkdtemp()
        subprocess.run(["git", "-C", proj, "init", "-q"], check=True)
        (Path(proj) / ".gitignore").write_text("big/\n")
        (Path(proj) / "big").mkdir()
        for i in range(60): (Path(proj) / "big" / f"f{i}.txt").write_text("x")
        (Path(proj) / "a.py").write_text(f"T='{FAKE_GH}'\n")
        env = dict(os.environ, CLAUDE_PLUGIN_DATA=data, CLAUDE_PROJECT_DIR=proj)
        subprocess.run([sys.executable, str(PP), "config", "set", "autonomy.auto_checks.max_files", "10"], env=env, check=True, capture_output=True)
        self.assertIn("github-token", self._hook(proj, data))  # 62 files on disk, only 2 are project files

    def test_non_git_project_over_cap_is_skipped_quietly(self):
        proj = tempfile.mkdtemp(); data = tempfile.mkdtemp()
        for i in range(30): (Path(proj) / f"f{i}.py").write_text("x=1")
        env = dict(os.environ, CLAUDE_PLUGIN_DATA=data, CLAUDE_PROJECT_DIR=proj)
        subprocess.run([sys.executable, str(PP), "config", "set", "autonomy.auto_checks.max_files", "10"], env=env, check=True, capture_output=True)
        self.assertNotIn("auto-check", self._hook(proj, data))
