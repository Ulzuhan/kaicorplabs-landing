#!/usr/bin/env python3
"""Sincroniza navegación, pie, sitemap y hashes ?v= desde catalog.json."""
import argparse
import datetime
import hashlib
import html
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSETS = {
    "/assets/site.css": "landing/assets/site.css",
    "/assets/theme.js": "landing/assets/theme.js",
    "/assets/session.js": "landing/assets/session.js",
    "/assets/arveil.css": "arveil/assets/arveil.css",
}
SWITCHER_RE = re.compile(r'<ul class="kc-switcher-list">\n.*?\n      </ul>', re.S)
FOOTER_SERVICES_RE = re.compile(r'<div>\n        <h3>Services</h3>\n        <ul>\n.*?\n        </ul>\n      </div>', re.S)
ASSET_VER_RE = re.compile(r'(/assets/(?:site\.css|theme\.js|session\.js|arveil\.css))\?v=[0-9a-f]{8}\b')
SITEMAP_LOC_RE = re.compile(r'<url><loc>([^<]+)</loc><lastmod>([^<]+)</lastmod></url>')


def load_catalog(root=ROOT):
    data = json.loads((root / "catalog.json").read_text(encoding="utf-8"))
    if data.get("schema") != 1 or not isinstance(data.get("services"), list):
        raise ValueError("catalog.json inválido")
    return data


def asset_hashes(root=ROOT):
    out = {}
    for url, rel in ASSETS.items():
        path = root / rel
        if not path.is_file():
            raise FileNotFoundError(f"Falta asset {rel}")
        out[url] = hashlib.sha256(path.read_bytes()).hexdigest()[:8]
    return out


def render_switcher_list(catalog):
    items = [
        f'        <li><a href="{html.escape(s["url"], quote=True)}" class="kc-switcher-link">'
        f'<span class="kc-switcher-meta"><span>{html.escape(s["name"])}</span>'
        f'<span class="kc-switcher-desc">{html.escape(s["desc"])}</span></span></a></li>'
        for s in catalog["services"] if s.get("in_switcher")
    ]
    return '<ul class="kc-switcher-list">\n' + "\n".join(items) + "\n      </ul>"


def render_footer_services(catalog):
    items = [
        f'          <li><a class="link" href="{html.escape(s["url"], quote=True)}">{html.escape(s["name"])}</a></li>'
        for s in catalog["services"] if s.get("in_footer")
    ]
    return '<div>\n        <h3>Services</h3>\n        <ul>\n' + "\n".join(items) + "\n        </ul>\n      </div>"


def git_lastmod(root, rel_path):
    try:
        status = subprocess.run(
            ["git", "-C", str(root), "status", "--porcelain", "--", rel_path],
            capture_output=True, text=True, check=False,
        )
        if status.returncode == 0 and status.stdout.strip():
            return datetime.date.today().isoformat()
        log = subprocess.run(
            ["git", "-C", str(root), "log", "-1", "--format=%cs", "--", rel_path],
            capture_output=True, text=True, check=False,
        )
        if log.returncode == 0 and log.stdout.strip():
            return log.stdout.strip()
    except OSError:
        pass
    return datetime.date.today().isoformat()


def sync_sitemap(root, sitemap_path, write):
    existing = sitemap_path.read_text(encoding="utf-8")
    by_loc = dict(SITEMAP_LOC_RE.findall(existing))
    expected_entries = []
    for page in sorted((root / "landing").rglob("index.html")):
        rel = page.relative_to(root / "landing")
        url_path = "/" if str(rel) == "index.html" else "/" + rel.parent.as_posix() + "/"
        loc = f"https://kaicorplabs.com{url_path}"
        lastmod = by_loc.get(loc) or git_lastmod(root, f"landing/{rel.as_posix()}")
        expected_entries.append((loc, lastmod))
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, lastmod in expected_entries:
        lines.append(f"  <url><loc>{loc}</loc><lastmod>{lastmod}</lastmod></url>")
    lines.append("</urlset>")
    rendered = "\n".join(lines) + "\n"
    if rendered != existing:
        if write:
            sitemap_path.write_text(rendered, encoding="utf-8")
        return [sitemap_path.relative_to(root).as_posix()]
    return []


def sync(root=ROOT, *, write=False):
    catalog = load_catalog(root)
    hashes = asset_hashes(root)
    switcher = render_switcher_list(catalog)
    footer = render_footer_services(catalog)
    changed = []

    for base in ("landing", "arveil"):
        base_dir = root / base
        if not base_dir.is_dir():
            continue
        for page in sorted(base_dir.rglob("*.html")):
            original = page.read_text(encoding="utf-8")
            updated = original
            if base == "landing":
                if SWITCHER_RE.search(updated):
                    updated = SWITCHER_RE.sub(switcher, updated, count=1)
                if FOOTER_SERVICES_RE.search(updated):
                    updated = FOOTER_SERVICES_RE.sub(footer, updated, count=1)
            updated = ASSET_VER_RE.sub(lambda m: f"{m.group(1)}?v={hashes[m.group(1)]}", updated)
            if updated != original:
                if write:
                    page.write_text(updated, encoding="utf-8")
                changed.append(page.relative_to(root).as_posix())

    sitemap_path = root / "landing" / "sitemap.xml"
    if sitemap_path.is_file():
        changed.extend(sync_sitemap(root, sitemap_path, write))
    return changed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    changed = sync(ROOT, write=args.write)
    if args.check and changed:
        for path in changed:
            print(f"BUILD_SITE_DRIFT {path}", file=sys.stderr)
        return 1
    print("BUILD_SITE_OK" if not changed else "BUILD_SITE_UPDATED " + ",".join(changed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
