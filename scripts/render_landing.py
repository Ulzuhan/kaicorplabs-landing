"""Static pages for the public KaiCorp site. All visitor-facing copy lives in content/."""
import json
import re
from pathlib import Path
from html import escape
from urllib.parse import quote

HEADER = Path(__file__).with_name("header.html").read_text(encoding="utf8")
LANGUAGES = {"en": "English", "es": "Español", "fr": "Français", "de": "Deutsch"}
ACCOUNT = "https://account.kaicorplabs.com"
GITHUB = "https://github.com/Ulzuhan"
DEMO = "https://trippanel.kaicorplabs.com/demo"
ART = "/assets/studio"
PAGES = {"home": "/", "tools": "/projects/", "workflows": "/workflows/",
         "teams": "/for-teams/", "about": "/about/", "account": "/account/",
         "privacy": "/privacy/"}


SHOW_ASSETS = "/assets/showcase"
SHOWCASE = {
    'trippanel': ('ticket', 'clock', 'download'),
    'docdrop': ('upload', 'clock', 'inbox'),
    'qr-forge': ('qr', 'link', 'chart'),
}


def glyph(symbol):
    paths = {
        'expand': 'M8 4H4v4m12-4h4v4M4 16v4h4m12-4v4h-4',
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
    ext = "svg" if slug == "trippanel" else "webp"
    return f'<div class="art {slug}"><img alt="" src="{ART}/{slug}-v1.{ext}"></div>'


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


class Site:
    def __init__(self, catalog, lang, text):
        self.lang = lang
        self.t = text
        self.apps = {s["slug"]: s for s in catalog["services"]}
        self.base = catalog["base_url"]
        self.paths = {**PAGES, **{k: s["project_path"] for k, s in self.apps.items()}}

    def url(self, key):
        return local(self.lang, self.paths[key])

    def app_link(self, slug):
        return f'<a class="app-link" href="{self.url(slug)}">{badge(slug)}{escape(self.apps[slug]["name"])}</a>'

    def header(self, page):
        t = self.t
        links = []
        for key in ("tools", "workflows", "teams", "about"):
            current = ' aria-current="page"' if page == key else (
                ' aria-current="true"' if key == "tools" and page in self.apps else '')
            links.append(f'<a href="{self.url(key)}"{current}>{t[key]}</a>')
        nav = '\n      '.join(links)
        path = self.paths.get(page, "/")
        account = f"{ACCOUNT}/entrar?lang={self.lang}"
        slots = {
            "lang": self.lang.upper(), "locale": self.lang, "labs": self.url("home"), "brand": self.url("home"),
            "account": account, "status": self.apps["statusdrop"]["url"],
            "sections": f'<nav class="primary-nav" aria-label="{t["navigation"]}">{nav}</nav>',
            "actions": f'<div data-session><a class="sign-in" href="{account}" aria-label="{t["loginLabel"]}">{icon("user")}<span>{t["loginLabel"]}</span></a></div>',
        }
        for lang in LANGUAGES:
            slots["loc:" + lang] = local(lang, path)
            slots["selected:" + lang] = ' aria-current="page"' if lang == self.lang else ""
        for slug, service in self.apps.items():
            if service["in_switcher"]:
                slots["app:" + slug] = escape(service["url"])
        def fill(match):
            key = match[1]
            return t[key[6:]] if key.startswith("label:") else slots[key]
        return f'<a class="skip" href="#main">{t["skip"]}</a>\n' + re.sub(r"@@(.*?)@@", fill, HEADER)

    def footer(self):
        t = self.t
        services = '\n'.join(
            f'          <li><a class="link" href="{escape(s["url"])}">{escape(s["name"])}</a></li>'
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
  <a href="{self.apps['statusdrop']['url']}">{icon("statusdrop")} {t["status"]}</a>
  <a href="{GITHUB}">{icon("github")} GitHub</a>
</footer>'''

    def home(self):
        t = self.t
        links = '\n    '.join(self.app_link(k) for k in self.apps)
        return f'''<section class="hero">
  <div class="copy">
    <p class="eyebrow">{t["independent"]}</p>
    <h1>{t["home.first"]}<br><span>{t["home.last"]}</span></h1>
    <p class="lede">{t["home.info"]}</p>
    <div class="actions">
      <a class="btn primary" href="{self.url("tools")}">{t["explore"]} {icon("right")}</a>
      <a class="btn" href="{self.url("teams")}">{t["deploy"]}</a>
    </div>
  </div>
  <div class="stage">
    {mark()}
  </div>
</section>
<nav class="suite" id="services" aria-label="{t["tools"]}">
    {links}
</nav>
<div class="under">
  <a id="how" href="{self.url('workflows')}">{icon("flow")}<strong>{t["flow.links"]}</strong><span>LinkUp → QR-Forge</span>{icon("right")}</a>
  <a id="ways" href="{self.url('account')}">{t["account.first"]} {t["account.last"]} {icon("right")}</a>
</div>'''

    def showcase_frame(self, key, priority=True):
        t = self.t
        app = self.apps[key]
        caption = t[f'show.{key}.alt']
        images = []
        for mode in ('dark', 'light'):
            src = f"{SHOW_ASSETS}/{key}-{self.lang}-{mode}-v1.webp"
            eager = 'fetchpriority="high"' if priority and mode == 'dark' else 'loading="lazy"'
            images.append(f'''<a class="capture capture-{mode}" href="{src}" aria-label="{t["show.zoom"]} · {app['host']}">
          <span class="chrome" aria-hidden="true"><i></i>{app["host"]}{glyph("expand")}</span>
          <img width="1440" height="966" {eager} src="{src}" alt="{caption}">
        </a>''')
        return '<div class="device">' + ''.join(images) + '</div>'''

    def lightbox(self):
        return f'''<dialog class="magnify" aria-labelledby="preview-title">
    <div class="zoom-bar"><span id="preview-title"></span>
      <a href="{self.url("tools")}" target="_blank" rel="noopener">{self.t["show.full"]} {icon("arrow")}</a>
      <button type="button" autofocus aria-label="{self.t["close"]}">{glyph("close")}</button>
    </div>
    <div class="image-scroll" tabindex="0"><img alt=""></div>
  </dialog>'''

    def product_actions(self, key, catalog=False):
        t, app = self.t, self.apps[key]
        label = t["open"].replace("{name}", escape(app["name"]))
        url = app['url'] + (f'/?lang={self.lang}' if self.lang != 'en' else '')
        primary = (f'<a class="btn launch" href="{DEMO}?lang={self.lang}">{t["show.demo"]} {icon("arrow")}</a>'
                   if key == "trippanel" else f'<a class="btn launch" href="{url}">{label} {icon("arrow")}</a>')
        if catalog:
            secondary = f'<a class="btn discover" href="{self.url(key)}">{t["show.details"]} {icon("right")}</a>'
        elif key == "trippanel":
            secondary = f'<a class="btn discover" href="{url}">{label} {icon("arrow")}</a>'
        else:
            secondary = f'<a class="btn discover" href="#install">{t["show.deploy"]} {icon("server")}</a>'
        return f'<div class="actions">{primary}{secondary}</div>'

    def spotlight(self):
        t = self.t
        options, scenes = [], []
        for index, key in enumerate(SHOWCASE):
            options.append(f'''<button type="button" aria-pressed="{str(index == 0).lower()}" aria-controls="feature-{key}" class="{key}">
          {badge(key)}{self.apps[key]["name"]}</button>''')
            scenes.append(f'''<article class="scene {key}" id="feature-{key}"{"" if index == 0 else " hidden"}>
        <div class="message">
          <h2>{t[key+".first"]} <span>{t[key+".last"]}</span></h2>
          <p>{t[key+".info"]}</p>
          {self.product_actions(key, catalog=True)}
        </div>
        {self.showcase_frame(key, priority=index == 0)}
      </article>''')
        return f'''<section class="spotlight" aria-label="{t["show.featured"]}">
    <noscript><strong class="feature-fallback">{self.apps["trippanel"]["name"]}</strong></noscript>
    <div class="switch-products" role="group" aria-label="{t["show.featured"]}" hidden>{"".join(options)}</div>
    <div aria-live="polite">{"".join(scenes)}</div>
  </section>'''

    def feature_page(self, key):
        t, app = self.t, self.apps[key]
        repo = f'{GITHUB}/{key}'
        status = t['preview'] if app['status'] == 'preview' else t['hosted']
        name = escape(app['name'])
        points = []
        for i, symbol in enumerate(SHOWCASE[key], 1):
            ref = f'show.{key}.{i}'
            points.append(f'<article>{glyph(symbol)}<h2>{t[ref]}</h2><p>{t[ref + ".info"]}</p></article>')
        command = '' if key == 'trippanel' else f'<pre>docker pull ghcr.io/ulzuhan/{key}:latest</pre>'
        return f'''<div class="product-story {key}">
  <a class="back" href="{self.url('tools')}">{icon("right")} {t["show.catalog"]}</a>
  <section class="story-top">
    <div class="story-copy">
      <div class="identity">{badge(key)} {name} <span class="tag">{status}</span></div>
      <h1>{t[key+".first"]} <span>{t[key+".last"]}</span></h1>
      <p class="lede">{t[key+".info"]}</p>
      {self.product_actions(key)}
    </div>
    <div class="scenery">{self.showcase_frame(key)}</div>
  </section>
  <section class="benefits" aria-label="{t["details"]}">
    {"".join(points)}
  </section>
  <section class="story-info">
    <div><h2>{t["show.access"]}</h2>
      <p><a href="{self.url("account")}">{t["account.info"]}</a></p>
      <details><summary>{t["privacy"]} {icon("next")}</summary>
        <p>{t[key+".data"]}</p><a href="{self.url("privacy")}#{key}">{t["more"]} {icon("right")}</a>
      </details>
    </div>
    <div id="install"><h2>{t["self"]}</h2>
      <p>{t[key+".self"]}</p>{command}
      <div class="setup-links"><a href="{repo}#readme">{t["guide"]} {icon("arrow")}</a>
        <a href="{repo}">{icon("github")} {t["source"]}</a></div>
    </div>
  </section>
  <a class="team-link" href="{self.url("teams")}">{icon("server")} {t["deploy"]} {icon("right")}</a>
  {self.lightbox()}
</div>'''


    def tools(self):
        t = self.t
        groups = ['All', 'Share', 'Create', 'Travel', 'Monitor']
        filters = ''.join(f'<button type="button" data-filter="{g}" aria-pressed="{str(g=="All").lower()}">{t[g]}</button>'
                          for g in groups)
        items = []
        for k, app in self.apps.items():
            flag = t['preview'] if app['status'] == 'preview' else (t['public'] if app.get('access') == 'public' else '')
            pill = f'<span class="pill">{flag}</span>' if flag else ''
            items.append(f'''  <article class="tile" data-category="{app['category']}" data-service="{app['host']}">
    <a href="{self.url(k)}">{art(k)}{pill}
      <div class="tile-info"><h2>{escape(app["name"])}</h2><p>{t[k+".desc"]}</p>{icon("next")}</div>
    </a>
  </article>''')
        tiles = '\n'.join(items)
        return f'''{self.spotlight()}
<div class="catalog-head">
<h1>{t["tools"]}</h1>
<div class="filters" role="group" aria-label="{t["filter"]}" hidden>{filters}</div>
</div>
<div class="catalogue">
{tiles}
</div>
{self.lightbox()}
<div class="under">
  <a href="https://ulzuhan.github.io/arveil/"><strong>Arveil</strong> {t["arveil"]} {icon("arrow")}</a>
  <a href="{self.url("workflows")}">{t["workflows"]} {icon("right")}</a>
</div>'''

    def product(self, key):
        if key in SHOWCASE:
            return self.feature_page(key)
        t, app = self.t, self.apps[key]
        name = escape(app['name'])
        repo = f'{GITHUB}/{key}'
        label = t['preview'] if app['status'] == 'preview' else (t['public'] if app.get('access') == 'public' else t['hosted'])
        demo = f'<a class="btn accent" href="{DEMO}">{t["demo"]} {icon("arrow")}</a>' if key == 'trippanel' else ''
        shot = ''
        if app['shot_version']:
            src = '/assets/shots/' + key.replace('-', '') + '-' + app['shot_version']
            shot = f'''<details class="screenshot">
      <summary>{t["screenshot"]} {icon("next")}</summary>
      <a href="{src}.jpg">
        <img loading="lazy" src="{src}.jpg" srcset="{src}-400.jpg 400w, {src}.jpg 760w" sizes="(max-width: 760px) 90vw, 40vw" width="760" height="475" alt="{name} · {t[key+'.desc']}">
      </a>
    </details>'''
        access = t['public.info'] if app.get('access') == 'public' else f'<a href="{self.url("account")}">{t["account.info"]}</a>'
        command = '' if key in ('trippanel','statusdrop') else f'<pre>docker pull ghcr.io/ulzuhan/{key}:latest</pre>'
        return f'''<a class="back" href="{self.url("tools")}">← {t["tools"]}</a>
<section class="gate {key}">
  <div class="visual">
    {art(key)}
    <div class="pitch">
      <div class="product-name">{badge(key)} {name}</div>
      <h1>{t[key+".first"]}<br><span>{t[key+".last"]}</span></h1>
      <p>{t[key+".info"]}</p>
    </div>
  </div>
  <div class="access">
    <div class="access-body">
      <div class="row">{badge(key)}<span class="tag">{label}</span></div>
      <h2>{name}</h2>
      <p>{access}</p>
      <a class="btn primary" href="{app["url"]}">{t["open"].replace("{name}", name)} →</a>
      {demo}
      <a class="source" href="{repo}">{icon("github")} {t["source"]}</a>
    </div>
    {shot}
  </div>
</section>
<div class="panels">
  {block(t['details'], t[key+'.use'])}
  <article class="panel"><h2>{t["privacy"]}</h2><p>{t[key+'.data']}</p>
    <a href="{self.url("privacy")}#{key}">{t["more"]} →</a></article>
</div>
<div class="prose"><h2>{t["self"]}</h2><p>{t[key+".self"]}</p>{command}
  <div class="actions"><a class="btn" href="{repo}#readme">{t["guide"]} {icon("arrow")}</a>
    <a class="btn" href="{self.url("teams")}">{t["deploy"]} {icon("right")}</a></div>
</div>'''

    def workflows(self):
        t = self.t
        routes = [('links','linkup','qr-forge'), ('trip','trippanel','tabup'),
                  ('image','pixelforge','docdrop'), ('pdf','trippanel','docdrop')]
        cards = []
        for label, first, last in routes:
            cards.append(f'''<article class="panel flow">
  <div class="chain">{self.app_link(first)}{icon("right")}{self.app_link(last)}</div>
  <h2>{t["flow."+label]}</h2><p>{t["flow."+label+".body"]}</p>
  <a href="{self.url(first)}">{t["start"].replace("{name}",self.apps[first]["name"])} →</a>
</article>''')
        return intro(t['workflows'],t['workflows.title'],t['workflows.info']) + '<div class="panels">' + '\n'.join(cards) + '</div>'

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

    def teams(self):
        t = self.t
        return f'''<section class="business">
  <div>{intro(t['teams'], t["teams.first"]+"<br>"+t["teams.last"], t["teams.info"])}
    <div class="actions">{contact(t["contact"],t["teams"])}
      <a class="btn" href="{self.url('tools')}">{t["explore"]}</a>
    </div>
  </div>
  <div class="diagram">
    <div>{badge("docdrop")}{badge("linkup")}{badge("qr-forge")}</div>
    <div>{icon("server")}{t["infra"]}</div><div>{icon("key")}{t["sso"]}</div>
  </div>
</section>
<div class="panels">
  {block(t["delivery"],t["delivery.info"])}
  {block(t["support"],t["support.info"])}
</div>
<div class="prose">
  <h2>{t["scope"]}</h2><p>{t["scope.info"]}</p>
  <a href="https://hesperialabs.com/">Hesperia Labs ↗</a>
  <h2>{t["options"]}</h2><p>{t["options.info"]}</p>
  <a href="{self.url('account')}">{t['account']} →</a>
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

    def privacy(self):
        t = self.t
        groups = []
        for key, app in self.apps.items():
            extra = ''
            if key == 'trippanel':
                extra = ''.join(f'<p>{val}</p>' for k, val in t.items() if k.startswith('trip.policy.'))
            groups.append(f'''<details id="{key}" class="policy">
  <summary>{badge(key)} {escape(app["name"])} {icon("next")}</summary>
  <div><p>{t[key+'.data']}</p>{extra}<a href="{self.url(key)}">{t["more"]} →</a></div>
</details>''')
        sections = ''.join(f'<h2>{t[key]}</h2><p>{t[key+".body"]}</p>' for key in ('identity','providers','backup','rights'))
        return (intro(t['privacy'],t['privacy.title'],t['privacy.info']) + '<div class="prose policies">'
                + '\n'.join(groups) + sections + contact("contact@kaicorplabs.com") + '</div>')

    def render(self, key):
        t = self.t
        if key in self.apps:
            title = f'{escape(self.apps[key]["name"])} · {t[key+".desc"]} · KaiCorp Labs'
            content = self.product(key)
        elif key == "404":
            title = t['missing'] + " · KaiCorp Labs"
            content = (intro("404",t["missing"],t["missing.info"])
                       + f'<div class="actions"><a class="btn primary" href="{self.url("home")}">KaiCorp Labs →</a>'
                       + f'<a class="btn" href="{self.url("tools")}">{t["explore"]}</a></div>')
        else:
            title = (t['home.first']+' '+t['home.last'] if key == 'home' else t[key]) + ' · KaiCorp Labs'
            content = getattr(self, key)()
        path = self.paths.get(key, '/')
        canon = self.base + local(self.lang, path)
        desc = t.get(key+'.info',t['home.info'])
        seo = '<meta name="robots" content="noindex">'
        image = self.base + '/assets/og.jpg'
        showcase = key in SHOWCASE or key == "tools"
        extra = ""
        if showcase:
            extra = ('<link rel="stylesheet" href="/assets/showcase/showcase-v1.css">\n'
                     '<script defer src="/assets/showcase/showcase-v1.js"></script>')
            image = f"{self.base}{SHOW_ASSETS}/social-{key}-{self.lang}-v1.jpg"
        elif key in self.apps and self.apps[key]['shot_version']:
            image = self.base + '/assets/shots/' + key.replace('-', '') + '-' + self.apps[key]['shot_version'] + '.jpg'
        if key != "404":
            alternates = '\n'.join(f'<link rel="alternate" hreflang="{lang}" href="{self.base}{local(lang,path)}">'
                                   for lang in LANGUAGES)
            seo = f'''<link rel="canonical" href="{canon}">
{alternates}
<link rel="alternate" hreflang="x-default" href="{self.base}{path}">
<meta property="og:type" content="website">
<meta property="og:url" content="{canon}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{image}">
<meta name="twitter:card" content="summary_large_image">'''
            if showcase:
                seo += ('\n<meta property="og:image:width" content="1200">'
                        '\n<meta property="og:image:height" content="630">'
                        f'\n<meta property="og:image:alt" content="{title}">')
            schema = {"@context":"https://schema.org","url":canon}
            if key == "home":
                schema.update({"@type":"Organization","name":"KaiCorp Labs","sameAs":[GITHUB],
                               "logo":self.base+"/assets/kaicorp-k-editorial.png","email":"contact@kaicorplabs.com"})
            elif key in self.apps:
                schema.update({"@type":"SoftwareApplication","name":self.apps[key]["name"],
                               "operatingSystem":"Web","applicationCategory":"WebApplication","image":image,
                               "sameAs":GITHUB+"/"+key})
            if "@type" in schema:
                payload = json.dumps(schema,ensure_ascii=False).replace('<','\\u003c')
                seo += f'\n<script type="application/ld+json">{payload}</script>'
        labels = ' '.join(f'data-{k}="{t[k]}"' for k in ('account','mytools','security','admin','logout','pending'))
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
<main class="wrap {key if key in PAGES else "detail"}" id="main">
{content}
</main>
{self.footer()}
<script defer src="/assets/session.js?v=00000000" {labels}></script>
</body>
</html>
'''


def pages(root, catalog):
    expected = read_copy(root, 'en').keys()
    for lang in LANGUAGES:
        t = read_copy(root, lang)
        if t.keys() != expected:
            raise ValueError(f'{lang}: translation mismatch {sorted(expected ^ t.keys())}')
        site = Site(catalog, lang, t)
        for key in site.paths:
            text = site.render(key)
            yield "landing" + site.url(key) + "index.html", "\n".join(line.rstrip() for line in text.split("\n"))
        if lang == "en":
            yield "landing/404.html", site.render("404")
