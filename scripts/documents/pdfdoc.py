"""Pure-Python (stdlib only) Markdown -> PDF. Real vector text (selectable, searchable) with embedded TrueType for full Unicode
(Czech etc.); falls back to built-in Helvetica (diacritics folded to ASCII) if no TrueType font is found.
Supported Markdown: # headings, paragraphs, **bold**, `code`, [text](url), -/*/1. lists, > quotes, ``` code, | tables |, ---."""
import datetime as dt, os, re, struct, sys, unicodedata, zlib
from pathlib import Path

PAGE_W, PAGE_H, MARGIN = 595.28, 841.89, 56.0
ACCENT = (0.12, 0.23, 0.37)

FONT_CANDIDATES = [  # (regular, bold, mono)
    ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSansMono.ttf"),
    ("LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf", "LiberationMono-Regular.ttf"),
    ("NotoSans-Regular.ttf", "NotoSans-Bold.ttf", "NotoSansMono-Regular.ttf"),
    ("Arial.ttf", "Arial Bold.ttf", "Courier New.ttf"), ("arial.ttf", "arialbd.ttf", "cour.ttf"),
    ("Ubuntu-R.ttf", "Ubuntu-B.ttf", "UbuntuMono-R.ttf"),
]
FONT_DIRS = ["/usr/share/fonts", "/usr/local/share/fonts", "~/.fonts", "~/.local/share/fonts", "/Library/Fonts", "/System/Library/Fonts/Supplemental",
             "C:/Windows/Fonts"]


def find_fonts():
    dirs = [Path(os.path.expanduser(d)) for d in ([os.environ["PP_FONT_DIR"]] if os.environ.get("PP_FONT_DIR") else []) + FONT_DIRS]
    index = {}
    for d in dirs:
        if d.exists():
            for p in d.rglob("*"):
                if p.suffix.lower() == ".ttf":
                    index.setdefault(p.name.lower(), p)
    for reg, bold, mono in FONT_CANDIDATES:
        if reg.lower() in index:
            return dict(regular=index[reg.lower()], bold=index.get(bold.lower()), mono=index.get(mono.lower()))
    return None


class TTF:
    def __init__(self, path):
        self.path = Path(path); self.data = d = self.path.read_bytes()
        n = struct.unpack(">H", d[4:6])[0]
        self.t = {d[12 + 16 * i:16 + 16 * i].decode("latin1"): struct.unpack(">II", d[20 + 16 * i:28 + 16 * i]) for i in range(n)}
        o = self.t["head"][0]
        self.upem = struct.unpack(">H", d[o + 18:o + 20])[0]
        self.bbox = struct.unpack(">4h", d[o + 36:o + 44])
        o = self.t["hhea"][0]
        self.ascent, self.descent = struct.unpack(">2h", d[o + 4:o + 8]); nh = struct.unpack(">H", d[o + 34:o + 36])[0]
        o = self.t["hmtx"][0]
        self.adv = [struct.unpack(">H", d[o + 4 * i:o + 4 * i + 2])[0] for i in range(nh)]
        self.cmap = self._cmap()
        self.cap = int(self.ascent * 0.72)
        self.used = {}

    def _cmap(self):
        d = self.data; o = self.t["cmap"][0]
        n = struct.unpack(">H", d[o + 2:o + 4])[0]
        subs = [struct.unpack(">HHI", d[o + 4 + 8 * i:o + 12 + 8 * i]) for i in range(n)]
        pick = next((s for s in subs if s[0] == 3 and s[1] == 10), None) or next((s for s in subs if s[0] == 3 and s[1] == 1), None) or \
            next((s for s in subs if s[0] == 0), subs[0])
        so = o + pick[2]; fmt = struct.unpack(">H", d[so:so + 2])[0]; m = {}
        if fmt == 4:
            segx2 = struct.unpack(">H", d[so + 6:so + 8])[0]; seg = segx2 // 2
            ends = struct.unpack(f">{seg}H", d[so + 14:so + 14 + segx2])
            starts = struct.unpack(f">{seg}H", d[so + 16 + segx2:so + 16 + 2 * segx2])
            deltas = struct.unpack(f">{seg}h", d[so + 16 + 2 * segx2:so + 16 + 3 * segx2])
            ro = so + 16 + 3 * segx2; ros = struct.unpack(f">{seg}H", d[ro:ro + segx2])
            for i in range(seg):
                for c in range(starts[i], ends[i] + 1):
                    if c == 0xFFFF:
                        continue
                    if ros[i] == 0:
                        g = (c + deltas[i]) & 0xFFFF
                    else:
                        p = ro + 2 * i + ros[i] + 2 * (c - starts[i])
                        g = struct.unpack(">H", d[p:p + 2])[0]
                        g = (g + deltas[i]) & 0xFFFF if g else 0
                    if g:
                        m[c] = g
        elif fmt == 12:
            ng = struct.unpack(">I", d[so + 12:so + 16])[0]
            for i in range(ng):
                s, e, g = struct.unpack(">III", d[so + 16 + 12 * i:so + 28 + 12 * i])
                for c in range(s, e + 1):
                    m[c] = g + c - s
        else:
            raise ValueError("unsupported cmap")
        return m

    def gid(self, ch):
        return self.cmap.get(ord(ch), 0)

    def clean(self, text):
        return "".join(c for c in text if c in "\t\n" or self.gid(c) or c == "\u00a0" or unicodedata.category(c) in ("Zs",)).replace("\t", " ").replace("\u00a0", " ")

    def width(self, text, size):
        return sum(self.adv[min(self.gid(c) or self.gid(" "), len(self.adv) - 1)] for c in self.clean(text)) * size / self.upem

    def encode(self, text):
        out = []
        for c in self.clean(text):
            g = self.gid(c); self.used[g] = c; out.append(g)
        return "".join(f"{g:04X}" for g in out)


