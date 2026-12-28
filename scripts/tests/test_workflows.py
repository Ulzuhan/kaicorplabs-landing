"""The five examples should tell the same story with or without the interactive viewer."""
from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / 'landing/assets/portfolio'
METHODS = {
    'agency': ('manual', 'manual', 'manual'),
    'events': ('manual', 'integrated', 'manual'),
    'direct': ('manual', 'autoCount', 'manual'),
    'business': ('manual', 'manual', 'manual'),
    'tech': ('autoAlert', 'manual', 'confirm'),
    'group': ('manual', 'integrated', 'confirm'),
}


def editions():
    for lang in ('en', 'es', 'fr', 'de'):
        root = ROOT / 'landing' / ('' if lang == 'en' else lang)
        strings = json.loads((ROOT / 'content' / f'{lang}.json').read_text(encoding='utf8'))
        yield lang, root, {k[10:]: v for k, v in strings.items() if k.startswith('portfolio.')}


class Controls(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.buttons = []
        self.slides = {}
        self.ids = []
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if 'id' in data:
            self.ids.append(data['id'])
        if 'data-step' in data:
            self.buttons.append(data)
        if 'data-slide' in data:
            self.slides[data['id']] = data


class WorkflowTests(unittest.TestCase):
    def test_interactive_controls_and_readable_fallback(self):
        for lang, root, p in editions():
            home = (root / 'index.html').read_text(encoding='utf8')
            for name in METHODS.keys() - {'direct'}:
                with self.subTest(lang=lang, case=name):
                    guide = (root / 'workflows' / name / 'index.html').read_text(encoding='utf8')
                    self.assertIn(p[name + 'D'], guide.split('</head>')[0])
                    for html in (guide, home):
                        self.assertEqual(html.count('/portfolio/walkthrough-v1.js'), 1)
                        self.assertNotIn('/portfolio/portfolio-v1.js', html)
                        panel = html.split(f'data-panel="{name}"', 1)[1].split('</article>')[0]
                        steps = panel.split('<ol class="steps">', 1)[1].split('</ol>', 1)[0]
                        captions = panel.split('<div class="step-summary" aria-hidden="true">', 1)[1].split('<div class="choices">', 1)[0]
                        for n in (1, 2, 3):
                            self.assertIn(p[name + str(n)], steps)
                            self.assertIn(p[name + str(n)], captions)
                        self.assertIn(p[name + 'Note'], panel)
                        self.assertNotIn('<form', panel)
                        self.assertNotIn('<iframe', panel)
                        self.assertNotIn('href="https://', panel)
                        self.assertNotIn('src="https://', panel)
            teams = (root / 'for-teams/index.html').read_text(encoding='utf8')
            self.assertIn('/portfolio/planner-v1.js', teams)
            self.assertNotIn('/portfolio/portfolio-v1.js', teams)
            self.assertNotIn('/portfolio/planner-v1.js', home)
            self.assertNotIn('walkthrough-v1.js', (root / 'workflows/index.html').read_text(encoding='utf8'))

    def test_every_control_names_a_unique_panel(self):
        for lang, root, _ in editions():
            for file in [root / 'index.html', *(root / 'workflows').glob('*/index.html')]:
                with self.subTest(lang=lang, page=file.parent.name):
                    dom = Controls(file.read_text(encoding='utf8'))
                    self.assertEqual(len(dom.ids), len(set(dom.ids)))
                    self.assertEqual(len(dom.buttons), 15 if file.parent == root else 3)
                    self.assertEqual(set(dom.slides), {b['aria-controls'] for b in dom.buttons})
                    for button in dom.buttons:
                        self.assertIn('disabled', button)
                        slide = dom.slides[button['aria-controls']]
                        self.assertEqual(button['id'], slide['aria-labelledby'])
                        self.assertEqual(slide['data-slide'], button['data-step'])
                        self.assertEqual('hidden' in slide, button['aria-pressed'] == 'false')

    def test_html_and_text_guides_agree_on_handoffs(self):
        for lang, root, p in editions():
            index = (root / 'llms.txt').read_text(encoding='utf8')
            for name, methods in METHODS.items():
                with self.subTest(lang=lang, case=name):
                    case = 'events' if name == 'direct' else name
                    guide = (root / 'workflows' / case / 'index.html').read_text(encoding='utf8')
                    for number, method in enumerate(methods, 1):
                        label = p[method]
                        step = p[name + str(number)]
                        self.assertIn(unescape(label + ' · ' + step), index)
                        self.assertIn(label + ' · ', guide)
                        self.assertIn(step, guide)
                    self.assertIn(unescape(p[case + 'Note']), index)

    def test_event_routes_and_metrics_stay_separate(self):
        for lang, root, p in editions():
            with self.subTest(lang=lang):
                guide = (root / 'workflows/events/index.html').read_text(encoding='utf8')
                for route, address, metric in (('static', 'go.example/forma', 'clicks'),
                                               ('dynamic', 'qr.example/r/forma', 'scans')):
                    asset = 'forma-' + route + '-v1.svg'
                    self.assertTrue((ASSETS / asset).is_file())
                    self.assertEqual(guide.count('/portfolio/' + asset), 2)
                    self.assertEqual(guide.count(address), 3)
                    self.assertEqual(guide.count('>' + p[metric] + '<'), 2)
                self.assertIn(p['posterPreview'], guide)
                fallback = guide.split('<details class="guide-fallback">')[1].split('</details>')[0]
                for n in (1, 2, 3):
                    self.assertIn(p['direct' + str(n)], fallback)

    def test_expiries_and_balances(self):
        for lang, root, p in editions():
            with self.subTest(lang=lang):
                self.assertIn('72', p['agency2'])
                self.assertIn('24', p['agency3'])
                self.assertIn('24', p['expiry'])
                self.assertIn('#', p['businessNote'])
                self.assertIn('500', p['tech1'])
                self.assertIn('120', p['groupD'])
                self.assertIn('30', p['group3'])
                self.assertIn('0', p['groupPreview'])
                group = (root / 'workflows/group/index.html').read_text(encoding='utf8')
                self.assertIn(p['confirm'] + ' · TripPanel', group)
                self.assertIn(p['integrated'] + ' · TabUp', group)
                self.assertIn(p['groupPreview'], group)

    def test_only_individual_guides_preload_their_cover(self):
        for lang, root, _ in editions():
            with self.subTest(lang=lang):
                home = (root / 'index.html').read_text(encoding='utf8')
                self.assertIn('loading="lazy" src="/assets/portfolio/studio-cut-v1.webp"', home)
                for case, image in [('agency', 'studio-cut-v1.webp'), ('group', 'coron-v2.webp')]:
                    guide = (root / 'workflows' / case / 'index.html').read_text(encoding='utf8')
                    self.assertIn(f'as="image" href="/assets/portfolio/{image}"', guide)
                    self.assertNotIn(f'as="image" href="/assets/portfolio/{image}"', home)
                    self.assertNotIn('studio-original-v1.webp', guide.split('</head>')[0])

    def test_examples_have_no_service_or_persistence_dependency(self):
        source = (ASSETS / 'walkthrough-v1.js').read_text(encoding='utf8')
        self.assertNotRegex(source, r'\b(?:fetch|XMLHttpRequest|sendBeacon|WebSocket|EventSource|'
                                    r'localStorage|sessionStorage|indexedDB|cookie|innerHTML)\b')
