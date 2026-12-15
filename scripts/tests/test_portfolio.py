"""Public portfolio, privacy boundary and fallback navigation."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / 'landing'
LOCALES = ('en', 'es', 'fr', 'de')
CASES = {
    'agency': 'pixelforge,docdrop',
    'business': 'docdrop,secretdrop',
    'events': 'linkup,qr-forge',
    'group': 'trippanel,tabup',
    'tech': 'statusdrop',
}


def page(lang, path=''):
    return (SITE / ('' if lang == 'en' else lang) / path / 'index.html').read_text(encoding='utf8')


class PortfolioTests(unittest.TestCase):
    def test_static_routes_and_fallbacks(self):
        for lang in LOCALES:
            prefix = '/' if lang == 'en' else f'/{lang}/'
            home = page(lang)
            index = page(lang, 'workflows')
            for case, products in CASES.items():
                with self.subTest(lang=lang, case=case):
                    path = f'workflows/{case}/'
                    target = f'href="{prefix}{path}"'
                    self.assertIn(target, home)
                    self.assertIn(target, index)
                    story = page(lang, path)
                    self.assertEqual(story.count('<h1>'), 1)
                    self.assertEqual(story.count('data-step="'), 3)
                    self.assertEqual(story.count('data-slide="'), 3)
                    plan = f'href="{prefix}for-teams/#case={case}&amp;tools={products}"'
                    self.assertIn(plan, story)
                    self.assertIn(plan, home)
                    self.assertIn(f'data-context="{case}"', page(lang, 'for-teams'))
                    for key in products.split(','):
                        self.assertIn(f'href="{prefix}projects/{key}/"', story)
                        self.assertIn(target, page(lang, 'projects/' + key))

    def test_contact_is_an_optional_plain_link(self):
        apps = json.loads((ROOT / 'catalog.json').read_text())['services']
        for lang in LOCALES:
            with self.subTest(lang=lang):
                teams = page(lang, 'for-teams')
                contact = 'https://hesperialabs.com/' + ('es/' if lang == 'es' else '') + 'company/contact/'
                self.assertEqual(teams.count('hesperialabs.com'), 1)
                self.assertIn(f'rel="noopener noreferrer" href="{contact}"', teams)
                self.assertNotIn('hesperialabs.com', page(lang))
                self.assertNotIn('<form', teams)
                self.assertNotIn('mailto:', teams)
                fallback = teams.split('<noscript>')[1].split('</noscript>')[0]
                for app in apps:
                    key = app['slug']
                    self.assertIn(f'https://github.com/Ulzuhan/{key}#readme', fallback)
                    self.assertIn(f'name="tool" type="checkbox" value="{key}"', teams)

    def test_social_images(self):
        for lang in LOCALES:
            for key in ('home', 'teams', 'workflows', *CASES):
                with self.subTest(lang=lang, key=key):
                    path = {'home': '', 'teams': 'for-teams', 'workflows': 'workflows'}.get(key, f'workflows/{key}')
                    text = page(lang, path)
                    image = f'assets/portfolio/social-{key}-{lang}-v1.jpg'
                    self.assertIn(f'property="og:image" content="https://kaicorplabs.com/{image}"', text)
                    self.assertTrue((SITE / image).is_file())
                    for payload in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text):
                        self.assertTrue(json.loads(payload)['@type'])
