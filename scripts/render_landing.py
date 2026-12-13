"""Static pages for the public KaiCorp site. All visitor-facing copy lives in content/."""
import json
from html import escape
from urllib.parse import quote

LANGUAGES = {"en": "English", "es": "Español", "fr": "Français", "de": "Deutsch"}
ACCOUNT = "https://account.kaicorplabs.com"
GITHUB = "https://github.com/Ulzuhan"
DEMO = "https://trippanel.kaicorplabs.com/demo"
ART = "/assets/studio"
PAGES = {"home": "/", "tools": "/projects/", "workflows": "/workflows/",
         "teams": "/for-teams/", "about": "/about/", "account": "/account/",
         "privacy": "/privacy/"}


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
    return '<span class="mark">' + ''.join(
        f'<img src="{ART}/k-{layer}-v1.webp" alt="" fetchpriority="high">'
        for layer in ("back", "middle", "front")) + '</span>'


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
        switcher = '\n'.join(
            f'        <li><a href="{escape(s["url"])}" class="kc-switcher-link">{badge(k)}'
            f'<span>{escape(s["name"])}<small>{t[k+".desc"]}</small></span></a></li>'
            for k, s in self.apps.items() if s["in_switcher"])
        path = self.paths.get(page, "/")
        languages = ''.join(
            f'<a lang="{lc}" hreflang="{lc}" href="{local(lc, path)}"'
            + (' aria-current="page"' if lc == self.lang else '') + f'>{label}</a>'
            for lc, label in LANGUAGES.items())
        return f'''<a class="skip" href="#main">{t["skip"]}</a>
<header>
  <div class="wrap bar">
    <details class="switcher">
      <summary aria-label="{t["apps"]}">{icon("grid")}</summary>
      <nav class="popover" aria-label="{t["apps"]}">
      <div class="quick">{nav}</div>
      <ul class="kc-switcher-list">
{switcher}
      </ul>
      <div class="quick"><a href="{self.url('account')}">{t['account']}</a><a href="{self.url('privacy')}">{t['privacy']}</a></div>
      </nav>
    </details>
    <a class="brand" href="{self.url('home')}" aria-label="KaiCorp Labs"></a>
    <nav class="primary-nav" aria-label="{t['navigation']}">
      {nav}
    </nav>
    <div class="controls">
      <details class="languages">
        <summary aria-label="{t['language']} · {LANGUAGES[self.lang]}">{self.lang.upper()} {icon("next")}</summary>
        <div class="popover">{languages}</div>
      </details>
      <button type="button" id="theme-toggle" hidden aria-label="{t['theme']}" aria-pressed="false">{icon("sun")}{icon("moon")}</button>
      <div data-session><a class="sign-in" href="{self.url("account")}" aria-label="{t['account']}">{icon("user")}<span>{t['account']}</span></a></div>
    </div>
  </div>
</header>'''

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
    <div class="crosses" aria-hidden="true"><b>+</b><b>+</b><b>+</b><b>+</b></div>
    <button type="button" class="layers" aria-label="{t['layers']}" aria-pressed="false" disabled>{mark()}</button>
  </div>
</section>
<nav class="suite" id="services" aria-label="{t["tools"]}">
    {links}
</nav>
<div class="under">
  <a id="how" href="{self.url('workflows')}">{icon("flow")}<strong>{t["flow.links"]}</strong><span>LinkUp → QR-Forge</span>{icon("right")}</a>
  <a id="ways" href="{self.url('account')}">{t["account.first"]} {t["account.last"]} {icon("right")}</a>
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
        return f'''{intro(t["tools"], t["tools.title"])}
<div class="filters" role="group" aria-label="{t["filter"]}" hidden>{filters}</div>
<div class="catalogue">
{tiles}
</div>
<div class="under">
  <a href="https://ulzuhan.github.io/arveil/"><strong>Arveil</strong> {t["arveil"]} {icon("arrow")}</a>
  <a href="{self.url("workflows")}">{t["workflows"]} {icon("right")}</a>
</div>'''

    def product(self, key):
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
        if key in self.apps and self.apps[key]['shot_version']:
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
<script src="/assets/theme.js?v=00000000"></script>
{seo}
<link rel="icon" type="image/svg+xml" href="/assets/kaicorp-k-editorial.svg">
<link rel="icon" type="image/png" sizes="32x32" href="/assets/favicon-editorial-32.png">
<link rel="apple-touch-icon" href="/assets/apple-touch-editorial.png">
<link rel="preload" href="/assets/fonts/spacegrotesk-700.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/assets/fonts/sofia-sans-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/site.css?v=00000000">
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
