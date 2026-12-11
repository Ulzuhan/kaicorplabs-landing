#!/usr/bin/env python3
"""Verify asset cache-busting ?v= hashes, disallow inline style="", enforce email_off, sitemap, and local asset links."""
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ASSETS = {
    "/assets/site.css": ROOT / "landing/assets/site.css",
    "/assets/theme.js": ROOT / "landing/assets/theme.js",
    "/assets/session.js": ROOT / "landing/assets/session.js",
    "/assets/arveil.css": ROOT / "arveil/assets/arveil.css",
}

REF_RE = re.compile(r'(/assets/(?:site\.css|theme\.js|session\.js|arveil\.css))\?v=([0-9a-f]{8})\b')
UNHASHED_RE = re.compile(r'["\'](/assets/(?:site\.css|theme\.js|session\.js|arveil\.css))["\']')
INLINE_STYLE_RE = re.compile(r'\bstyle="[^"]*"')
LOCAL_ASSET_RE = re.compile(r'(?:href|src)=["\'](/assets/[^"\'?]+)(?:\?[^"\']*)?["\']')
MAILTO_RE = re.compile(r'mailto:')
EMAIL_OFF_RE = re.compile(r'<!--email_off-->.*?<!--/email_off-->', re.S)


def main() -> int:
    expected = {}
    for url, path in ASSETS.items():
        if not path.is_file():
            print(f"MISSING asset file: {path}", file=sys.stderr)
            return 2
        expected[url] = hashlib.sha256(path.read_bytes()).hexdigest()[:8]

    sitemap_path = ROOT / "landing/sitemap.xml"
    rules_path = ROOT / "tests/rules.tsv"
    sitemap_text = sitemap_path.read_text(encoding="utf-8") if sitemap_path.is_file() else ""
    rules_text = rules_path.read_text(encoding="utf-8") if rules_path.is_file() else ""

    errors = []
    for base in ("landing", "arveil"):
        for html in sorted((ROOT / base).rglob("*.html")):
            rel = html.relative_to(ROOT)
            text = html.read_text(encoding="utf-8")
            for match in REF_RE.finditer(text):
                url, got = match.group(1), match.group(2)
                if got != expected[url]:
                    errors.append(f"{rel}: {url}?v={got} != expected ?v={expected[url]}")
            for match in UNHASHED_RE.finditer(text):
                errors.append(f"{rel}: unhashed reference to {match.group(1)}")
            if base == "landing":
                if INLINE_STYLE_RE.search(text):
                    errors.append(f"{rel}: inline style=\"...\" is forbidden by style-src 'self'")
                stripped = EMAIL_OFF_RE.sub("", text)
                if MAILTO_RE.search(stripped):
                    errors.append(f"{rel}: mailto: must be wrapped inside <!--email_off-->...<!--/email_off-->")
                for match in LOCAL_ASSET_RE.finditer(text):
                    asset_rel = match.group(1).lstrip("/")
                    if not (ROOT / "landing" / asset_rel).is_file():
                        errors.append(f"{rel}: missing referenced local asset {match.group(1)}")
                if html.name == "index.html":
                    sub = html.relative_to(ROOT / "landing")
                    url_path = "/" if str(sub) == "index.html" else "/" + sub.parent.as_posix() + "/"
                    loc_tag = f"<loc>https://kaicorplabs.com{url_path}</loc>"
                    if sitemap_text and loc_tag not in sitemap_text:
                        errors.append(f"{rel}: missing {url_path} from landing/sitemap.xml")
                    if rules_text and not re.search(rf"^kaicorplabs\.com\t{re.escape(url_path)}\t200\b", rules_text, re.M):
                        errors.append(f"{rel}: missing row for {url_path} in tests/rules.tsv")

    if errors:
        for err in errors:
            print(f"ASSET_CHECK_FAIL {err}", file=sys.stderr)
        return 1
    print("ASSETS_OK", ", ".join(f"{k}?v={v}" for k, v in expected.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
