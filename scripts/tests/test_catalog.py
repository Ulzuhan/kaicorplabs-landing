"""Keep the localized product, access, example and privacy surfaces in sync."""
from html import unescape
import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]
CATALOG = json.loads((ROOT / 'catalog.json').read_text(encoding='utf8'))
APPS = {app['slug']: app for app in CATALOG['services']}
ORIGIN = CATALOG['base_url']
LOCALES = ('en', 'es', 'fr', 'de')


def base(lang):
    return '/' if lang == 'en' else f'/{lang}/'


def read(lang, file):
    return (ROOT / ('landing' + base(lang)) / file).read_text(encoding='utf8')


def page(lang, route):
    return read(lang, route + 'index.html')


def main(html):
    return unescape(html.split('<main ', 1)[1].split('</main>', 1)[0])


def copy(lang):
    return json.loads((ROOT / 'content' / f'{lang}.json').read_text(encoding='utf8'))


class CatalogTests(unittest.TestCase):
    def test_catalog_structured_data_and_cards(self):
        for lang in LOCALES:
            html = page(lang, 'projects/')
            catalog = main(html)
            schema = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', html)[1])
            self.assertEqual(schema['@type'], 'ItemList')
            self.assertEqual([v['url'] for v in schema['itemListElement']],
                             [ORIGIN + base(lang) + app['project_path'][1:] for app in APPS.values()])
            self.assertEqual(catalog.count('class="tile"'), len(APPS))
            self.assertIn(f'https://games.kaicorplabs.com/?lang={lang}', catalog)
            self.assertIn('https://arveil.kaicorplabs.com' + base(lang), catalog)
            self.assertNotIn('ulzuhan.github.io/arveil/', catalog)
            for key in APPS:
                with self.subTest(lang=lang, product=key):
                    text = copy(lang)
                    self.assertIn(text['portfolio.d_' + key], catalog)
                    self.assertIn(text[key + '.catalog'], catalog)
                    html = page(lang, 'projects/' + key + '/')
                    self.assertIn(text[key + '.catalog'], unescape(html.split('</title>', 1)[0]))
                    self.assertIn(text[key + '.info'], main(html))
                    self.assertIn(text[key + '.use'], main(html))
                    entry = APPS[key]['url'] + APPS[key].get('app_path', '/') + '?lang=' + lang
                    self.assertIn(f'href="{entry}"', main(html))
                    if key != 'trippanel':
                        self.assertIn(f'href="{entry}"', catalog)
                    self.assertIn(text[key + '.self'], main(html))
                    self.assertIn(text['access.installNote'], main(html))
                    self.assertNotIn(':latest', main(html))
                    self.assertRegex(main(html), r'<pre><code>[A-Z_]+=[^<]+</code></pre>')

    def test_private_management_and_public_status_are_distinct(self):
        self.assertEqual(APPS['statusdrop']['access'], 'account')
        for lang in LOCALES:
            with self.subTest(lang=lang):
                panel = f'https://status.kaicorplabs.com/app?lang={lang}'
                status = f'https://status.kaicorplabs.com/?lang={lang}'
                html = main(page(lang, 'projects/statusdrop/'))
                self.assertIn(f'class="btn launch" href="{panel}"', html)
                self.assertIn(f'class="btn discover" href="{status}"', html)
                for view in (main(page(lang, 'projects/')), read(lang, 'llms.txt')):
                    self.assertIn(panel, view)
                    self.assertIn(status, view)

    def test_text_indexes_use_local_routes_and_public_copy(self):
        for lang in LOCALES:
            with self.subTest(lang=lang):
                text = copy(lang)
                summary = read(lang, 'llms.txt')
                self.assertIn(text['approval'], summary)
                for other in LOCALES:
                    self.assertIn(ORIGIN + base(other) + 'llms.txt', summary)
                for key, app in APPS.items():
                    self.assertIn(ORIGIN + base(lang) + app['project_path'][1:], summary)
                    self.assertIn(text['portfolio.d_' + key], summary)
                    self.assertIn(text[key + '.use'], summary)
                    self.assertIn(app['url'] + app.get('app_path', '/') + '?lang=' + lang, summary)
                for key in ('privacy.device', 'identity', 'providers', 'backup', 'rights'):
                    self.assertIn(text[key + '.body'], summary)
                self.assertIn(text['games.copy'], summary)
                self.assertIn('https://arveil.kaicorplabs.com' + base(lang), summary)
                self.assertNotIn('ulzuhan.github.io/arveil/', summary)

    def test_every_privacy_topic_is_localized_and_addressable(self):
        for lang in LOCALES:
            text = copy(lang)
            privacy = main(page(lang, 'privacy/'))
            summary = read(lang, 'llms.txt')
            for key in (*APPS, 'games'):
                with self.subTest(lang=lang, product=key):
                    self.assertEqual(privacy.count(f'<details id="{key}" class="policy">'), 1)
                    section = privacy.split(f'<details id="{key}"', 1)[1].split('</details>', 1)[0]
                    self.assertIn(ORIGIN + base(lang) + 'privacy/#' + key, summary)
                    self.assertIn(text[key + '.summary'], section)
                    self.assertIn(text[key + '.data'], section)
                    self.assertIn(text[key + '.data'], summary)
                    prefix = ('trip' if key == 'trippanel' else key) + '.policy.'
                    topics = [k for k in text if k.startswith(prefix)]
                    self.assertTrue(topics)
                    for topic in topics:
                        heading = text['topic.' + topic.removeprefix(prefix)]
                        self.assertIn('<h3>' + heading + '</h3>', section)
                        self.assertIn(text[topic], section)
                        self.assertIn(text[topic], summary)
            for key, value in [('linkup.policy.history', '180'), ('qr-forge.policy.retention', '365'),
                               ('statusdrop.policy.subscribers', '30'), ('pixelforge.policy.cleanup', '30'),
                               ('games.data', '180')]:
                self.assertIn(value, text[key])
            self.assertIn('TripPanel', text['tabup.policy.bridge'])
            self.assertIn('TabUp', text['trip.policy.expenses'])

    def test_printed_address_is_stable_and_edited_in_linkup(self):
        for lang in LOCALES:
            text = copy(lang)
            self.assertIn('LinkUp', text['portfolio.events3'])
            self.assertIn('QR-Forge', text['portfolio.eventsNote'])
            self.assertIn('QR-Forge', text['portfolio.events2'])
            for path in ('', 'workflows/events/'):
                story = main(page(lang, path)).split('data-panel="events"', 1)[1].split('</article>', 1)[0]
                self.assertEqual(story.count('go.example/forma'), 3)
                self.assertEqual(re.findall(r'class="stagehead"><span class="product" data-id="([^"]+)"', story),
                                 ['linkup', 'qr-forge', 'linkup'])
                self.assertIn(text['portfolio.eventsNote'], story)
                self.assertIn(text['portfolio.eventsNote'], read(lang, 'llms.txt'))
            group = main(page(lang, 'workflows/group/'))
            self.assertIn(text['portfolio.groupNote'], group)
            self.assertIn('TabUp', text['portfolio.group1'])
