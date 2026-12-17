"""Polite, user-initiated page snapshots with change detection. Stdlib only.
Respects robots.txt, stops (does not bypass) on 401/403/429/CAPTCHA, blocks private addresses unless --allow-private."""
import difflib, hashlib, ipaddress, json, re, socket, sys, time, urllib.error, urllib.request, urllib.robotparser
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
from ppcommon import load_config, project_state_dir, iso

PRICE = re.compile(r"(?:(?:€|\$|£|USD|EUR|CZK|Kč)\s?\d[\d\s.,]*\d|\d[\d\s.,]*\d\s?(?:€|\$|£|USD|EUR|CZK|Kč))")
CAPTCHA = re.compile(r"(?i)captcha|are you a robot|verify you are human|cf-challenge|access denied")


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip = 0
        self.parts = []
        self.title = ""
        self._t = False

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "svg"):
            self.skip += 1
        if tag == "title":
            self._t = True
        if tag in ("p", "br", "div", "li", "tr", "h1", "h2", "h3", "h4"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg") and self.skip:
            self.skip -= 1
        if tag == "title":
            self._t = False

    def handle_data(self, d):
        if self._t:
            self.title += d
        elif not self.skip and d.strip():
            self.parts.append(d.strip() + " ")


def extract(html):
    p = _Text()
    p.feed(html)
    text = re.sub(r"[ \t]+", " ", "".join(p.parts))
    text = "\n".join(l.strip() for l in text.splitlines() if l.strip())
    return p.title.strip(), text


def _blocked_host(host):
    try:
        for fam, _, _, _, sa in socket.getaddrinfo(host, None):
            ip = ipaddress.ip_address(sa[0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                return True
    except OSError:
        return False
    return False


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def snapshot(url, allow_private=False, keep=10):
    cfg = load_config()["web"]
    u = urlparse(url)
    res = dict(url=url, checked_at=iso(), scope="single page, HTML text only (no JS rendering, no login)")
    if u.scheme not in ("http", "https") or not u.hostname:
        return dict(res, status="refused", reason="only http/https URLs")
    if not allow_private and _blocked_host(u.hostname):
        return dict(res, status="refused", reason="private/loopback address (SSRF guard); use --allow-private only for your own hosts")
    ua = cfg["user_agent"]
    if cfg["respect_robots"]:
        rp = urllib.robotparser.RobotFileParser()
        try:
            req = urllib.request.Request(f"{u.scheme}://{u.netloc}/robots.txt", headers={"User-Agent": ua})
            with urllib.request.urlopen(req, timeout=cfg["timeout_s"]) as r:
                rp.parse(r.read(500_000).decode("utf-8", "replace").splitlines())
            if not rp.can_fetch(ua, url):
                return dict(res, status="refused", reason="disallowed by robots.txt")
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                return dict(res, status="refused", reason=f"robots.txt returned {e.code}; treated as disallowed")
        except Exception as e:  # unreachable robots => proceed only if the page itself is reachable
            res["robots_note"] = f"robots.txt unreadable ({type(e).__name__}); proceeding conservatively"
    st = project_state_dir() / "web"
    st.mkdir(exist_ok=True)
    stamp = st / "_last_fetch.json"
    try:
        last = json.loads(stamp.read_text())
    except Exception:
        last = {}
    wait = cfg["min_delay_s"] - (time.time() - last.get(u.hostname, 0))
    if wait > 0:
        time.sleep(min(wait, 10))
    last[u.hostname] = time.time()
    stamp.write_text(json.dumps(last))
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        for _ in range(4):
            req = urllib.request.Request(url, headers={"User-Agent": ua, "Accept": "text/html,text/plain"})
            try:
                with opener.open(req, timeout=cfg["timeout_s"]) as r:
                    body = r.read(cfg["max_bytes"])
                    status, ctype = r.status, r.headers.get("Content-Type", "")
                    break
            except urllib.error.HTTPError as e:
                if e.code in (301, 302, 303, 307, 308) and e.headers.get("Location"):
                    nxt = urllib.request.urljoin(url, e.headers["Location"])
                    nu = urlparse(nxt)
                    if nu.scheme not in ("http", "https") or (not allow_private and _blocked_host(nu.hostname or "")):
                        return dict(res, status="refused", reason="redirect to disallowed target")
                    url = nxt
                    continue
                if e.code in (401, 403, 429):
                    return dict(res, status="restricted", http=e.code, reason="access restricted/rate-limited; not bypassed")
                return dict(res, status="error", http=e.code)
        else:
            return dict(res, status="error", reason="too many redirects")
    except Exception as e:
        return dict(res, status="error", reason=f"{type(e).__name__}: {e}")
    html = body.decode("utf-8", "replace")
    if CAPTCHA.search(html[:5000]) and len(html) < 20000:
        return dict(res, status="restricted", reason="bot-protection/CAPTCHA page detected; not bypassed")
    title, text = extract(html) if "html" in ctype or "<html" in html[:500].lower() else ("", html)
    h = hashlib.sha256(text.encode()).hexdigest()
    f = st / (hashlib.sha256(url.encode()).hexdigest()[:16] + ".json")
    hist = json.loads(f.read_text()) if f.exists() else []
    prev = hist[-1] if hist else None
    prices = sorted(set(m.group(0).strip() for m in PRICE.finditer(text)))[:40]
    res.update(status="ok", http=status, title=title, content_hash=h[:16], chars=len(text), prices_found=prices,
               first_snapshot=prev is None, changed=(prev is not None and prev["hash"] != h))
    if res["changed"]:
        d = [l for l in difflib.unified_diff(prev["text"].splitlines(), text.splitlines(), lineterm="", n=0) if not l.startswith(("---", "+++", "@@"))]
        res["diff_lines"] = d[:60]
        res["diff_truncated"] = len(d) > 60
        res["prices_before"] = prev.get("prices", [])
    hist.append(dict(ts=iso(), hash=h, text=text[:200_000], prices=prices))
    f.write_text(json.dumps(hist[-keep:]))
    res["history_entries"] = min(len(hist), keep)
    res["note"] = "Facts = what the page text said at checked_at. Anything inferred from it is an estimate."
    return res
