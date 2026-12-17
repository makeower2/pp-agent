import json, os, re, subprocess, sys, tempfile, unittest, zlib
from pathlib import Path
from tests.helpers import *

MD = """# Návrh cen
Příliš žluťoučký kůň. **Důležité:** částky jsou *odhad*, viz [web](https://example.com).

## Tabulka
| Varianta | Cena |
|---|---|
| Základ | 490 Kč |

- bod `kód` a další
1. krok

> poznámka

```
code line
```
"""


def text_of(pdf):
    import shutil
    if not shutil.which("pdftotext"):
        return None  # poppler not installed (e.g. CI runner): text checks are skipped, structure checks still run
    r = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


class TestPdf(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp()); self.env = dict(os.environ, CLAUDE_PLUGIN_DATA=str(self.d / "data"), CLAUDE_PROJECT_DIR=str(self.d))

    def cli(self, *a, stdin=""):
        return subprocess.run([sys.executable, str(PP), *a], env=self.env, input=stdin, capture_output=True, text=True, cwd=self.d)

    def test_valid_pdf_structure_and_content(self):
        out = self.d / "x.pdf"; r = self.cli("pdf", "-", "--out", str(out), stdin=MD)
        self.assertEqual(r.returncode, 0, r.stderr); info = json.loads(r.stdout)
        b = out.read_bytes(); self.assertTrue(b.startswith(b"%PDF-1.4")); self.assertIn(b"startxref", b[-200:]); self.assertGreaterEqual(info["pages"], 1)
        # xref offsets must point at real objects
        x = int(re.search(rb"startxref\n(\d+)", b).group(1)); self.assertTrue(b[x:x + 4] == b"xref")
        n = int(b[x:].split(b"\n")[1].split()[1])
        for i in range(1, n):
            off = int(b[x:].split(b"\n")[2 + i][:10]); self.assertTrue(b[off:].startswith(f"{i} 0 obj".encode()), i)
        t = text_of(out)
        if t is not None:  # poppler present: text must be extractable with diacritics and correct spacing
            self.assertIn("Příliš žluťoučký kůň", t); self.assertIn("Důležité: částky", t); self.assertIn("490 Kč", t); self.assertIn("code line", t)

    def test_default_location_is_project_reports_folder(self):
        (self.d / "in.md").write_text("# T\nhello")
        info = json.loads(self.cli("pdf", str(self.d / "in.md")).stdout)
        self.assertEqual(Path(info["path"]), self.d / "pp-agent-reports" / "in.pdf"); self.assertTrue(Path(info["path"]).exists())

    def test_secrets_never_reach_the_pdf(self):
        out = self.d / "s.pdf"; secret = fake_aws_key() if "fake_aws_key" in globals() else "AKIA" + "ABCDEFGHIJKLMNOP"
        info = json.loads(self.cli("pdf", "-", "--out", str(out), stdin=f"# T\nkey {secret} here\nok line\n").stdout)
        self.assertEqual(info["secret_lines_removed"], 1)
        raw = b"".join(zlib.decompress(m) for m in re.findall(rb"stream\n(.*?)\nendstream", out.read_bytes(), re.S) if m[:1] == b"x" and len(m) < 50000 and self._z(m))
        self.assertNotIn(secret.encode(), raw)

    @staticmethod
    def _z(m):
        try: zlib.decompress(m); return True
        except Exception: return False

    def test_long_document_paginates_and_small_file_size(self):
        out = self.d / "l.pdf"; md = "# Long\n" + "\n".join(f"Odstavec {i} " + "slovo " * 60 for i in range(80))
        info = json.loads(self.cli("pdf", "-", "--out", str(out), stdin=md).stdout)
        self.assertGreater(info["pages"], 3); self.assertLess(info["bytes"], 2_000_000)

    def test_fallback_without_fonts_still_makes_valid_pdf(self):
        out = self.d / "f.pdf"; env = dict(self.env, PP_FONT_DIR=str(self.d / "nofonts"))
        sys.path.insert(0, str(ROOT / "scripts" / "documents")); import pdfdoc; orig = pdfdoc.FONT_DIRS; pdfdoc.FONT_DIRS = []
        try:
            d = pdfdoc.Doc("t", fonts="builtin"); d.markdown("# Žluťoučký\ntext"); info = d.save(out)
        finally: pdfdoc.FONT_DIRS = orig
        self.assertIn("Helvetica", info["fonts"]); self.assertTrue(out.read_bytes().startswith(b"%PDF"))

    def test_skill_and_hook_mention_pdf(self):
        self.assertIn("pp-agent:pdf", (ROOT / "skills" / "pp-agent" / "SKILL.md").read_text())
        r = self.cli("hook", "sessionstart", stdin="{}")
        self.assertIn("PDF OUTPUT", json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"])


class TestPdfMarkdownEdgeCases(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(ROOT / "scripts" / "documents"))

    def test_table_pipe_inside_code_span_is_one_cell(self):
        import pdfdoc
        self.assertEqual(pdfdoc._split_row("| a | `curl | sh` | c |"), ["a", "`curl | sh`", "c"])
        self.assertEqual(pdfdoc._split_row(r"| a \| b | c |"), ["a | b", "c"])

    def test_link_inside_bold_and_anchor_links(self):
        import pdfdoc
        runs = pdfdoc._esc_inline("**[Česky](#cs)** a [web](https://x.cz)")
        self.assertEqual("".join(t for t, _ in runs), "Česky a web (https://x.cz)")

    def test_emoji_without_glyph_is_dropped_not_garbled(self):
        import pdfdoc
        d = pdfdoc.Doc("t")
        if isinstance(d.f["r"], pdfdoc.TTF):
            self.assertEqual(d.f["r"].clean("A\U0001F1E8\U0001F1FFB"), "AB")
