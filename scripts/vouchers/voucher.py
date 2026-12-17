"""Voucher generator: real PNG/JPG/PDF output (Pillow), unique codes with checksum, optional QR (needs `segno`),
and a validity/redemption registry (CSV). Registry lives next to the output - protect it like cash."""
import csv, io, os, secrets, sys, textwrap, datetime as dt
from pathlib import Path

ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # no 0/O/1/I/L
SIZES = {"a4": (3508, 2480), "a5": (2480, 1748), "digital": (1600, 800)}  # landscape @300dpi for print
THEMES = {
    "gift": ("#1f3a5f", "#f4c95d", "#fffaf0"), "discount": ("#b3261e", "#ffe082", "#fff8f6"),
    "loyalty": ("#1b5e20", "#c8e6c9", "#f6fff6"), "seasonal": ("#4a148c", "#ffcc80", "#fdf7ff"),
}
FONTS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/TTF/DejaVuSans.ttf", "/Library/Fonts/Arial.ttf", "C:/Windows/Fonts/arial.ttf"]
FONTS_B = [f.replace("Sans.ttf", "Sans-Bold.ttf").replace("arial.ttf", "arialbd.ttf") for f in FONTS]


def checksum(body):
    return ALPHABET[sum((i + 1) * ALPHABET.index(c) for i, c in enumerate(body)) % len(ALPHABET)]


def new_code(prefix="PP"):
    body = "".join(secrets.choice(ALPHABET) for _ in range(10))
    body += checksum(body)
    return f"{prefix}-{body[:4]}-{body[4:8]}-{body[8:]}"


def valid_code(code):
    parts = code.split("-")
    body = "".join(parts[1:])
    return len(body) == 11 and all(c in ALPHABET for c in body) and checksum(body[:10]) == body[10]


def _font(size, bold=False):
    from PIL import ImageFont
    for p in (FONTS_B if bold else FONTS):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)


def qr_image(data, px):
    try:
        import segno
    except ImportError:
        return None
    from PIL import Image
    buf = io.BytesIO()
    segno.make(data, error="m").save(buf, kind="png", scale=8, border=2)
    buf.seek(0)
    return Image.open(buf).convert("RGB").resize((px, px), Image.NEAREST)


def render(code, title, value, issuer, valid_until, terms, vtype="gift", size="a5", qr=True, subtitle=""):
    """Layout is designed in a 1600x800 space and scaled/centred onto the page size."""
    from PIL import Image, ImageDraw
    W, H = SIZES[size]
    main, accent, bg = THEMES[vtype]
    s = min(W / 1600, H / 800)
    ox, oy = (W - 1600 * s) / 2, (H - 800 * s) / 2
    X = lambda v: ox + v * s
    Y = lambda v: oy + v * s
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([X(30), Y(30), X(1570), Y(770)], radius=36 * s, fill=bg, outline=main, width=max(3, int(7 * s)))
    d.rounded_rectangle([X(30), Y(30), X(1570), Y(160)], radius=36 * s, fill=main)
    d.rectangle([X(30), Y(100), X(1570), Y(160)], fill=main)
    d.text((X(80), Y(52)), title, font=_font(int(74 * s), True), fill="white")
    d.text((X(1520), Y(70)), issuer, font=_font(int(40 * s)), fill=accent, anchor="ra")
    if subtitle:
        d.text((X(80), Y(180)), subtitle, font=_font(int(38 * s)), fill=main)
    d.text((X(80), Y(222)), value, font=_font(int(125 * s), True), fill=main)
    d.text((X(80), Y(398)), "CODE", font=_font(int(24 * s)), fill="#666666")
    d.text((X(80), Y(426)), code, font=_font(int(62 * s), True), fill="#111111")
    d.text((X(80), Y(510)), f"Valid until / Platí do: {valid_until}", font=_font(int(32 * s)), fill="#333333")
    if terms:
        for i, ln in enumerate(textwrap.wrap(terms, 100)[:4]):
            d.text((X(80), Y(588 + i * 34)), ln, font=_font(int(24 * s)), fill="#555555")
    q = qr_image(code, int(270 * s)) if qr else None
    if q:
        im.paste(q, (int(X(1520 - 270)), int(Y(235))))
    return im, bool(q)


def save(im, base, fmt, size):
    base = Path(base)
    if fmt in ("png",):
        im.save(base.with_suffix(".png"), dpi=(300, 300)); return base.with_suffix(".png")
    if fmt in ("jpg", "jpeg"):
        im.save(base.with_suffix(".jpg"), quality=92, dpi=(300, 300)); return base.with_suffix(".jpg")
    if fmt == "pdf":
        im.save(base.with_suffix(".pdf"), "PDF", resolution=300.0); return base.with_suffix(".pdf")
    raise ValueError("format must be png, jpg or pdf")


REG_FIELDS = ["code", "type", "value", "issued", "valid_until", "status", "redeemed_at", "file"]


def registry_path(out):
    return Path(out) / "voucher-registry.csv"


def read_registry(out):
    p = registry_path(out)
    if not p.exists():
        return []
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_registry(out, rows):
    with open(registry_path(out), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=REG_FIELDS)
        w.writeheader()
        w.writerows(rows)


def issue(out, count=1, title="Gift voucher", value="500 CZK", issuer="", vtype="gift", size="a5", fmt="png",
          valid_days=365, terms="", prefix="PP", qr=True, subtitle=""):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rows = read_registry(out)
    existing = {r["code"] for r in rows}
    today = dt.date.today()
    until = (today + dt.timedelta(days=valid_days)).isoformat()
    made, qr_used = [], False
    for _ in range(count):
        code = new_code(prefix)
        while code in existing:
            code = new_code(prefix)
        existing.add(code)
        im, qr_used = render(code, title, value, issuer, until, terms, vtype, size, qr, subtitle)
        fp = save(im, out / f"voucher-{code}", fmt, size)
        rows.append(dict(code=code, type=vtype, value=value, issued=today.isoformat(), valid_until=until, status="active", redeemed_at="", file=fp.name))
        made.append(str(fp))
    write_registry(out, rows)
    return dict(files=made, registry=str(registry_path(out)), qr_embedded=qr_used,
                note=None if qr_used else "QR not embedded: install optional dependency `segno` (pip install segno) or pass --no-qr")


def check(out, code, redeem=False):
    rows = read_registry(out)
    if not valid_code(code):
        return dict(code=code, status="invalid", reason="checksum/format mismatch")
    for r in rows:
        if r["code"] == code:
            st = r["status"]
            if st == "active" and r["valid_until"] < dt.date.today().isoformat():
                st = "expired"
            res = dict(code=code, status=st, value=r["value"], valid_until=r["valid_until"])
            if redeem and st == "active":
                r["status"], r["redeemed_at"] = "redeemed", dt.datetime.now().isoformat(timespec="seconds")
                write_registry(out, rows)
                res["status"] = "redeemed-now"
            return res
    return dict(code=code, status="unknown", reason="not in this registry")
