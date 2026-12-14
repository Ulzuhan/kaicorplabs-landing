#!/usr/bin/env python3
"""Check the pages of both hosts (landing/ and arveil/) against what nginx serves.

- Every ?v= hash matches its file, and no versioned asset is linked without one.
- No inline style: neither a style attribute (double or single quotes) nor a <style> block.
  Both hosts send `style-src 'self'`, so the browser would drop them.
- Every mailto: is inside <!--email_off-->…<!--/email_off-->.
- Every local /assets/ link exists in that host's directory.
- Every index.html is in its host's sitemap (unless it is noindex) and has a 200 row in
  tests/rules.tsv.
"""
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ASSETS = {
    "/assets/site.css": ROOT / "landing/assets/site.css",
    "/assets/theme.js": ROOT / "landing/assets/theme.js",
    "/assets/nav.js": ROOT / "landing/assets/nav.js",
    "/assets/nav.css": ROOT / "landing/assets/nav.css",
    "/assets/session.js": ROOT / "landing/assets/session.js",
    "/assets/arveil.css": ROOT / "arveil/assets/arveil.css",
}

# Each directory is a virtual host, with its own sitemap and its own rows in tests/rules.tsv.
HOSTS = {
    "landing": "kaicorplabs.com",
    "arveil": "arveil.kaicorplabs.com",
}

REF_RE = re.compile(r'(/assets/(?:site\.css|theme\.js|nav\.js|nav\.css|session\.js|arveil\.css))\?v=([0-9a-f]{8})\b')
UNHASHED_RE = re.compile(r'["\'](/assets/(?:site\.css|theme\.js|nav\.js|nav\.css|session\.js|arveil\.css))["\']')
INLINE_STYLE_RE = re.compile(r'<[a-zA-Z][^>]*\sstyle\s*=\s*["\']', re.I)
STYLE_TAG_RE = re.compile(r'<style\b', re.I)
LOCAL_ASSET_RE = re.compile(r'(?:href|src)\s*=\s*["\'](/assets/[^"\'?#]+)(?:[?#][^"\']*)?["\']', re.I)
MAILTO_RE = re.compile(r'mailto:', re.I)
EMAIL_OFF_RE = re.compile(r'<!--email_off-->.*?<!--/email_off-->', re.S)
NOINDEX_RE = re.compile(r'<meta\s+name=["\']robots["\']\s+content=["\'][^"\']*\bnoindex\b', re.I)


def page_errors(base, rel, text, expected, sitemap_text, rules_text):
    errors = []
    for match in REF_RE.finditer(text):
        url, got = match.group(1), match.group(2)
        if got != expected[url]:
            errors.append(f"{rel}: {url}?v={got} != expected ?v={expected[url]}")
    for match in UNHASHED_RE.finditer(text):
        errors.append(f"{rel}: unhashed reference to {match.group(1)}")
    if INLINE_STYLE_RE.search(text):
        errors.append(f"{rel}: inline style attribute is forbidden by style-src 'self'")
    if STYLE_TAG_RE.search(text):
        errors.append(f"{rel}: <style> block is forbidden by style-src 'self'; use the stylesheet")
    if MAILTO_RE.search(EMAIL_OFF_RE.sub("", text)):
        errors.append(f"{rel}: mailto: must be wrapped inside <!--email_off-->...<!--/email_off-->")
    for match in LOCAL_ASSET_RE.finditer(text):
        if not (ROOT / base / match.group(1).lstrip("/")).is_file():
            errors.append(f"{rel}: missing referenced local asset {match.group(1)}")

    if rel.endswith("index.html"):
        host = HOSTS[base]
        sub = Path(rel).relative_to(base)
        url_path = "/" if str(sub) == "index.html" else "/" + sub.parent.as_posix() + "/"
        if sitemap_text and not NOINDEX_RE.search(text) and f"<loc>https://{host}{url_path}</loc>" not in sitemap_text:
            errors.append(f"{rel}: missing {url_path} from {base}/sitemap.xml")
        if rules_text and not re.search(rf"^{re.escape(host)}\t{re.escape(url_path)}\t200\b", rules_text, re.M):
            errors.append(f"{rel}: missing row for {host} {url_path} in tests/rules.tsv")
    return errors


def main() -> int:
    expected = {}
    for url, path in ASSETS.items():
        if not path.is_file():
            print(f"MISSING asset file: {path}", file=sys.stderr)
            return 2
        expected[url] = hashlib.sha256(path.read_bytes()).hexdigest()[:8]

    rules_path = ROOT / "tests/rules.tsv"
    rules_text = rules_path.read_text(encoding="utf-8") if rules_path.is_file() else ""

    errors = []
    pages = 0
    for base in HOSTS:
        base_dir = ROOT / base
        if not base_dir.is_dir():
            errors.append(f"{base}/: directory missing")
            continue
        sitemap_path = base_dir / "sitemap.xml"
        sitemap_text = sitemap_path.read_text(encoding="utf-8") if sitemap_path.is_file() else ""
        for html in sorted(base_dir.rglob("*.html")):
            rel = html.relative_to(ROOT).as_posix()
            errors.extend(page_errors(base, rel, html.read_text(encoding="utf-8"), expected, sitemap_text, rules_text))
            pages += 1

    if errors:
        for err in errors:
            print(f"ASSET_CHECK_FAIL {err}", file=sys.stderr)
        return 1
    print(f"ASSETS_OK {pages} pages;", ", ".join(f"{k}?v={v}" for k, v in expected.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
