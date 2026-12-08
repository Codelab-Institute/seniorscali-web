#!/usr/bin/env python3
"""Mirror https://seniorscali.co into static files that keep the live URL paths.

- Pages are saved as <path>/index.html, which GitHub Pages and Netlify serve at <path>
  (they 301 /site/nosotros -> /site/nosotros/). "/" becomes a redirect to /site/inicio,
  like the live 302.
- Same-origin assets keep their paths. Refs are rewritten root-absolute, so relative ones
  still work after the move into <path>/index.html.
- Blog images on the old CMS host are downloaded to /img/remote/. Public CDN links
  (jQuery, AOS, Font Awesome, Magnific Popup) and the YouTube embed are left as they are.
- Matomo analytics is removed. The contact form becomes WhatsApp / mailto (assets/js/contact-form.js).

Usage: python3 -I scripts/mirror.py [OUT_DIR]   # default OUT_DIR: the repo root
"""
import html
import pathlib
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ORIGIN = "https://seniorscali.co"
HOSTS = {"seniorscali.co", "www.seniorscali.co"}
START = "/site/inicio"
REMOTE_IMG_HOSTS = {"contents.lncproducciones.com"}
REMOTE_IMG_DIR = "/img/remote/"
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parents[1]

ATTR_RE = re.compile(r'(\b(?:src|href|srcset|poster|data-src|data-bg|data-background)\s*=\s*)(["\'])(.*?)\2', re.I | re.S)
CSS_URL_RE = re.compile(r'url\(\s*(["\']?)([^"\')]+)\1\s*\)', re.I)
CSS_IMPORT_RE = re.compile(r'(@import\s+)(["\'])([^"\']+)\2', re.I)
SKIP = ("#", "mailto:", "tel:", "javascript:", "data:", "about:")

