import json, os, tempfile, unittest, time
from pathlib import Path
from tests.helpers import *
import ppcommon, secretscan, codeaudit, deps, report, validate_config, voucher, schedule, cache, usage


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        os.environ["CLAUDE_PLUGIN_DATA"] = os.path.join(self.tmp, "data")
        os.environ["CLAUDE_PROJECT_DIR"] = os.path.join(self.tmp, "proj")
        Path(os.environ["CLAUDE_PROJECT_DIR"]).mkdir()


class TestConfig(Base):
    def test_default_mode_is_balanced(self):
        self.assertEqual(ppcommon.load_config()["mode"], "BALANCED")

    def test_schema_valid_and_rejects_bad(self):
        import config_cli
        self.assertEqual(config_cli.check(), [])
        bad = ppcommon.deep_merge(ppcommon.load_config(), {"mode": "TURBO", "limits": {"daily_tokens": -1}})
        self.assertEqual(len(validate_config.validate(bad, config_cli.schema())), 2)

    def test_set_mode_and_layering(self):
        import config_cli
        config_cli.set_value("mode", '"quality"')
        self.assertEqual(ppcommon.load_config()["mode"], "QUALITY")
        config_cli.set_value("limits.max_parallel_agents", "1", scope="project")
        self.assertEqual(ppcommon.load_config()["limits"]["max_parallel_agents"], 1)

    def test_set_refuses_secrets_and_invalid(self):
        import config_cli
        with self.assertRaises(SystemExit):
            config_cli.set_value("integrations.x.api_key", '"abc"')
        with self.assertRaises(SystemExit):
            config_cli.set_value("mode", '"WARP"')

    def test_mask(self):
        self.assertNotIn(FAKE_GH, ppcommon.mask(FAKE_GH))
        self.assertEqual(ppcommon.mask("abc"), "***")


class TestSecrets(Base):
    def test_detects_known_tokens_masked(self):
        text = f"a = '{FAKE_GH}'\nb='{FAKE_AWS}'\nc = '{FAKE_ANTHROPIC}'\n"
        fs = secretscan.scan_text(text, "x.py")
        rules = {f["rule"] for f in fs}
        self.assertTrue({"github-token", "aws-access-key-id", "anthropic-api-key"} <= rules)
        self.assertNotIn(FAKE_GH, json.dumps(fs))

    def test_placeholders_and_allow_marker_ignored(self):
        text = f"API_KEY=your_api_key_here\ntoken = os.environ['TOKEN']\nx='{FAKE_GH}'  # pp-agent:allow-secret\n"
        self.assertEqual(secretscan.scan_text(text), [])

    def test_generic_assignment(self):
        fs = secretscan.scan_text("db_password = 'q8Zr!x7Lm2#vB9tK'\n")  # pp-agent:allow-secret (fake fixture)
        self.assertEqual(fs[0]["rule"], "generic-secret-assignment")

    def test_code_that_builds_patterns_is_not_a_secret(self):
        self.assertEqual(secretscan.scan_text("SECRET_RX = re.compile(r'abc')\nAPI_KEY = get_key(name)\n"), [])

    def test_db_url(self):
        fs = secretscan.scan_text("u='postgres://app:" + "Sup3rS3cret" + "Pw@db.internal/prod'\n")
        self.assertTrue(any(f["rule"] == "db-url-with-password" for f in fs))

    def test_gitignore_check(self):
        d = Path(self.tmp) / "g"; d.mkdir()
        self.assertTrue(secretscan.check_gitignore(d))
        (d / ".gitignore").write_text(".env\n*.pem\n*.key\n")
        self.assertEqual(secretscan.check_gitignore(d), [])


class TestAudit(Base):
    def test_rules_fire(self):
        d = Path(self.tmp) / "a"; d.mkdir()
        (d / "app.py").write_text('import subprocess, requests\nsubprocess.run(cmd, shell=True)\ncur.execute("SELECT * FROM t WHERE id=" + uid)\nrequests.get(url, verify=False)\n')
        (d / "x.js").write_text("el.innerHTML = userInput;\n")
        rules = {f["rule"] for f in codeaudit.audit(d)}
        self.assertTrue({"command-injection", "sql-injection", "tls-verify-off", "xss-sink"} <= rules, rules)

    def test_clean_code(self):
        d = Path(self.tmp) / "c"; d.mkdir()
        (d / "ok.py").write_text('cur.execute("SELECT * FROM t WHERE id=%s", (uid,))\n')
        self.assertEqual(codeaudit.audit(d), [])

    def test_no_false_positives_on_rest_calls_and_regex_exec(self):
        d = Path(self.tmp) / "fp"; d.mkdir()
        (d / "a.js").write_text("const r = await api('DELETE', 'protocols/' + p.id);\nconst m = /^(\\d+)$/.exec(iso || '');\nconst s = h('select', {id: 'x' + key});\nfunction windowSpecBox(a) {}\n")
        self.assertEqual(codeaudit.audit(d), [])

    def test_real_sql_variants_still_flagged(self):
        d = Path(self.tmp) / "sq"; d.mkdir()
        (d / "a.py").write_text('q = f"select * from users where id={uid}"\nq2 = "delete from t where a=" + a\nq3 = "update t set x=%s" % v\n')
        self.assertEqual(len(codeaudit.audit(d)), 3)

    def test_deps(self):
        d = Path(self.tmp) / "d"; d.mkdir()
        (d / "package.json").write_text(json.dumps({"dependencies": {"left": "*"}, "scripts": {"postinstall": "x"}}))
        (d / "requirements.txt").write_text("flask\nrequests==2.0.0\n")
        r = {f["rule"] for f in deps.check(d)}
        self.assertTrue({"unpinned-dependency", "install-script", "no-lockfile"} <= r)


