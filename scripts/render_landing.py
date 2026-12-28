"""Static pages for the public KaiCorp site. All visitor-facing copy lives in content/."""
import hashlib
import json
import re
from pathlib import Path
from html import escape, unescape
from urllib.parse import quote

from commercial import STEPS, CASES, CASE_PATHS, PORTFOLIO, GITHUB, Portfolio

HEADER = Path(__file__).with_name("header.html").read_text(encoding="utf8")
LOCALES = {"en": "en_GB", "es": "es_ES", "fr": "fr_FR", "de": "de_DE"}
LANGUAGES = {"en": "English", "es": "Español", "fr": "Français", "de": "Deutsch"}
ACCOUNT = "https://account.kaicorplabs.com"
ART = "/assets/studio"
PAGES = {"home": "/", "tools": "/projects/", "workflows": "/workflows/",
         "teams": "/for-teams/", "about": "/about/", "account": "/account/",
         "privacy": "/privacy/"}


# One illustrative variable per product. Never present an unpinned pull as an installation.
SETTINGS = {
    "trippanel": "TRIPPANEL_REQUIRE_EXISTING_DB=1",
    "tabup": "TABUP_DATA_DIR=/data",
    "docdrop": "DOCDROP_MAX_FILE_BYTES=10737418240",
    "secretdrop": "SECRETDROP_STORE_DIR=/data",
    "linkup": "LINKUP_PUBLIC_HOST=go.example.com",
    "qr-forge": "QRFORGE_PUBLIC_URL=https://qr.example.com",
    "pixelforge": "PIXELFORGE_MAX_JOBS=1",
    "statusdrop": "STATUSDROP_PUBLIC_URL=https://status.example.com",
    "oneleft": "ONELEFT_ORIGIN=https://library.example.com",
}
SHARED_PRIVACY = ('privacy.device', 'identity', 'providers', 'backup', 'rights')

SHOW_ASSETS = "/assets/showcase"
STORY_ICONS = {
    'trippanel': ('ticket', 'clock', 'download'),
    'docdrop': ('upload', 'clock', 'inbox'),
    'qr-forge': ('qr', 'link', 'chart'),
    'secretdrop': ('lock', 'clock', 'link'),
    'linkup': ('filter', 'link', 'chart'),
    'pixelforge': ('photo', 'split', 'download'),
    'tabup': ('receipt', 'chart', 'payment'),
    'statusdrop': ('pulse', 'clock', 'signal'),
    'oneleft': ('inbox', 'link', 'filter'),
}


def glyph(symbol):
    paths = {
        'phone': 'M8 2h8a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2zm3 17h2',
        'desktop': 'M4 3h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2zm8 14v4m-4 0h8',
        'lock': 'M5 10h14v11H5zM8 10V7a4 4 0 1 1 8 0v3m-4 5v2',
        'filter': 'M3 4h18l-7 8v6l-4 2v-8z',
        'photo': 'M3 4h18v16H3zM3 17l6-6 4 4 3-3 5 5M16 8a1 1 0 1 0 0 .1',
        'split': 'M12 2v20M8 5H3v14h5M16 5h5v14h-5M6 12h2m8 0h2',
        'receipt': 'M5 21V3l3 2 4-2 4 2 3-2v18l-3-2-4 2-4-2zM9 9h6m-6 5h4',
        'payment': 'M3 5h18v14H3zM3 10h18M7 15h3',
        'pulse': 'M2 12h5l3-9 4 18 3-9h5',
        'signal': 'M4 12a8 8 0 0 1 16 0M1 12a11 11 0 0 1 22 0M12 15a3 3 0 1 1 0-6 3 3 0 1 1 0 6M12 15v7',
        'expand': 'M8 4H4v4m12-4h4v4M4 16v4h4m12-4v4h-4',
        'original': 'M14 3h7v7m0-7L10 14M9 5H5a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4',
        'zoom': 'M18 10a8 8 0 1 1-16 0 8 8 0 1 1 16 0zm-2 6 6 6m-12-8V6m-4 4h8',
        'close': 'M6 6l12 12M6 18 18 6',
        'ticket': 'M3 5h18v5a2 2 0 0 0 0 4v5H3v-5a2 2 0 0 0 0-4zM15 5v2m0 4v2m0 4v2',
        'clock': 'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0M12 7v5l3 2',
        'download': 'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
        'upload': 'M12 15V3m-5 5 5-5 5 5M4 15v5h16v-5',
        'inbox': 'M3 13l3-9h12l3 9v7H3zM3 13h5l2 3h4l2-3h5',
        'qr': 'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h2v3m5-3v2m-7 5h1m5-2v2h-1',
        'link': 'M10 13a5 5 0 0 0 7 .3l3-3a5 5 0 0 0-7-7L11 5m3 6a5 5 0 0 0-7-.3l-3 3a5 5 0 0 0 7 7l2-2',
        'chart': 'M3 3v18h18M8 16v-4m5 4V6m5 10V9',
    }
    return (f'<svg class="icon" viewBox="0 0 24 24" aria-hidden="true" fill="none" '
            f'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="{paths[symbol]}"/></svg>')