class Base14:
    """Fallback: Helvetica, WinAnsi; unsupported characters folded to ASCII. Widths are approximations."""
    def __init__(self, name): self.name = name; self.bold = "Bold" in name; self.mono = "Courier" in name

    def fold(self, text):
        out = []
        for c in text:
            try:
                c.encode("cp1252"); out.append(c)
            except UnicodeEncodeError:
                f = unicodedata.normalize("NFKD", c).encode("ascii", "ignore").decode()
                out.append(f or "?")
        return "".join(out)

    def width(self, text, size):
        w = 0
        for c in self.fold(text):
            w += 0.6 if self.mono else (0.28 if c in "iljt.,:;'|!() " else 0.85 if c in "mwMW" else 0.68 if c.isupper() else 0.56) * (1.06 if self.bold else 1)
        return w * size

    def encode(self, text):
        t = self.fold(text).encode("cp1252", "replace")
        return "(" + "".join("\\" + c if c in "()\\" else c for c in t.decode("latin1")) + ")"


def _esc_inline(text):
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: m.group(1) if m.group(2).startswith("#") else f"{m.group(1)} ({m.group(2)})", text)
    runs, pos = [], 0
    for m in re.finditer(r"\*\*(.+?)\*\*|`([^`]+)`|\[([^\]]+)\]\(([^)]+)\)|__(.+?)__", text):
        if m.start() > pos: runs.append((text[pos:m.start()], "r"))
        if m.group(1) or m.group(5): runs.append((m.group(1) or m.group(5), "b"))
        elif m.group(2): runs.append((m.group(2), "m"))
        else: runs.append((f"{m.group(3)} ({m.group(4)})", "r"))
        pos = m.end()
    if pos < len(text): runs.append((text[pos:], "r"))
    return [(re.sub(r"(?<!\*)\*(?!\s)([^*]+)\*(?!\*)", r"\1", t), s) for t, s in runs] or [("", "r")]


def _split_row(line):
    """Split a Markdown table row on | but not inside `code` spans or after a backslash."""
    cells, cur, tick, esc = [], "", False, False
    for ch in line.strip().strip("|"):
        if esc: cur += ch; esc = False
        elif ch == "\\": esc = True
        elif ch == "`": tick = not tick; cur += ch
        elif ch == "|" and not tick: cells.append(cur.strip()); cur = ""
        else: cur += ch
    return cells + [cur.strip()]


