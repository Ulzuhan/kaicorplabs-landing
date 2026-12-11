#!/usr/bin/env python3
"""Verify asset cache-busting ?v= hashes and disallow inline style="" in landing HTML."""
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


def main() -> int:
    expected = {}
    for url, path in ASSETS.items():
        if not path.is_file():
            print(f"MISSING asset file: {path}", file=sys.stderr)
            return 2
        expected[url] = hashlib.sha256(path.read_bytes()).hexdigest()[:8]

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
            if base == "landing" and INLINE_STYLE_RE.search(text):
                errors.append(f"{rel}: inline style=\"...\" is forbidden by style-src 'self'")

    if errors:
        for err in errors:
            print(f"ASSET_CHECK_FAIL {err}", file=sys.stderr)
        return 1
    print("ASSETS_OK", ", ".join(f"{k}?v={v}" for k, v in expected.items()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
