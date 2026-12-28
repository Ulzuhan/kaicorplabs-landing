"""Check the public entry links and the HTML contract consumed by the local planner."""
from collections import Counter
from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
TASKS = {
    'agency': 'pixelforge,docdrop', 'events': 'linkup,qr-forge',
    'business': 'docdrop,secretdrop', 'tech': 'statusdrop', 'group': 'trippanel,tabup',
}
TOOLS = sorted({k for case in TASKS.values() for k in case.split(',')} | {'oneleft'})


class Tags(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.nodes = []
        self.feed(html)

    def find(self, tag):
        return [attrs for name, attrs in self.nodes if name == tag]

    def handle_starttag(self, tag, attrs):
        self.nodes.append((tag, dict(attrs)))


def editions():
    for lang in ('en', 'es', 'fr', 'de'):
        root = ROOT / 'landing' / ('' if lang == 'en' else lang)
        copy = json.loads((ROOT / 'content' / f'{lang}.json').read_text(encoding='utf8'))
        html = (root / 'for-teams/index.html').read_text(encoding='utf8')
        yield lang, root, copy, html, Tags(html)


class TeamPlanner(unittest.TestCase):
    def test_cases_and_advice_have_localized_instructions(self):
        for lang, root, copy, html, tags in editions():
            with self.subTest(lang=lang):
                tasks = [b for b in tags.find('button') if 'data-context' in b]
                self.assertEqual({b['data-context']: b['data-tools'] for b in tasks}, TASKS)
                for b in tasks:
                    key = b['data-context']
                    self.assertEqual(b['data-test'], copy['team.test.' + key])
                    self.assertEqual(b['data-note'], copy['team.note.' + key])
                    workflow = (root / 'workflows' / key / 'index.html').read_text(encoding='utf8')
                    self.assertIn('#case=' + key + '&tools=' + TASKS[key], unescape(workflow))
                # The direct variant is set by the interactive walkthrough, not the static link.
                walkthrough = ROOT / 'landing/assets/portfolio/walkthrough-v1.js'
                self.assertIn("'case=events&tools=qr-forge'", walkthrough.read_text(encoding='utf8'))
                self.assertIn(copy['team.test.direct'], unescape(html))
                options = tags.find('option')
                for group, values in [('people', ['unknown', '1-10', '11-50', '51-200', '201+']),
                                      ('environment', ['unknown', 'own', 'cloud'])]:
                    for val in values:
                        expected = copy['team.' + group + '.' + val]
                        self.assertTrue(expected.strip())
                        self.assertIn((val, expected), [(o['value'], o.get('data-advice')) for o in options])

    def test_picker_requirements_and_script_free_guides_match(self):
        for lang, _, copy, html, tags in editions():
            with self.subTest(lang=lang):
                tools = [el for el in tags.find('input') if el.get('name') == 'tool']
                self.assertEqual(sorted(el['value'] for el in tools if el['type'] == 'checkbox'), TOOLS)
                self.assertEqual(sorted(a['data-install'] for a in tags.find('article') if 'data-install' in a), TOOLS)
                guides = [a for a in tags.find('a') if 'data-guide' in a]
                self.assertEqual(Counter(a['data-guide'] for a in guides), Counter(TOOLS * 2))
                for a in guides:
                    self.assertEqual(a['href'], 'https://github.com/Ulzuhan/' + a['data-guide'] + '#readme')
                for key in TOOLS:
                    self.assertIn(copy[key + '.self'], unescape(html))
                self.assertIn(copy['team.fallback'], unescape(html))
                self.assertIn(copy['team.scope'], unescape(html))

    def test_controls_have_unique_targets_and_no_form(self):
        for lang, _, copy, html, tags in editions():
            with self.subTest(lang=lang):
                ids = [a['id'] for _, a in tags.nodes if 'id' in a]
                self.assertEqual(len(ids), len(set(ids)))
                for _, attrs in tags.nodes:
                    for key in ('aria-controls', 'aria-labelledby', 'aria-describedby', 'for'):
                        for target in attrs.get(key, '').split():
                            self.assertIn(target, ids)
                self.assertFalse(tags.find('form'))
                self.assertIn('readonly', next(a for a in tags.find('textarea') if a['id'] == 'plan-text'))
                self.assertIn('planner-v1.js', html)
                self.assertIn('planner-v1.css', html)
                for control in ('team.adjust', 'team.stepBack'):
                    self.assertIn(copy['portfolio.change'].casefold(), copy[control].casefold())

    def test_metadata_and_contact_are_independent_of_the_plan(self):
        for lang, root, copy, _, tags in editions():
            with self.subTest(lang=lang):
                description = copy['meta.teams']
                self.assertIn(description, (root / 'llms.txt').read_text(encoding='utf8'))
                self.assertEqual([m['content'] for m in tags.find('meta')
                                  if m.get('property') == 'og:description'], [description])
                referral = [a for a in tags.find('a') if 'hesperialabs.com' in a.get('href', '')]
                self.assertEqual(len(referral), 1)
                contact = referral[0]
                locale = 'es/' if lang == 'es' else ''
                self.assertEqual(contact['href'], f'https://hesperialabs.com/{locale}company/contact/')
                self.assertEqual(contact['target'], '_blank')
                self.assertTrue({'noreferrer', 'noopener'} <= set(contact['rel'].split()))

    def test_planner_has_no_network_or_persistent_storage_dependency(self):
        src = (ROOT / 'landing/assets/portfolio/planner-v1.js').read_text(encoding='utf8')
        self.assertNotRegex(src, r'\b(fetch|XMLHttpRequest|sendBeacon|WebSocket|localStorage|sessionStorage|indexedDB)\b')
        self.assertNotIn('document.cookie', src)
        self.assertNotIn('innerHTML', src)
        self.assertNotIn('hesperialabs', src)