def local(lang, path):
    return path if lang == "en" else f"/{lang}{path}"


def icon(name):
    return f'<svg class="icon" width="20" height="20" aria-hidden="true"><use href="{ART}/icons-v1.svg#{name}"/></svg>'


def badge(slug):
    glyph = 'tp' if slug == 'trippanel' else icon(slug)
    return f'<span class="badge {slug}" aria-hidden="true">{glyph}</span>'


def art(slug):
    ext = "svg" if slug in ("trippanel", "oneleft") else "webp"
    return f'<div class="art {slug}"><img alt="" loading="lazy" decoding="async" fetchpriority="low" src="{ART}/{slug}-v1.{ext}"></div>'


def mark():
    return (f'<span class="mark" aria-hidden="true"><span class="kc-ribbon">'
            f'<img src="{ART}/k-ribbon-v1.svg" alt="" fetchpriority="high"></span></span>')


def contact(text, subject=""):
    query = "?subject=" + quote(subject) if subject else ""
    return f'<!--email_off--><a class="btn primary" href="mailto:contact@kaicorplabs.com{query}">{text} {icon("arrow")}</a><!--/email_off-->'


def block(title, body):
    return f'<article class="panel"><h2>{title}</h2><p>{body}</p></article>'


def intro(label, title, desc=""):
    body = f'<p class="lede">{desc}</p>' if desc else ''
    return f'<div class="intro"><p class="eyebrow">{label}</p><h1>{title}</h1>{body}</div>'


def read_copy(root, lang):
    raw = json.loads((root / 'content' / f'{lang}.json').read_text(encoding='utf8'))
    if not all(isinstance(t, str) and t.strip() for t in raw.values()):
        raise ValueError(f"Empty or invalid translation in {lang}")
    return {k: escape(v) for k, v in raw.items()}