REDIRECT = f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><title>Seniors Hogar y Entretenimiento Gold</title>
<link rel="canonical" href="{ORIGIN}{START}"><meta http-equiv="refresh" content="0; url={START}"></head>
<body><a href="{START}">Ir al inicio</a></body></html>
"""

pages_todo, pages_done = [START], set()
assets_todo, assets_seen = [], {}  # assets_seen: local path -> source url
saved_pages, origin_missing = [], {}  # origin_missing: local path -> error


def fetch(url, attempts=6):
    # The live server drops connections intermittently: pause between requests, retry with backoff.
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (static mirror)"})
    for i in range(attempts):
        time.sleep(0.5)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except urllib.error.HTTPError:
            raise
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if i == attempts - 1:
                raise
            print(f"  retry {i + 1} ({e}) {url}")
            time.sleep(5 * (i + 1))


def local_file(path):
    return OUT / urllib.parse.unquote(path).lstrip("/")


def save(path, data):
    f = local_file(path)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_bytes(data)


def is_page(path):
    return pathlib.PurePosixPath(path).suffix == ""


def rewrite(raw, base, esc):
    """Return what the static copy should reference for one URL, queueing pages/assets it needs."""
    val = html.unescape(raw).strip()
    if not val or val.lower().startswith(SKIP):
        return raw
    u = urllib.parse.urlsplit(urllib.parse.urljoin(base, val))
    if u.scheme not in ("http", "https"):
        return raw
    if u.netloc in HOSTS:
        path = u.path or "/"
        if is_page(path):
            if path not in pages_done:
                pages_todo.append(path)
            return esc(path + (f"#{u.fragment}" if u.fragment else ""))
        assets_todo.append((ORIGIN + path, path))
        return esc(path)
    if u.netloc in REMOTE_IMG_HOSTS:
        local = REMOTE_IMG_DIR + pathlib.PurePosixPath(u.path).name
        assets_todo.append((urllib.parse.urlunsplit(u._replace(fragment="")), local))
        return esc(local)
    return "https:" + raw if val.startswith("//") else raw


def rewrite_attr(m, base):
    if m[1].lower().startswith("srcset"):
        parts = [p.strip().split(None, 1) for p in m[3].split(",") if p.strip()]
        return ", ".join(" ".join([rewrite(p[0], base, html.escape)] + p[1:]) for p in parts)
    return rewrite(m[3], base, html.escape)


def rewrite_css_urls(text, base, esc):
    text = CSS_URL_RE.sub(lambda m: f"url({m[1]}{rewrite(m[2], base, esc)}{m[1]})", text)
    return CSS_IMPORT_RE.sub(lambda m: f"{m[1]}{m[2]}{rewrite(m[3], base, esc)}{m[2]}", text)


def static_contact_form(text):
    # Fail loudly if the live markup changed and a replacement no longer applies.
    for old in ('<form method="post">', 'ENVIAR MENSAJE</button>', "</body>"):
        assert text.count(old) == 1, f"contact form markup changed: {old!r}"
    text = re.sub(r'<input name="__RequestVerificationToken"[^>]*>', "", text)
    text = text.replace('<form method="post">', '<form id="contact-form">')
    text = text.replace(
        'ENVIAR MENSAJE</button>',
        'ENVIAR POR WHATSAPP</button>\n'
        '                                                <button type="submit" class="btn btn-primary btn-contacto" data-via="email">ENVIAR POR CORREO</button>',
    )
    return text.replace("</body>", '<script src="/assets/js/contact-form.js"></script>\n</body>')


def mirror_page(path):
    url = ORIGIN + path
    try:
        text = fetch(url).decode("utf-8")
    except urllib.error.HTTPError as e:
        origin_missing[path] = f"{e.code} {url}"
        return
    text = re.sub(r"<!-- Matomo -->.*?<!-- End Matomo Code -->\s*", "", text, flags=re.S)
    text = re.sub(r'<link[^>]*html\.designingmedia\.com[^>]*>\s*', "", text)  # dead template manifest
    text = ATTR_RE.sub(lambda m: m[1] + m[2] + rewrite_attr(m, url) + m[2], text)
    text = rewrite_css_urls(text, url, html.escape)  # inline style="" and <style> blocks
    if 'name="__RequestVerificationToken"' in text:
        text = static_contact_form(text)
    out = path.rstrip("/") + "/index.html"
    save(out, text.encode("utf-8"))
    saved_pages.append(local_file(out))


def mirror_asset(url, local):
    try:
        data = fetch(url)
    except urllib.error.HTTPError as e:
        origin_missing[local] = f"{e.code} {url}"
        return
    if local.endswith(".css"):
        css = data.decode("utf-8", "surrogateescape")
        data = rewrite_css_urls(css, url, lambda s: s).encode("utf-8", "surrogateescape")
    save(local, data)


def check_links():
    """Every root-absolute src/href in the saved pages must exist in OUT."""
    broken = set()
    for f in saved_pages:
        for m in ATTR_RE.finditer(f.read_text("utf-8")):
            for cand in m[3].split(",") if m[1].lower().startswith("srcset") else [m[3]]:
                v = html.unescape(cand).strip().split(" ")[0].split("#")[0].split("?")[0]
                if v.startswith("/") and not v.startswith("//"):
                    t = local_file(v)
                    if not (t.is_file() or (t / "index.html").is_file()):
                        broken.add(v)
    return sorted(broken)


def main():
    while pages_todo or assets_todo:
        if pages_todo:
            path = pages_todo.pop()
            if path in pages_done:
                continue
            pages_done.add(path)
            if path != "/":  # "/" is written below as a redirect, like the live 302
                print("page ", path)
                mirror_page(path)
        else:
            url, local = assets_todo.pop()
            if local in assets_seen:
                assert assets_seen[local] == url, f"two sources map to {local}: {assets_seen[local]} / {url}"
                continue
            assets_seen[local] = url
            print("asset", local)
            mirror_asset(url, local)
    save("/index.html", REDIRECT.encode("utf-8"))
    save("/.nojekyll", b"")  # GitHub Pages: serve files as-is, no Jekyll build

    print(f"\n{len(saved_pages)} pages, {len(assets_seen)} assets -> {OUT}")
    for msg in origin_missing.values():
        print("  missing on live site too:", msg)
    broken = [v for v in check_links() if v not in origin_missing]
    for v in broken:
        print("  broken local link:", v)
    sys.exit(1 if broken else 0)


if __name__ == "__main__":
    main()
