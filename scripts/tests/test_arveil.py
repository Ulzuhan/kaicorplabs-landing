"""Regression checks on the checked-in, script-free Arveil site."""
import base64
import json
import re
import unittest
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / "arveil"
ORIGIN = "https://arveil.kaicorplabs.com"
PAGES = {
    "en": ("/", "/install/", "/privacy/"),
    "es": ("/es/", "/es/instalar/", "/es/privacidad/"),
    "fr": ("/fr/", "/fr/install/", "/fr/privacy/"),
    "de": ("/de/", "/de/install/", "/de/privacy/"),
}


def read_page(path):
    return (SITE / path.lstrip("/") / "index.html").read_text(encoding="utf-8")


class ArveilSiteTest(unittest.TestCase):
    def test_public_pages_are_translated_and_discoverable(self):
        sitemap = ElementTree.parse(SITE / "sitemap.xml")
        self.assertCountEqual(
            [node.text for node in sitemap.findall(".//{*}loc")],
            [ORIGIN + path for paths in PAGES.values() for path in paths],
        )
        for lang, paths in PAGES.items():
            copy = json.loads((ROOT / "navigation/arveil" / f"{lang}.json").read_text(encoding="utf-8"))
            for index, path in enumerate(paths):
                with self.subTest(path=path):
                    page = read_page(path)
                    self.assertIn(f'<html lang="{lang}">', page)
                    self.assertNotIn("noindex", page)
                    self.assertNotIn("undefined", page)
                    self.assertNotRegex(page, r"<script(?! type=\"application/ld\+json\")")
                    self.assertIn(copy[("headline", "installTitle", "privacyTitle")[index]], page)
                    self.assertIn(f'<link rel="canonical" href="{ORIGIN}{path}">', page)
                    for other, translations in PAGES.items():
                        self.assertIn(f'hreflang="{other}" href="{ORIGIN}{translations[index]}"', page)
                        self.assertIn(f'hreflang="{other}" href="{translations[index]}"', page)
                    self.assertIn(f'hreflang="x-default" href="{ORIGIN}{PAGES["en"][index]}"', page)
                    image = re.search(r'property="og:image" content="([^"]+)"', page)[1]
                    self.assertTrue(image.startswith(ORIGIN + "/assets/img/og-" + lang + "-"))
                    self.assertTrue((SITE / image.removeprefix(ORIGIN + "/")).is_file())
                    for target, anchor in re.findall(r'<a\b[^>]*\bhref="(/[^"#]*)?#([^"]+)"', page):
                        self.assertIn(f'id="{anchor}"', read_page(target or path))
                    self.assertNotRegex(page, r'<pre(?! tabindex="0")')

    def test_downloads_match_current_release(self):
        feed = json.loads((SITE / "updates/clients-beta.json").read_text(encoding="utf-8"))
        platforms = json.loads(base64.urlsafe_b64decode(feed["payload"] + "=="))["platforms"]
        routes = (ROOT / "nginx/arveil/descargas.conf").read_text(encoding="utf-8")
        for name in ("android", "macos"):
            item = platforms[name + "-arm64"]
            self.assertIn("/download/" + name + " { return 302 " + item["url"] + ";", routes)
            self.assertIn("/download/notes { return 302 " + item["notes_url"] + ";", routes)
            for home, guide, _ in PAGES.values():
                page = read_page(home)
                self.assertIn(f'href="/download/{name}"', page)
                self.assertIn(f'href="{guide}#{name}"', page)
                self.assertIn(item["sha256"], page)

    def test_app_links_are_private_and_multilingual(self):
        for kind in ("join", "link", "contact"):
            page = read_page("/" + kind)
            self.assertIn('<meta name="robots" content="noindex">', page)
            self.assertIn('<meta name="referrer" content="no-referrer">', page)
            self.assertEqual(re.findall(r'<script[^>]*>', page), ['<script src="/assets/abrir.js">'])
            self.assertNotIn('href="https:', page)
            self.assertNotIn('src="https:', page)
            for lang, (_, guide, _) in PAGES.items():
                self.assertIn(f'<section lang="{lang}" data-lang', page)
                self.assertIn(f'data-open href="{guide}"', page)