class TestReport(Base):
    def test_groups_by_severity_and_redacts(self):
        md = report.render([dict(rule="r", severity="high", file="a", line=3, evidence=FAKE_GH, fix="f")], "T")
        self.assertIn("## High", md); self.assertNotIn(FAKE_GH, md); self.assertIn("Verification status", md)


class TestCache(Base):
    def test_put_get_ttl(self):
        self.assertTrue(cache.put("k", {"a": 1}, "web"))
        self.assertEqual(cache.get("k")["value"], {"a": 1})
        db = cache._load("cache.json"); k = next(iter(db)); db[k]["ts"] -= 10 * 3600 * 24; cache._p("cache.json").write_text(json.dumps(db))
        self.assertIsNone(cache.get("k"))

    def test_changed_files(self):
        p = Path(os.environ["CLAUDE_PROJECT_DIR"]); (p / "a.txt").write_text("1")
        r = cache.changed_files("s"); self.assertTrue(r["first_run"] and r["changed"] == ["a.txt"])
        self.assertEqual(cache.changed_files("s")["changed"], [])
        (p / "a.txt").write_text("22"); (p / "b.txt").write_text("x")
        self.assertEqual(cache.changed_files("s")["changed"], ["a.txt", "b.txt"])


class TestUsage(Base):
    def _write(self, root):
        d = Path(root) / "proj"; d.mkdir(parents=True)
        def line(i, mid, **u):
            return json.dumps({"type": "assistant", "timestamp": "2026-01-02T10:00:00Z", "message": {"id": mid, "model": "m1", "usage": u}}) + "\n"
        main = d / "s1.jsonl"
        main.write_text(line(1, "a", input_tokens=10, output_tokens=5, cache_read_input_tokens=100, cache_creation_input_tokens=20)
                        + line(2, "a", input_tokens=10, output_tokens=5, cache_read_input_tokens=100, cache_creation_input_tokens=20)  # streamed duplicate
                        + line(3, "b", input_tokens=1, output_tokens=2))
        sub = d / "s1" / "subagents"; sub.mkdir(parents=True)
        (sub / "agent-x.jsonl").write_text(line(4, "c", input_tokens=3, output_tokens=7))

    def test_aggregate_dedupes_and_splits(self):
        root = Path(self.tmp) / "projects"; self._write(root)
        sel = usage.scan(root)
        tot, by_day, by_model, by_agent = usage.aggregate(sel)
        self.assertEqual((tot["input"], tot["output"], tot["cache_read"], tot["cache_write"], tot["calls"]), (14, 14, 100, 20, 3))
        self.assertEqual(by_agent["subagent"]["output"], 7)

    def test_cost_unknown_without_prices(self):
        root = Path(self.tmp) / "projects"; self._write(root)
        self.assertIsNone(usage.cost_for(usage.scan(root), ppcommon.load_config()))
        cfg = ppcommon.deep_merge(ppcommon.load_config(), {"pricing_usd_per_mtok": {"default": {"input": 1000000, "output": 0, "cache_read": 0, "cache_write": 0}}})
        self.assertAlmostEqual(usage.cost_for(usage.scan(root), cfg), 14.0)


class TestVoucher(Base):
    def test_codes(self):
        c = voucher.new_code(); self.assertTrue(voucher.valid_code(c))
        self.assertFalse(voucher.valid_code(c[:-1] + ("A" if c[-1] != "A" else "B")))

    def test_issue_formats_and_registry(self):
        out = Path(self.tmp) / "v"
        for fmt, magic in (("png", b"\x89PNG"), ("jpg", b"\xff\xd8"), ("pdf", b"%PDF")):
            r = voucher.issue(out, 1, fmt=fmt, size="digital", issuer="Test", terms="Terms apply. " * 5)
            self.assertTrue(Path(r["files"][0]).read_bytes().startswith(magic))
        rows = voucher.read_registry(out); self.assertEqual(len(rows), 3)
        code = rows[0]["code"]
        self.assertEqual(voucher.check(out, code)["status"], "active")
        self.assertEqual(voucher.check(out, code, redeem=True)["status"], "redeemed-now")
        self.assertEqual(voucher.check(out, code)["status"], "redeemed")
        self.assertEqual(voucher.check(out, "PP-AAAA-AAAA-AAB")["status"], "invalid")

    def test_sizes(self):
        from PIL import Image
        for s, wh in voucher.SIZES.items():
            r = voucher.issue(Path(self.tmp) / s, 1, size=s)
            with Image.open(r["files"][0]) as im: self.assertEqual(im.size, wh)


class TestSchedule(Base):
    def test_build_is_read_only_by_default_and_shell_safe(self):
        r = schedule.build("w", "do it; rm -rf /", "0 8 * * 1", "/tmp/p")
        self.assertIn("--allowedTools", r["cron_line"]); self.assertNotIn("Edit", r["permissions"])
        self.assertIn("'do it; rm -rf /'", r["cron_line"])
        with self.assertRaises(ValueError): schedule.build("w", "p", "* * * * *", "/", scope="root")


if __name__ == "__main__":
    unittest.main()
