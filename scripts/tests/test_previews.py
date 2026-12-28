"""Local preview checks. No browser, third-party modules or live network."""
from datetime import datetime, timezone
from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import struct
import unittest
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / 'landing'
BASE = 'https://kaicorplabs.com'
LOCALES = {'en': 'en_GB', 'es': 'es_ES', 'fr': 'fr_FR', 'de': 'de_DE'}


class Head(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.meta = {}
        self.links = {}
        self.feed(html.split('</head>')[0])

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'meta' and 'content' in a:
            key = a.get('property') or a.get('name')
            self.meta.setdefault(key, []).append(a['content'])
        if tag == 'link' and a.get('rel') in ('canonical', 'alternate'):
            self.links[a.get('hreflang', 'canonical')] = a['href']


def jpeg_dimensions(data):
    """Read the frame dimensions and skip any variable-length metadata."""
    if data[:2] != b'\xff\xd8' or data[-2:] != b'\xff\xd9':
        raise ValueError('Not a complete JPEG')
    pos = 2
    while pos + 9 < len(data) and data[pos] == 255:
        marker, length = struct.unpack_from('>BH', data, pos + 1)
        if marker in (0xc0, 0xc1, 0xc2):
            height, width = struct.unpack_from('>HH', data, pos + 5)
            return width, height
        if marker == 0xda or length < 2:
            break
        pos += 2 + length
    raise ValueError('Missing JPEG frame')


def webp_dimensions(data):
    if data[:4] != b'RIFF' or data[8:12] != b'WEBP' or int.from_bytes(data[4:8], 'little') != len(data) - 8:
        raise ValueError('Not a complete WebP')
    if data[12:16] == b'VP8 ' and data[23:26] == b'\x9d\x01\x2a':
        return tuple(v & 0x3fff for v in struct.unpack_from('<HH', data, 26))
    if data[12:16] == b'VP8X':
        return tuple(1 + int.from_bytes(data[i:i+3], 'little') for i in (24, 27))
    if data[12:16] == b'VP8L' and data[20] == 0x2f:
        bits = int.from_bytes(data[21:25], 'little')
        return (bits & 0x3fff) + 1, ((bits >> 14) & 0x3fff) + 1
    raise ValueError('Missing WebP frame')


class PreviewTests(unittest.TestCase):
    def test_sitemap_and_sharing(self):
        cards, urls = set(), set()
        today = datetime.now(timezone.utc).date().isoformat()
        for entry in ElementTree.parse(SITE / 'sitemap.xml').getroot():
            url = entry.findtext('{*}loc')
            path = url.removeprefix(BASE + '/')
            lang = path.split('/')[0] or 'en'
            if lang not in LOCALES:
                lang = 'en'
            relative = path if lang == 'en' else path[len(lang) + 1:]
            with self.subTest(url=url):
                self.assertTrue(url.startswith(BASE + '/'))
                self.assertNotIn(url, urls)
                urls.add(url)
                date = entry.findtext('{*}lastmod')
                self.assertEqual(datetime.fromisoformat(date).date().isoformat(), date)
                self.assertLessEqual(date, today)
                html = (SITE / path / 'index.html').read_text(encoding='utf8')
                head = Head(html)
                meta = head.meta
                self.assertIn(f'<html lang="{lang}">', html)
                self.assertEqual(head.links['canonical'], url)
                self.assertEqual(head.links['x-default'], BASE + '/' + relative)
                for code in LOCALES:
                    prefix = '' if code == 'en' else code + '/'
                    self.assertEqual(head.links[code], BASE + '/' + prefix + relative)
                self.assertEqual(meta['og:url'], [url])
                self.assertEqual(meta['og:locale'], [LOCALES[lang]])
                self.assertCountEqual(meta['og:locale:alternate'], [v for k, v in LOCALES.items() if k != lang])
                self.assertEqual(meta['og:site_name'], ['KaiCorp Labs'])
                self.assertEqual(meta['og:title'], [unescape(html.split('<title>')[1].split('</title>')[0])])
                self.assertEqual(meta['og:description'], meta['description'])
                self.assertEqual(meta['twitter:card'], ['summary_large_image'])
                for field in ('title', 'description', 'image', 'image:alt'):
                    values = meta['og:' + field]
                    self.assertEqual(len(values), 1)
                    self.assertTrue(values[0].strip())
                    self.assertEqual(meta['twitter:' + field], values)
                self.assertEqual(meta['og:image:type'], ['image/jpeg'])
                self.assertEqual(meta['og:image:width'], ['1200'])
                self.assertEqual(meta['og:image:height'], ['630'])
                card = meta['og:image'][0]
                self.assertRegex(card, re.escape(BASE) + rf'/assets/(showcase|portfolio)/social-[a-z-]+-{lang}-v\d+\.jpg$')
                self.assertNotIn(card, cards)
                cards.add(card)
                data = (SITE / card.removeprefix(BASE + '/')).read_bytes()
                self.assertEqual(jpeg_dimensions(data), (1200, 630))
                schema = json.loads(html.split('<script type="application/ld+json">')[1].split('</script>')[0])
                self.assertEqual(schema['url'], url)
                self.assertEqual(schema['image'], card)
                self.assertEqual(schema['description'], meta['description'][0])
                if relative.startswith('projects/') and relative != 'projects/':
                    self.assertEqual(schema['@type'], 'SoftwareApplication')
                    for suffix in ('', '-mobile'):
                        slug = relative.split('/')[1]
                        image = f'{BASE}/assets/showcase/{slug}-{lang}-dark{suffix}-v2.webp'
                        self.assertIn(image, schema['screenshot'])
        self.assertEqual(urls, {BASE + '/' + p.relative_to(SITE).as_posix().removesuffix('index.html')
                                for p in SITE.rglob('index.html')})

    def test_desktop_and_mobile_are_local_links(self):
        apps = json.loads((ROOT / 'catalog.json').read_text())['services']
        for lang in LOCALES:
            folder = SITE / ('' if lang == 'en' else lang) / 'projects'
            index = (folder / 'index.html').read_text(encoding='utf8')
            copy = json.loads((ROOT / 'content' / f'{lang}.json').read_text(encoding='utf8'))
            for app in apps:
                key = app['slug']
                with self.subTest(lang=lang, app=key):
                    page = (folder / key / 'index.html').read_text(encoding='utf8')
                    self.assertIn(f'class="source-link" href="https://github.com/Ulzuhan/{key}"', page)
                    for theme in ('dark', 'light'):
                        path = f'/assets/showcase/{key}-{lang}-{theme}'
                        desktop, mobile = path + '-v2.webp', path + '-mobile-v2.webp'
                        small = path + '-720-v2.webp'
                        for src, size in ((desktop, (1440, 966)), (small, (720, 483)), (mobile, (780, 1688))):
                            self.assertEqual(webp_dimensions((SITE / src[1:]).read_bytes()), size)
                        for view in (index, page):
                            self.assertIn(f'href="{mobile}"', view)
                            self.assertNotIn(f'src="{mobile}"', view)
                            self.assertIn(f'src="{desktop}"', view)
                            self.assertIn(f'srcset="{small} 720w, {desktop} 1440w"', view)
                            self.assertIn(f'href="{desktop}"', view)
                            self.assertIn(copy['preview.' + key], unescape(view))
                            self.assertIn(copy[f'show.{key}.alt'], unescape(view))
                            self.assertEqual(view.count('data-format="mobile"'), 1)
                            self.assertEqual(view.count('data-format="desktop"'), 1)