class Doc:
    def __init__(self, title="", fonts="auto"):
        self.title = title; self.pages = []; self.ops = None; self.y = 0
        ff = find_fonts() if fonts == "auto" else None
        self.fallback = ff is None
        if ff:
            self.f = {"r": TTF(ff["regular"]), "b": TTF(ff["bold"]) if ff["bold"] else None, "m": TTF(ff["mono"]) if ff["mono"] else None}
            self.f["b"] = self.f["b"] or self.f["r"]; self.f["m"] = self.f["m"] or self.f["r"]
        else:
            self.f = {"r": Base14("Helvetica"), "b": Base14("Helvetica-Bold"), "m": Base14("Courier")}
        self.newpage()

    # ---- primitives
    def newpage(self):
        self.ops = []; self.pages.append(self.ops); self.y = PAGE_H - MARGIN - 18

    def need(self, h):
        if self.y - h < MARGIN + 18: self.newpage()

    def text(self, x, y, s, size, style="r", color=(0, 0, 0)):
        f = self.f[style]
        self.ops.append(f"BT /F{'rbm'.index(style)} {size:.2f} Tf {color[0]:.3f} {color[1]:.3f} {color[2]:.3f} rg {x:.2f} {y:.2f} Td "
                        f"{('<' + f.encode(s) + '>') if isinstance(f, TTF) else f.encode(s)} Tj ET")

    def rect(self, x, y, w, h, fill=None, stroke=None, lw=0.5):
        op = f"{x:.2f} {y:.2f} {w:.2f} {h:.2f} re "
        if fill: op = f"{fill[0]:.3f} {fill[1]:.3f} {fill[2]:.3f} rg " + op + "f"
        elif stroke: op = f"{stroke[0]:.3f} {stroke[1]:.3f} {stroke[2]:.3f} RG {lw} w " + op + "S"
        self.ops.append(op)

    def line(self, x1, y1, x2, y2, color=(0.7, 0.7, 0.7), lw=0.5):
        self.ops.append(f"{color[0]:.3f} {color[1]:.3f} {color[2]:.3f} RG {lw} w {x1:.2f} {y1:.2f} m {x2:.2f} {y2:.2f} l S")

    # ---- layout
    def wrap(self, runs, size, width, base="r"):
        words = []
        for t, s in runs:
            st = "r" if base == "r" and s == "r" else ("b" if (s == "b" or base == "b") else s)
            if t[:1].isspace() and words and not words[-1][0][-1:].isspace():
                words[-1] = (words[-1][0] + " ", words[-1][1])  # space at a style boundary belongs to the previous word
            for w in re.findall(r"\S+\s*", t):
                words.append((w, st))
        lines, cur, cw = [], [], 0
        for w, st in words:
            ww = self.f[st].width(w.rstrip(), size)
            if cur and cw + ww > width:
                lines.append(cur); cur, cw = [], 0
            cur.append((w, st)); cw += self.f[st].width(w, size)
        if cur: lines.append(cur)
        return lines or [[("", "r")]]

    def draw_line(self, x, y, line, size, color=(0, 0, 0)):
        for w, st in line:
            self.text(x, y, w, size, st, color); x += self.f[st].width(w, size)

    def para(self, text, size=10.5, indent=0, base="r", color=(0.1, 0.1, 0.1), gap=5, bullet=None):
        width = PAGE_W - 2 * MARGIN - indent; lead = size * 1.42
        for i, ln in enumerate(self.wrap(_esc_inline(text), size, width, base)):
            self.need(lead)
            self.y -= lead
            if i == 0 and bullet: self.text(MARGIN + indent - 14, self.y, bullet, size, "r", color)
            self.draw_line(MARGIN + indent, self.y, ln, size, color)
        self.y -= gap

    def heading(self, text, level):
        size = {1: 20, 2: 15, 3: 12.5}.get(level, 11.5)
        self.need(size * 3.2); self.y -= size * (0.9 if level > 1 else 0.4)
        for ln in self.wrap(_esc_inline(text), size, PAGE_W - 2 * MARGIN, "b"):
            self.y -= size * 1.3; self.draw_line(MARGIN, self.y, [(w, "b") for w, _ in ln], size, ACCENT)
        if level <= 2: self.line(MARGIN, self.y - 4, PAGE_W - MARGIN, self.y - 4, (0.8, 0.84, 0.9), 0.8)
        self.y -= 7

    def code(self, lines):
        size = 8.6; lead = size * 1.35; width = PAGE_W - 2 * MARGIN - 14
        rows = []
        for l in lines:
            l = l.expandtabs(4)
            while self.f["m"].width(l, size) > width and len(l) > 10:
                k = len(l)
                while k > 1 and self.f["m"].width(l[:k], size) > width: k -= 1
                rows.append(l[:k]); l = l[k:]
            rows.append(l)
        i = 0
        while i < len(rows):
            room = int((self.y - MARGIN - 18) // lead)
            if room < 3: self.newpage(); room = int((self.y - MARGIN - 18) // lead)
            chunk = rows[i:i + max(room, 1)]
            h = len(chunk) * lead + 8
            self.rect(MARGIN, self.y - h, PAGE_W - 2 * MARGIN, h, fill=(0.95, 0.95, 0.96))
            y = self.y - 6
            for r in chunk:
                y -= lead * 0.95; self.text(MARGIN + 7, y, r, size, "m", (0.15, 0.15, 0.2)); y -= lead * 0.05
            self.y -= h + 6; i += len(chunk)

    def quote(self, text):
        top = self.y
        self.para(text, 10.2, indent=12, color=(0.35, 0.35, 0.4), gap=2)
        self.line(MARGIN + 3, top - 2, MARGIN + 3, self.y + 2, (0.6, 0.7, 0.85), 2.2); self.y -= 4

    def table(self, rows):
        n = max(len(r) for r in rows); size = 9.3; pad = 4; total = PAGE_W - 2 * MARGIN
        rows = [r + [""] * (n - len(r)) for r in rows]
        wants = []
        for ci in range(n):
            col = [re.sub(r"[*`]", "", r[ci]) for r in rows]
            longest = max(self.f["r"].width(c, size) for c in col) + 2 * pad
            word = max((self.f["b"].width(w, size) for c in col for w in c.split()), default=20) + 2 * pad
            wants.append((longest, word))
        widths = [l for l, _ in wants]
        if sum(widths) > total:
            floor = [w for _, w in wants]; spare = total - sum(floor)
            extra = [max(l - w, 0) for l, w in wants]; tot_extra = sum(extra) or 1
            widths = [floor[i] + max(spare, 0) * extra[i] / tot_extra for i in range(n)]
        scale = total / sum(widths) if sum(widths) > total else 1
        widths = [w * scale for w in widths]
        for ri, r in enumerate(rows):
            cells = [self.wrap(_esc_inline(c), size, widths[ci] - 2 * pad, "b" if ri == 0 else "r") for ci, c in enumerate(r)]
            h = max(len(c) for c in cells) * size * 1.35 + 2 * pad
            self.need(h)
            x = MARGIN
            for ci, c in enumerate(cells):
                if ri == 0: self.rect(x, self.y - h, widths[ci], h, fill=(0.89, 0.92, 0.96))
                self.rect(x, self.y - h, widths[ci], h, stroke=(0.72, 0.75, 0.8), lw=0.5)
                yy = self.y - pad
                for ln in c:
                    yy -= size * 1.15; self.draw_line(x + pad, yy, ln, size, (0.1, 0.1, 0.1)); yy -= size * 0.2
                x += widths[ci]
            self.y -= h
        self.y -= 8

    def markdown(self, md):
        lines = md.replace("\r\n", "\n").split("\n"); i = 0; para = []

        def flush():
            if para: self.para(" ".join(para)); para.clear()
        while i < len(lines):
            l = lines[i]; s = l.strip()
            if s.startswith("```"):
                flush(); i += 1; blk = []
                while i < len(lines) and not lines[i].strip().startswith("```"): blk.append(lines[i]); i += 1
                self.code(blk or [""])
            elif re.match(r"^#{1,6}\s", s):
                flush(); self.heading(re.sub(r"^#+\s*", "", s).rstrip("# "), len(re.match(r"#+", s).group()))
            elif re.match(r"^(-{3,}|\*{3,}|_{3,})$", s):
                flush(); self.need(14); self.y -= 6; self.line(MARGIN, self.y, PAGE_W - MARGIN, self.y); self.y -= 8
            elif s.startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|?[\s:|-]+\|[\s:|-]*$", lines[i + 1]):
                flush(); rows = []
                while i < len(lines) and lines[i].strip().startswith("|"):
                    if not re.match(r"^\s*\|?[\s:|-]+\|[\s:|-]*$", lines[i]): rows.append(_split_row(lines[i]))
                    i += 1
                self.table(rows); continue
            elif s.startswith(">"):
                flush(); self.quote(s.lstrip("> ").strip())
            elif re.match(r"^(\s*)[-*+]\s+", l):
                flush(); m = re.match(r"^(\s*)[-*+]\s+(.*)", l); self.para(m.group(2), indent=16 + len(m.group(1)) * 4, bullet="•", gap=2)
            elif re.match(r"^(\s*)\d+[.)]\s+", l):
                flush(); m = re.match(r"^(\s*)(\d+[.)])\s+(.*)", l); self.para(m.group(3), indent=20 + len(m.group(1)) * 4, bullet=m.group(2), gap=2)
            elif not s:
                flush()
            else:
                para.append(s)
            i += 1
        flush()

    # ---- serialisation
    def save(self, path):
        objs = []
        add = lambda b: (objs.append(b), len(objs))[1]
        total = len(self.pages); date = dt.date.today().isoformat()
        for n, ops in enumerate(self.pages, 1):
            self.ops = ops
            self.text(MARGIN, PAGE_H - MARGIN + 8, self.title[:90], 8, "r", (0.45, 0.45, 0.5))
            self.line(MARGIN, PAGE_H - MARGIN + 3, PAGE_W - MARGIN, PAGE_H - MARGIN + 3, (0.85, 0.85, 0.88))
            self.line(MARGIN, MARGIN - 6, PAGE_W - MARGIN, MARGIN - 6, (0.85, 0.85, 0.88))
            self.text(MARGIN, MARGIN - 20, f"PP-Agent · {date}", 8, "r", (0.45, 0.45, 0.5))
            label = f"{n} / {total}"; self.text(PAGE_W - MARGIN - self.f["r"].width(label, 8), MARGIN - 20, label, 8, "r", (0.45, 0.45, 0.5))
        font_objs = {}
        pages_id_placeholder = None
        for key, idx in (("r", 0), ("b", 1), ("m", 2)):
            f = self.f[key]
            if isinstance(f, Base14):
                font_objs[idx] = add(f"<< /Type /Font /Subtype /Type1 /BaseFont /{f.name} /Encoding /WinAnsiEncoding >>".encode())
                continue
            if idx > 0 and not f.used:  # never drawn: reference the regular face instead of embedding another copy
                font_objs[idx] = font_objs[0]; continue
            if any(self.f[k] is f for k in "rbm" if "rbm".index(k) < idx):  # same face reused
                font_objs[idx] = font_objs[next(i for i, k in enumerate("rbm") if self.f[k] is f)]; continue
            data = zlib.compress(f.data, 6)
            ff = add(b"<< /Length %d /Length1 %d /Filter /FlateDecode >>\nstream\n" % (len(data), len(f.data)) + data + b"\nendstream")
            s = 1000 / f.upem; bb = [int(v * s) for v in f.bbox]
            fd = add(f"<< /Type /FontDescriptor /FontName /AAAAAA+{f.path.stem.replace(' ', '')} /Flags 4 /FontBBox [{bb[0]} {bb[1]} {bb[2]} {bb[3]}] /ItalicAngle 0 "
                     f"/Ascent {int(f.ascent * s)} /Descent {int(f.descent * s)} /CapHeight {int(f.cap * s)} /StemV 80 /FontFile2 {ff} 0 R >>".encode())
            ws = " ".join(f"{g} [{int(f.adv[min(g, len(f.adv) - 1)] * s)}]" for g in sorted(f.used))
            cid = add(f"<< /Type /Font /Subtype /CIDFontType2 /BaseFont /AAAAAA+{f.path.stem.replace(' ', '')} /CIDSystemInfo << /Registry (Adobe) /Ordering (Identity) /Supplement 0 >> "
                      f"/FontDescriptor {fd} 0 R /DW 600 /W [{ws}] /CIDToGIDMap /Identity >>".encode())
            maps = "\n".join(f"<{g:04X}> <{ord(c):04X}>" if ord(c) < 0x10000 else "" for g, c in sorted(f.used.items()))
            cm = ("/CIDInit /ProcSet findresource begin 12 dict begin begincmap /CMapName /Adobe-Identity-UCS def /CMapType 2 def\n1 begincodespacerange <0000> <FFFF> endcodespacerange\n"
                  f"{len(f.used)} beginbfchar\n{maps}\nendbfchar\nendcmap CMapName currentdict /CMap defineresource pop end end").encode()
            cmz = zlib.compress(cm)
            tu = add(b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(cmz) + cmz + b"\nendstream")
            font_objs[idx] = add(f"<< /Type /Font /Subtype /Type0 /BaseFont /AAAAAA+{f.path.stem.replace(' ', '')} /Encoding /Identity-H /DescendantFonts [{cid} 0 R] /ToUnicode {tu} 0 R >>".encode())
        page_ids, content_ids = [], []
        pages_obj_index = len(objs) + 1 + 2 * total + 0
        for ops in self.pages:
            z = zlib.compress("\n".join(ops).encode("utf-8", "replace"))
            content_ids.append(add(b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(z) + z + b"\nendstream"))
        pages_id = len(objs) + total + 1
        for cid_ in content_ids:
            page_ids.append(add(f"<< /Type /Page /Parent {pages_id} 0 R /MediaBox [0 0 {PAGE_W} {PAGE_H}] /Contents {cid_} 0 R "
                                f"/Resources << /Font << /F0 {font_objs[0]} 0 R /F1 {font_objs[1]} 0 R /F2 {font_objs[2]} 0 R >> >> >>".encode()))
        assert add(f"<< /Type /Pages /Kids [{' '.join(f'{p} 0 R' for p in page_ids)}] /Count {total} >>".encode()) == pages_id
        cat = add(f"<< /Type /Catalog /Pages {pages_id} 0 R >>".encode())
        t = (self.title or "PP-Agent").replace("(", "").replace(")", "").replace("\\", "")
        info = add(("<< /Title <FEFF" + t.encode("utf-16-be").hex() + "> /Producer (PP-Agent) /Creator (PP-Agent) >>").encode())
        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"); offs = []
        for n, b in enumerate(objs, 1):
            offs.append(len(out)); out += f"{n} 0 obj\n".encode() + b + b"\nendobj\n"
        x = len(out)
        out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode() + b"".join(f"{o:010d} 00000 n \n".encode() for o in offs)
        out += f"trailer\n<< /Size {len(objs) + 1} /Root {cat} 0 R /Info {info} 0 R >>\nstartxref\n{x}\n%%EOF\n".encode()
        Path(path).parent.mkdir(parents=True, exist_ok=True); Path(path).write_bytes(bytes(out))
        return dict(path=str(path), pages=total, bytes=len(out), fonts="embedded TrueType" if not self.fallback else "built-in Helvetica (diacritics folded to ASCII; install DejaVu/Liberation fonts for full Unicode)")


def md_to_pdf(md, out, title=""):
    if not title:
        m = re.search(r"^#\s+(.+)$", md, re.M); title = m.group(1).strip() if m else "PP-Agent"
    d = Doc(title); d.markdown(md); return d.save(out)
