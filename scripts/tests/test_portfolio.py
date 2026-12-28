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
    def test_secret_retention_is_explained_on_all_privacy_pages(self):
        for lang in LOCALES:
            with self.subTest(lang=lang):
                copy = json.loads((ROOT / 'content' / f'{lang}.json').read_text(encoding='utf8'))
                policy = page(lang, 'privacy')
                secret = policy.split('<details id="secretdrop"', 1)[1].split('</details>', 1)[0]
                for key in ('data', 'policy.read', 'policy.expiry', 'policy.copies', 'policy.legacy'):
                    self.assertIn(copy['secretdrop.' + key], secret)
                self.assertIn('14', copy['secretdrop.policy.legacy'])
                self.assertIn('14', copy['backup.body'])
                self.assertIn(copy['backup.body'], policy)
                self.assertIn(copy['docdrop.data'], policy)
                self.assertIn(copy['secretdrop.data'], page(lang, 'projects/secretdrop'))
                self.assertIn(copy['secretdrop.self'], page(lang, 'projects/secretdrop'))
        summary = (SITE / 'llms.txt').read_text(encoding='utf8')
        self.assertNotIn('The file store has no backup', summary)
        self.assertNotIn('the server holds only ciphertext', summary)
        self.assertIn('pre-deployment backups exclude messages', summary)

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
                fallback = teams.split('<section class="plan-guides"')[1].split('</section>')[0]
                self.assertEqual(fallback.count('data-guide='), len(apps))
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
                    version = 3 if key == 'group' else 2
                    image = f'assets/portfolio/social-{key}-{lang}-v{version}.jpg'
                    if key == 'group':
                        previous = SITE / f'assets/portfolio/social-group-{lang}-v2.jpg'
                        self.assertTrue(previous.is_file())
                        self.assertNotEqual(previous.read_bytes(), (SITE / image).read_bytes())
                    self.assertIn(f'property="og:image" content="https://kaicorplabs.com/{image}"', text)
                    self.assertTrue((SITE / image).is_file())
                    for payload in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text):
                        self.assertTrue(json.loads(payload)['@type'])