class Site(Portfolio):
    def __init__(self, catalog, lang, text):
        self.lang = lang
        self.t = text
        self.apps = {s["slug"]: s for s in catalog["services"]}
        self.public_links = catalog["public_links"]
        self.base = catalog["base_url"]
        self.paths = {**PAGES, **CASE_PATHS, **{k: s["project_path"] for k, s in self.apps.items()}}

    def url(self, key):
        return local(self.lang, self.paths[key])

    def service_link(self, service):
        if "app_path" in service:
            return service["url"] + service["app_path"] + "?lang=" + self.lang
        return service["url"]

    def public_status(self):
        return self.apps["statusdrop"]["url"] + "/?lang=" + self.lang

    def launch_url(self, key):
        app = self.apps[key]
        return app["url"] + app.get("app_path", "/") + "?lang=" + self.lang

    def trip_demo(self):
        return self.apps["trippanel"]["url"] + "/demo?lang=" + self.lang

    def library_directory(self):
        return self.apps["oneleft"]["url"] + "/?page=directory&amp;lang=" + self.lang

    def games_url(self):
        return self.service_link(next(link for link in self.public_links if link['slug'] == 'games'))

    def arveil_url(self, privacy=False):
        path = ('/privacidad/' if self.lang == 'es' else '/privacy/') if privacy else '/'
        return 'https://arveil.kaicorplabs.com' + local(self.lang, path)

    def launch_label(self, key):
        if key == 'statusdrop':
            return self.t['statusdrop.open']
        return self.t['open'].replace('{name}', escape(self.apps[key]['name']))

    def header(self, page):
        t = self.t
        links = []
        for key in ("tools", "workflows", "teams", "about"):
            current = ' aria-current="page"' if page == key else (
                ' aria-current="true"' if (key == "tools" and page in self.apps) or (key == "workflows" and page in CASES) else '')
            links.append(f'<a href="{self.url(key)}"{current}>{t[key]}</a>')
        links.insert(1, f'<a href="https://games.kaicorplabs.com/?lang={self.lang}">Games</a>')
        nav = '\n      '.join(links)
        path = self.paths.get(page, "/")
        account = f"{ACCOUNT}/entrar?lang={self.lang}"
        slots = {
            "lang": self.lang.upper(), "locale": self.lang, "labs": self.url("home"), "brand": self.url("home"),
            "account": account, "status": self.public_status(),
            "sections": f'<nav class="primary-nav" aria-label="{t["navigation"]}">{nav}</nav>',
            "actions": f'<div data-session><a class="sign-in" href="{account}" aria-label="{t["loginLabel"]}">{icon("user")}<span>{t["loginLabel"]}</span></a></div>',
        }
        for lang in LANGUAGES:
            slots["loc:" + lang] = local(lang, path)
            slots["selected:" + lang] = ' aria-current="page"' if lang == self.lang else ""
        for slug, service in self.apps.items():
            if service["in_switcher"]:
                slots["app:" + slug] = escape(self.service_link(service))
        for service in self.public_links:
            slots["app:" + service["slug"]] = escape(self.service_link(service))
        def fill(match):
            key = match[1]
            return t[key[6:]] if key.startswith("label:") else slots[key]
        return f'<a class="skip" href="#main">{t["skip"]}</a>\n' + re.sub(r"@@(.*?)@@", fill, HEADER)

    def footer(self):
        t = self.t
        services = '\n'.join(
            f'          <li><a class="link" href="{escape(self.service_link(s))}">{escape(s["name"])}</a></li>'
            for s in self.apps.values() if s["in_footer"])
        return f'''<footer class="wrap">
  <a href="{self.url("home")}">© 2026 KaiCorp Labs</a>
  <details class="service-list">
    <summary>{t["services"]} {icon("next")}</summary>
    <div class="popover"><div>
        <h3>{t["services"]}</h3>
        <ul>
{services}
        </ul>
      </div></div>
  </details>
  <a href="{self.url("about")}">{t["about"]}</a>
  <a href="{self.url("privacy")}">{t["privacy"]}</a>
  <a href="{self.public_status()}">{icon("statusdrop")} {t["status"]}</a>
  <a href="{GITHUB}">{icon("github")} GitHub</a>
</footer>'''

    def showcase_frame(self, key, priority=True, *, story=False):
        t, app = self.t, self.apps[key]
        name = escape(app['name'])
        alt = t[f'show.{key}.alt']
        bar = t['preview.sample'] if key == 'statusdrop' else app['host']
        previews, phones = [], []
        # "auto" uses the laid-out width on browsers that support lazy sizes.
        # Keep explicit fallbacks for the separate story and catalogue grids.
        sizes = ("auto, (max-width: 800px) 82vw, (max-width: 1400px) 46vw, 600px"
                 if story else "auto, (max-width: 775px) 92vw, (max-width: 1420px) 61vw, 860px")
        for mode in ('dark', 'light'):
            path = f"{SHOW_ASSETS}/{key}-{self.lang}-{mode}"
            desktop, mobile = path + '-v2.webp', path + '-mobile-v2.webp'
            # Lazy loading lets the selected theme win before the first request.
            # Phone images are ordinary links and load only on demand.
            priority_hint = ' fetchpriority="high"' if priority else ''
            previews.append(f"""<a class="capture capture-{mode}" href="{desktop}" aria-label="{t["show.zoom"]} · {bar}">
          <span class="chrome" aria-hidden="true"><i></i>{bar}{glyph("expand")}</span>
          <img width="1440" height="966" loading="lazy"{priority_hint} src="{desktop}"
               srcset="{path}-720-v2.webp 720w, {desktop} 1440w" sizes="{sizes}" alt="{alt}">
        </a>""")
            phones.append(f"""<a class="phone-link phone-{mode}" href="{mobile}" aria-label="{t["preview.phone"]} · {name}">
          {glyph("phone")}{t["preview.phone"]}</a>""")
        frame = '<div class="device">' + ''.join(previews) + '</div>'
        if story:
            frame = '<div class="scenery">' + frame + '</div>'
        return f"""<figure class="demo-shot" data-app="{name}">
      {frame}
      <figcaption><span class="sample-copy"><strong>{t["preview.example"]}</strong> {t["preview."+key]}</span>
        {''.join(phones)}</figcaption>
    </figure>"""

    def lightbox(self):
        t = self.t
        return f"""<dialog class="magnify" aria-labelledby="preview-title">
    <div class="zoom-bar">
      <span id="preview-title"></span>
      <div class="formats" role="group" aria-label="{t['preview.views']}">
        <button type="button" data-format="desktop" aria-pressed="true">{glyph('desktop')}{t['preview.desktop']}</button>
        <button type="button" data-format="mobile" aria-pressed="false">{glyph('phone')}{t['preview.mobile']}</button>
      </div>
      <a href="{self.url("tools")}" target="_blank" rel="noopener" aria-label="{t['show.full']}" title="{t['show.full']}">{glyph("original")}</a>
      <button type="button" data-close autofocus aria-label="{t["close"]}">{glyph("close")}</button>
    </div>
    <div class="image-scroll" tabindex="0" role="region" aria-label="{t['show.zoom']}"><img alt=""></div>
    <div class="image-scale">
      <span>{t['preview.pan']}</span>
      <button type="button" data-fit>
        <span>{glyph('expand')}{t['preview.fit']}</span>
        <span>{glyph('zoom')}{t['preview.zoom']}</span>
      </button>
    </div>
    <div class="image-error" hidden><p role="alert">{t['preview.error']}</p><button type="button">{t['preview.retry']}</button></div>
  </dialog>"""

    def product_actions(self, key):
        t = self.t
        label = self.launch_label(key)
        url = self.launch_url(key)
        primary = (f'<a class="btn launch" href="{self.trip_demo()}">{t["show.demo"]} {icon("arrow")}</a>'
                   if key == "trippanel" else f'<a class="btn launch" href="{url}">{label} {icon("arrow")}</a>')
        if key == "trippanel":
            secondary = f'<a class="btn discover" href="{url}">{label} {icon("arrow")}</a>'
        elif key == "statusdrop":
            secondary = f'<a class="btn discover" href="{self.public_status()}">{t["statusdrop.public"]} {icon("arrow")}</a>'
        else:
            secondary = f'<a class="btn discover" href="#install">{t["show.deploy"]} {icon("server")}</a>'
        source = (f'<a class="source-link" href="{GITHUB}/{key}" aria-label="{t["preview.code"]} · {escape(self.apps[key]["name"])} · GitHub">'
                  f'{icon("github")} {t["preview.code"]}</a>')
        return f'<div class="actions">{primary}{secondary}{source}</div>'

    def product(self, key):
        t, app = self.t, self.apps[key]
        repo = f'{GITHUB}/{key}'
        related = ''.join(
            f'<a class="back" href="{self.url(case)}">{icon("flow")} {self.copy[case+"H"]}</a>'
            for case, tools in CASES.items() if key in tools
        )
        if key == 'oneleft':
            related = f'<a class="back" href="{self.library_directory()}">{t["oneleft.directory"]} {icon("arrow")}</a>'
        status = t['preview'] if app['status'] == 'preview' else t['hosted']
        access = t[key + '.use']
        install_link = ''
        if key == 'statusdrop':
            status = t['access.managed']
            access = t['public.info'] + ' ' + access
            install_link = f'<a href="#install">{t["show.deploy"]} {icon("server")}</a>'
        name = escape(app['name'])
        points = []
        for i, symbol in enumerate(STORY_ICONS[key], 1):
            ref = f'show.{key}.{i}'
            points.append(f'<article>{glyph(symbol)}<h2>{t[ref]}</h2><p>{t[ref + ".info"]}</p></article>')
        deployment = ''
        if key not in ('trippanel', 'oneleft'):
            deployment = f'<a href="{repo}/blob/main/DEPLOYMENT.md">{t["access.deploy"]} {icon("arrow")}</a>'
        return f'''<div class="product-story {key}">
  <a class="back" href="{self.url('tools')}">{icon("right")} {t["show.catalog"]}</a>
  <section class="story-top">
    <div class="story-copy">
      <div class="identity">{badge(key)} {name} <span class="tag">{status}</span></div>
      <h1>{t[key+".first"]} <span>{t[key+".last"]}</span></h1>
      <p class="lede">{t[key+".info"]}</p>
      {self.product_actions(key)}
    </div>
    {self.showcase_frame(key, story=True)}
  </section>
  <section class="benefits" aria-label="{t["details"]}">
    {"".join(points)}
  </section>
  <section class="story-info">
    <div><h2>{t["show.access"]}</h2>
      <p>{access}</p>
      <div class="setup-links access-links">
        <a href="{self.url('account')}">{t["access.apply"]} {icon("right")}</a>{install_link}
      </div>
      <details><summary>{t["privacy"]} {icon("next")}</summary>
        <p>{t[key+".data"]}</p><a href="{self.url("privacy")}#{key}">{t["privacy.details"]} {icon("right")}</a>
      </details>
    </div>
    <div id="install"><h2>{t["self"]}</h2>
      <p>{t[key+".self"]}</p>
      <details><summary>{t["access.example"]} {icon("next")}</summary>
        <pre><code>{escape(SETTINGS[key])}</code></pre><p>{t["access.installNote"]}</p>
      </details>
      <div class="setup-links"><a href="{repo}#readme">{t["guide"]} {icon("arrow")}</a>{deployment}
        <a href="{repo}">{icon("github")} {t["source"]}</a></div>
    </div>
  </section>
  <a class="team-link" href="{self.url("teams")}#tools={key}">{icon("server")} {t["deploy"]} {icon("right")}</a>
  <nav class="setup-links" aria-label="{t["workflows"]}">{related}</nav>
  {self.lightbox()}
</div>'''


    def tools(self):
        t = self.t
        groups = ['All', 'Share', 'Create', 'Travel', 'Monitor', 'Games']
        filters = ''.join(f'<button type="button" data-filter="{g}" aria-pressed="{str(g=="All").lower()}">{t[g]}</button>'
                          for g in groups)
        items = []
        for k, app in self.apps.items():
            flag = t['preview'] if app['status'] == 'preview' else ''
            pill = f'<span class="pill">{flag}</span>' if flag else ''
            items.append(f'''  <article class="tile" data-category="{app['category']}" data-service="{app['host']}">
    <a href="{self.url(k)}">{art(k)}{pill}
      <div class="tile-info"><h2>{escape(app["name"])}</h2><p>{t[k+".catalog"]}</p>{icon("next")}</div>
    </a>
  </article>''')
        tiles = '\n'.join(items)
        return f'''{self.explorer()}
<div class="catalog-head">
<h2>{t["tools.compare"]}</h2>
<div class="filters" role="group" aria-label="{t["filter"]}" hidden>{filters}</div>
</div>
<div class="catalogue">
{tiles}
</div>
{self.lightbox()}
<section class="beyond" aria-labelledby="beyond-title">
  <h2 id="beyond-title">{t["tools.more"]}</h2>
  <div class="more-projects">
    <a href="{self.games_url()}">{badge("games")}<span><strong>KaiCorp Games</strong>
      <span>{t["games.caption"]}</span></span>{icon("arrow")}</a>
    <a href="{self.arveil_url()}">{badge("key")}<span><strong>Arveil</strong>
      <span>{t["arveil.caption"]}</span></span>{icon("arrow")}</a>
  </div>
  <div class="under">
    <a href="{self.url('privacy')}">{t["privacy.docs"]} {icon("right")}</a>
    <a href="{self.url("workflows")}">{t["workflows"]} {icon("right")}</a>
  </div>
</section>'''

    def account(self):
        t = self.t
        back = quote(self.base + self.url("home"), safe="")
        return f'''<section class="gate account">
  <div class="visual">
    <div class="art">{mark()}</div>
    <div class="pitch">
      <p class="product-name">KaiCorp Account</p>
      <h1>{t["account.first"]}<br><span>{t["account.last"]}</span></h1>
      <p>{t["account.info"]}</p>
    </div>
  </div>
  <div class="access">
    <div class="access-body">
      {badge("user")}<h2>{t["account"]}</h2>
      <a class="btn primary" href="{ACCOUNT}/entrar?lang={self.lang}&amp;next={back}">{t["signin"]} {icon("arrow")}</a>
      <a class="btn" href="{ACCOUNT}/registro?lang={self.lang}&amp;next={back}">{t["signup"]}</a>
      <p>{t["approval"]}</p>
      <a href="{ACCOUNT}/recuperar?lang={self.lang}">{t["forgot"]}</a>
    </div>
  </div>
</section>
<div class="panels">
  <article class="panel"><h2>{t['manage']}</h2><p>{t['manage.info']}</p>
    <a href="{ACCOUNT}/?lang={self.lang}">{t['mytools']} →</a></article>
  <article class="panel" id="second-factor"><h2>{t['security']}</h2><p>{t['security.info']}</p>
    <a href="{ACCOUNT}/cuenta?lang={self.lang}">{t['settings']} →</a></article>
</div>'''

    def about(self):
        t = self.t
        return f'''{intro(t["about"], t["about.title"], t["about.info"])}
<div class="panels">
  {block(t["openSource"],t["openSource.info"])}
  {block(t["control"],t["control.info"])}
</div>
<div class="prose"><h2>{t['contact']}</h2><p>{t["contact.info"]}</p>
  <div class="actions">{contact("contact@kaicorplabs.com")}<a class="btn" href="{GITHUB}">GitHub {icon("arrow")}</a></div>
</div>'''

    def policy_details(self, key):
        prefix = ('trip' if key == 'trippanel' else key) + '.policy.'
        for name, body in self.t.items():
            if name.startswith(prefix):
                yield self.t['topic.' + name.removeprefix(prefix)], body

    def privacy_products(self):
        for key, app in self.apps.items():
            yield key, escape(app['name'])
        yield 'games', 'KaiCorp Games'

    def privacy(self):
        t = self.t
        rows = []
        for key, name in self.privacy_products():
            paragraphs = f'<p>{t[key + ".data"]}</p>' + ''.join(
                f'<h3>{title}</h3><p>{body}</p>' for title, body in self.policy_details(key))
            link, label = ((self.games_url(), t["games.link"]) if key == "games"
                           else (self.url(key), t["privacy.product"]))
            rows.append(f'''<details id="{key}" class="policy">
  <summary>{badge(key)}<span>{name}<small>{t[key+'.summary']}</small></span>{icon("next")}</summary>
  <div>{paragraphs}<a href="{link}">{label} {icon("right")}</a></div>
</details>''')
        contents = [('products', t['privacy.index'])] + [(s.split('.')[-1], t[s]) for s in SHARED_PRIVACY]
        links = ''.join(f'<a href="#{anchor}">{text} {icon("next")}</a>' for anchor, text in contents)
        sections = ''.join(f'<section id="{s.split(".")[-1]}"><h3>{t[s]}</h3><p>{t[s+".body"]}</p></section>'
                           for s in SHARED_PRIVACY)
        return f'''{intro(t['privacy'], t['privacy.title'], t['privacy.info'])}
<div class="privacy-grid">
  <nav class="contents" aria-label="{t['privacy.toc']}">
    <details open><summary>{t['privacy.toc']} {icon('next')}</summary>{links}</details>
  </nav>
  <div class="privacy-body">
    <section id="products" aria-labelledby="policy-title">
      <h2 id="policy-title">{t["privacy.services"]}</h2>
      {''.join(rows)}
      <p class="arveil-notice"><a href="{self.arveil_url(privacy=True)}">{t['privacy.arveil']} {icon("arrow")}</a></p>
    </section>
    <section class="common-policy">
      <h2>{t['privacy.common']}</h2>{sections}
      <div class="actions">{contact("contact@kaicorplabs.com")}<a href="#products">{t["privacy.back"]} ↑</a></div>
    </section>
  </div>
</div>'''

    def manifest(self):
        """Use the same public descriptions and access paths for the plain-text index."""
        t, p = self.t, self.copy

        def page(key, label=None, fragment=''):
            return f'[{label or t[key]}]({self.base}{self.url(key)}{fragment})'

        languages = ' · '.join(f'[{name}]({self.base}{local(lang, "/llms.txt")})'
                               for lang, name in LANGUAGES.items())
        lines = ['# KaiCorp Labs', '', f'> {t["home.info"]}', '', languages, '',
                 f'- {page("about")} · {t["about.info"]}',
                 f'- {page("account", "KaiCorp Account")} · {t["account.info"]} {t["approval"]} {t["manage.info"]}',
                 f'- {page("privacy")} · {t["privacy.info"]}',
                 f'- {page("teams")} · {t["meta.teams"]} {p["intro"]} {p["partnerD"]}',
                 '', '## ' + page('tools'), '']
        for key, app in self.apps.items():
            label = app['name'] + (' · ' + t['preview'] if app['status'] == 'preview' else '')
            paths = [f'[{self.launch_label(key)}]({self.launch_url(key)})']
            if key == 'statusdrop':
                paths.append(f'[{t["statusdrop.public"]}]({self.public_status()})')
            if key == 'trippanel':
                paths.append(f'[{t["show.demo"]}]({self.trip_demo()})')
            if key == 'oneleft':
                paths.append(f'[{t["oneleft.directory"]}]({self.library_directory()})')
            paths.extend([page("privacy", t["privacy"], "#" + key), f'[{t["guide"]}]({GITHUB}/{key}#readme)'])
            lines.extend([f'- {page(key, label)} · {p["d_" + key]} {t[key + ".use"]}',
                          '  ' + ' · '.join(paths)])
        lines.extend(['', '## ' + t["tools.more"], '',
                      f'- [KaiCorp Games]({self.games_url()}) · {t["games.copy"]} {page("privacy", t["privacy"], "#games")}',
                      f'- [Arveil]({self.arveil_url()}) · {t["arveil.caption"]}. {t["arveil"]} [{t["privacy"]}]({self.arveil_url(True)})',
                      '', '## ' + page('workflows'), ''])

        def summary(path):
            return ' '.join(p[method] + ' · ' + p[path + str(n)]
                            for n, (_, method) in enumerate(STEPS[path], 1))

        for case in CASES:
            lines.append(f'- {page(case, p[case+"H"])} {summary(case)} {p[case+"Note"]}')
            if case == 'events':
                lines.append(f'  - {p["dynamic"]} · {summary("direct")}')
        lines.extend(['', '## ' + page('privacy', t['privacy.docs']), ''])
        for section in SHARED_PRIVACY:
            lines.append(f'- {t[section]} · {t[section+".body"]}')
        lines.extend(['', '## ' + t['privacy.index'], ''])
        for key, name in self.privacy_products():
            lines.append(f'- {page("privacy", name, "#" + key)} · {t[key + ".data"]}')
            for topic, paragraph in self.policy_details(key):
                lines.append(f'  - {topic} · {paragraph}')
        return unescape('\n'.join(lines)) + '\n'

    def render(self, key):
        t = self.t
        if key in self.apps:
            title = f'{escape(self.apps[key]["name"])} · {t[key+".catalog"]} · KaiCorp Labs'
            content = self.product(key)
        elif key in CASES:
            title = f'{self.copy[key+"H"]} · {self.copy[key]} · KaiCorp Labs'
            content = self.case_section(key)
        elif key == "404":
            title = t['missing'] + " · KaiCorp Labs"
            content = (intro("404",t["missing"],t["missing.info"])
                       + f'<div class="actions"><a class="btn primary" href="{self.url("home")}">KaiCorp Labs →</a>'
                       + f'<a class="btn" href="{self.url("tools")}">{t["explore"]}</a></div>')
        else:
            title = (t['home.first']+' '+t['home.last'] if key == 'home' else t[key]) + ' · KaiCorp Labs'
            content = getattr(self, key)()
        if key == 'teams':
            title = self.copy['planTitle'] + ' · KaiCorp Labs'
        if key == 'workflows':
            title = t['workflows'] + ' · ' + t['workflows.title'] + ' · KaiCorp Labs'
        if 'title.' + key in t:
            title = t['title.' + key] + ' · KaiCorp Labs'
        path = self.paths.get(key, '/')
        canon = self.base + local(self.lang, path)
        desc = t.get('meta.' + key, t['home.info'])
        seo = '<meta name="robots" content="noindex">'
        showcase = key in self.apps or key == "tools"
        extra = ""
        if showcase:
            extra = ('<link rel="stylesheet" href="/assets/showcase/showcase-v1.css">\n'
                     '<script defer src="/assets/showcase/showcase-v2.js"></script>')
            if key in ("tools", "trippanel"):
                extra += '\n<link rel="stylesheet" href="/assets/showcase/preview-v1.css">'
            if key in ("secretdrop", "linkup", "tabup", "pixelforge", "statusdrop"):
                extra += '\n<link rel="stylesheet" href="/assets/showcase/product-scenes-v1.css">'
        if key in PORTFOLIO or key == "tools":
            extra += '\n<link rel="stylesheet" href="/assets/portfolio/portfolio-v2.css">'
        if key == "teams":
            extra += ('\n<link rel="stylesheet" href="/assets/portfolio/planner-v1.css">'
                      '\n<script defer src="/assets/portfolio/planner-v1.js"></script>')
        if key in CASES or key == "home":
            # The examples are above the fold only on the individual guides. Load their
            # small controller with the styles so the mobile list paints in its final form.
            loading = 'fetchpriority="high"' if key in CASES else 'defer'
            extra += ('\n<link rel="stylesheet" href="/assets/portfolio/walkthrough-v1.css">'
                      f'\n<script {loading} src="/assets/portfolio/walkthrough-v1.js"></script>')
            cover = {'agency': 'studio-cut-v1.webp', 'group': 'coron-v2.webp'}.get(key)
            if cover:
                extra += f'\n<link rel="preload" as="image" href="/assets/portfolio/{cover}" fetchpriority="high">'
            if key in CASES:
                desc = self.copy[key + "D"]
        if showcase or key == 'privacy' or key in CASES or key == 'home':
            extra += '\n<link rel="stylesheet" href="/assets/portfolio/catalog-v1.css">'
        if showcase:
            extra += '\n<link rel="stylesheet" href="/assets/portfolio/preview-v2.css">'
        if key != "404":
            family = 'showcase' if showcase else 'portfolio'
            version = 3 if key == 'group' else 2
            image = f"{self.base}/assets/{family}/social-{key}-{self.lang}-v{version}.jpg"
            if key in self.apps:
                image_alt = escape(self.apps[key]['name']) + ' · ' + t[f'show.{key}.alt']
            elif key in CASES:
                image_alt = self.copy[key+"H"] + ' · ' + ' + '.join(escape(self.apps[k]['name']) for k in CASES[key])
            else:
                image_alt = t['card.alt.' + key]
            other_locales = '\n'.join(f'<meta property="og:locale:alternate" content="{LOCALES[lang]}">'
                                      for lang in LANGUAGES if lang != self.lang)
            alternates = '\n'.join(f'<link rel="alternate" hreflang="{lang}" href="{self.base}{local(lang,path)}">'
                                   for lang in LANGUAGES)
            seo = f'''<link rel="canonical" href="{canon}">
{alternates}
<link rel="alternate" hreflang="x-default" href="{self.base}{path}">
<meta property="og:type" content="{'article' if key in CASES else 'website'}">
<meta property="og:site_name" content="KaiCorp Labs">
<meta property="og:locale" content="{LOCALES[self.lang]}">
{other_locales}
<meta property="og:url" content="{canon}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{image}">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{image_alt}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{desc}">
<meta name="twitter:image" content="{image}">
<meta name="twitter:image:alt" content="{image_alt}">'''
            schema = {"@context":"https://schema.org","url":canon}
            if key == "home":
                schema.update({"@type":"Organization","name":"KaiCorp Labs","sameAs":[GITHUB],
                               "logo":self.base+"/assets/kaicorp-k-editorial.png","email":"contact@kaicorplabs.com"})
            elif key in CASES:
                schema.update({"@type": "Article", "headline": unescape(self.copy[key+"H"]),
                               "inLanguage": self.lang, "about": [self.apps[k]["name"] for k in CASES[key]]})
            elif key == 'tools':
                schema.update({"@type": "ItemList", "name": unescape(t["tools.title"]),
                               "itemListElement": [
                                   {"@type": "ListItem", "position": position, "name": app["name"],
                                    "url": self.base + self.url(slug)}
                                   for position, (slug, app) in enumerate(self.apps.items(), 1)]})
            elif key in self.apps:
                schema.update({"@type":"SoftwareApplication","name":self.apps[key]["name"],
                               "operatingSystem":"Web","applicationCategory":"WebApplication",
                               "sameAs":GITHUB+"/"+key, "inLanguage":self.lang,
                               "screenshot":[f"{self.base}{SHOW_ASSETS}/{key}-{self.lang}-dark{suffix}-v2.webp"
                                             for suffix in ("", "-mobile")]})
            else:
                page_type = {"about": "AboutPage", "workflows": "CollectionPage"}.get(key, "WebPage")
                schema.update({"@type":page_type, "name":unescape(title),"inLanguage":self.lang})
            schema.update({"image":image, "description":unescape(desc)})
            payload = json.dumps(schema,ensure_ascii=False).replace('<','\\u003c')
            seo += f'\n<script type="application/ld+json">{payload}</script>'
        main_class = 'commercial' if key in PORTFOLIO else 'wrap ' + (key if key in PAGES else 'detail')
        labels = ' '.join(f'data-{k}="{t[k]}"' for k in ('account','mytools','security','admin','logout','pending'))
        # Explicit application paths and independent public links use their own entry flow.
        direct = " ".join(app["host"] for app in self.apps.values()
                          if app["in_switcher"] and not app.get("app_path"))
        labels += f' data-sso="{escape(direct)}"'
        return f'''<!DOCTYPE html>
<html lang="{self.lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="color-scheme" content="dark">
<meta name="theme-color" content="#080b11">
<script src="/assets/nav.js?v=00000000"></script>
<script src="/assets/theme.js?v=00000000"></script>
{seo}
<link rel="icon" type="image/svg+xml" href="/assets/kaicorp-k-editorial.svg">
<link rel="icon" type="image/png" sizes="32x32" href="/assets/favicon-editorial-32.png">
<link rel="apple-touch-icon" href="/assets/apple-touch-editorial.png">
<link rel="preload" href="/assets/fonts/spacegrotesk-700.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/sofia-sans-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/site.css?v=00000000">
<link rel="stylesheet" href="/assets/nav.css?v=00000000">{extra}
</head>
<body>
{self.header(key)}
<main class="{main_class}" id="main">
{content}
</main>
{self.footer()}
<script defer src="/assets/session.js?v=00000000" {labels}></script>
</body>
</html>
'''


def manifests(root, catalog):
    for lang in LANGUAGES:
        site = Site(catalog, lang, read_copy(root, lang))
        yield 'landing' + local(lang, '/llms.txt'), site.manifest()


def pages(root, catalog):
    # The shared SVG is cached for a year. Version all references, including
    # those in the prerendered header, before the fragment identifying the icon.
    sprite = ART + '/icons-v1.svg'
    version = hashlib.sha256((root / 'landing' / sprite[1:]).read_bytes()).hexdigest()[:8]
    def render(key):
        return site.render(key).replace(sprite + '#', f'{sprite}?v={version}#')

    expected = read_copy(root, 'en').keys()
    for lang in LANGUAGES:
        t = read_copy(root, lang)
        if t.keys() != expected:
            raise ValueError(f'{lang}: translation mismatch {sorted(expected ^ t.keys())}')
        site = Site(catalog, lang, t)
        for key in site.paths:
            text = render(key)
            yield "landing" + site.url(key) + "index.html", "\n".join(line.rstrip() for line in text.split("\n"))
        if lang == "en":
            yield "landing/404.html", render("404")
