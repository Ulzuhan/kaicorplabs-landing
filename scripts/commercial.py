"""Portfolio, use cases and a browser-only deployment planner for the static site."""
from functools import cached_property
from html import escape

# Order is intentional: a use case can use one or two separate tools.
CASES = {
    'agency': ('pixelforge', 'docdrop'),
    'events': ('linkup', 'qr-forge'),
    'business': ('docdrop', 'secretdrop'),
    'tech': ('statusdrop',),
    'group': ('trippanel', 'tabup'),
}
CASE_PATHS = {key: f'/workflows/{key}/' for key in CASES}
PORTFOLIO = {'home', 'teams', 'workflows', *CASES}
ORDER = ('docdrop', 'secretdrop', 'linkup', 'qr-forge', 'pixelforge', 'statusdrop', 'trippanel', 'tabup', 'oneleft')
GITHUB = "https://github.com/Ulzuhan"
ART = "/assets/portfolio"
STUDIO = "/assets/studio"


def svg(name):
    sprite = f'{STUDIO}/icons-v1.svg' if name in (*ORDER, 'key', 'server', 'github') else f'{ART}/actions-v1.svg'
    return (f'<svg class="ico" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><use href="{sprite}#{name}"/></svg>')


def heading(first, last):
    return f'<h1>{first} <span class="gradient">{last}</span></h1>'


def artwork(name, cls=''):
    return f'<img class="{cls}" loading="lazy" alt="" src="{ART}/{name}-v1.svg">'


def product_case(key):
    return next(name for name, products in CASES.items() if key in products)


def visual(key, step, p):
    """Use an illustrative scene, never live customer or application data."""
    def row(name, info, icon):
        return (f'<div class="fileRow">{svg(icon)}<div><b>{name}</b><small>{info}</small></div>'
                f'{svg("check")}</div>')

    if key == 'agency':
        files = [('forma.png', '1 920 × 1 080 px', 'pixelforge'), ('forma.png + RAW', '2.8 GB · 100 %', 'docdrop'),
                 ('drop.example/forma', p['expiry'], 'docdrop')]
        return f'<div class="poster">{artwork("campaign")}<span>FORMA<span>.</span></span><small>STUDIO / 26</small></div>' + row(*files[step])
    if key == 'events':
        image = svg('linkup') if step == 0 else artwork('example')
        info = (p['programme' if step == 2 else 'tickets'], 'go.example/forma', 'qr-forge' if step == 1 else 'linkup')
        return f'<div class="pass"><span>FORMA<span>.</span></span><small>LIVE / MADRID 26</small>{image}</div>' + row(*info)
    if key == 'business':
        data = [('Q4.zip', p['encrypted'], 'lock'), ('Q4.zip', '1 × ' + p['download'], 'docdrop'),
                (p['private'], p['read'], 'key')]
        return f'<div class="veil">{svg(data[step][2])}</div>' + row(*data[step])
    if key == 'tech':
        title = p[('latency', 'investigating', 'resolved')[step]]
        time = ('10:29', '10:34', '10:46')[step]
        return (f'<div class="screenTitle">FORMA API <span class="lightdot{" warn" if step < 2 else ""}"></span></div>'
                + artwork("availability", "graph") + row(title, time + " UTC", 'statusdrop'))
    fares = [('4 ' + p['passenger'], 'Mia · Jo · Ari · Luca', 'trippanel'),
             ('120 €', p['shared'], 'tabup'), ('30 € ' + p['each'], '120 € ÷ 4', 'tabup')]
    return '<div class="sea"><small>08:30 / 10:15</small><b>Coron → El Nido</b></div>' + row(*fares[step])


class Portfolio:
    """Shared renderers. The host site supplies localized paths, copy and catalog metadata."""

    @cached_property
    def copy(self):
        return {k.removeprefix('portfolio.'): v for k, v in self.t.items() if k.startswith('portfolio.')}

    def product_label(self, key):
        name = escape(self.apps[key]['name'])
        return (f'<span class="product" data-id="{key}"><span class="p-icon">{svg(key)}</span>'
                f'{name}</span>')

    def game_covers(self):
        titles = (("ashes", "Ashes of Ardenia"), ("sakura", "Sakura Avenue"), ("abismo", "Abismo 64"))
        return "".join(
            f'<a href="https://games.kaicorplabs.com/g/{key}/?lang={self.lang}">'
            f'<img loading="lazy" alt="" src="/assets/games/{key}.webp"><span>{title}</span></a>'
            for key, title in titles
        )

    def home(self):
        t, p = self.t, self.copy
        links = ''.join(f'<a href="{self.url(k)}">{self.product_label(k)}</a>' for k in ORDER)
        return f"""<section class="splash">
  <div class="container hero-grid">
    <div class="lead-in">
      <p class="kicker">{t["independent"]}</p>
      {heading(t["home.first"], t["home.last"])}
      <p class="lead">{t["home.info"]}</p>
      <div class="choices">
        <a class="button primary" href="{self.url("tools")}">{t["explore"]} {svg("right")}</a>
        <a class="button ghost" href="{self.url("teams")}">{svg("people")} {t["deploy"]}</a>
      </div>
    </div>
    <div class="projection" aria-hidden="true">
      <img class="slab" width="624" height="520" alt="" src="{ART}/platform-v1.svg">
      <div class="ribbon"><img width="360" height="360" src="{STUDIO}/k-ribbon-v1.svg" alt="" fetchpriority="high"></div>
    </div>
  </div>
</section>
<nav class="rack" id="services" aria-label="{t["tools"]}"><div class="container">{links}</div></nav>
{self.case_section()}
<section class="arcade" aria-labelledby="games-title"><div class="container">
  <div><p class="kicker">KaiCorp Games</p><h2 id="games-title">{t["games.head"]}</h2>
    <p class="lead">{t["games.copy"]}</p>
    <a class="button primary" href="{self.games_url()}">{t["games.cta"]} {svg("right")}</a>
  </div>
  <div class="shelves">{self.game_covers()}</div>
</div></section>
<section class="bridge" id="ways"><div class="container">
  <div><p class="kicker">{t["teams"]}</p><h2>{p["bridgeH"]}</h2><p class="lead">{p["bridgeD"]}</p>
    <div class="choices"><a href="{self.url('teams')}" class="button primary">{t["deploy"]} {svg("right")}</a>
    <a href="{GITHUB}" class="textLink">{svg("github")} {p["myCode"]}</a></div>
  </div>
  <div class="duet" aria-hidden="true"><div>{svg("github")}</div><span><i></i></span><div>{svg("server")}</div></div>
</div></section>"""

    def case_section(self, current=None):
        t, p = self.t, self.copy
        active = current or 'agency'
        nav = []
        for key in CASES:
            selected = ' aria-current="true"' if key == active else ''
            nav.append(f'<a href="{self.url(key)}" data-case="{key}"{selected}>{p[key]}</a>')
        if current:
            title = f'<p class="case-title">{t["workflows.title"]}</p>'
            link = f'<a class="textLink" href="{self.url("workflows")}">{svg("back")} {t["workflows"]}</a>'
            bodies = self.case_panel(current)
        else:
            title = f'<h2>{t["workflows.title"]}</h2>'
            link = f'<a class="textLink" href="{self.url("workflows")}">{p["caseLink"]} {svg("right")}</a>'
            bodies = ''.join(self.case_panel(k, embedded=True) for k in CASES)
        return f"""<section class="container cases{' embedded' if not current else ''}" id="how">
  <div class="sectionHead"><div><p class="kicker">{t["workflows"]}</p>{title}</div>{link}</div>
  <nav class="caseBar" aria-label="{p["pick"]}">{''.join(nav)}</nav>
  {bodies}
</section>"""

    def case_panel(self, key, embedded=False):
        p, products = self.copy, CASES[key]
        level = 'h3' if embedded else 'h1'
        labels = '<span aria-hidden="true">+</span>'.join(
            f'<a href="{self.url(k)}">{self.product_label(k)}</a>' for k in products)
        hidden = ' hidden' if embedded and key != 'agency' else ''
        steps, slides = [], []
        for i in range(3):
            # The printed code contains the short URL. The final edit belongs to LinkUp.
            first = i == 0 or (key, i) in {('business', 1), ('events', 2)}
            tool = products[0] if first else products[-1]
            steps.append(f'<li><button type="button" data-step="{i}" aria-pressed="{str(i == 0).lower()}" '
                         f'disabled><span>0{i+1}</span>{p[key+str(i+1)]}</button></li>')
            slides.append(f"""<div data-slide="{i}"{'' if i == 0 else ' hidden'}>
        <div class="stagehead">{self.product_label(tool)}<span>{p['example']}</span></div>
        <div class="scene"><div class="{'monitor' if key == 'tech' else 'sample'}">{visual(key, i, p)}</div></div>
      </div>""")
        note = f'<small class="caption">{p[key+"Note"]}</small>'
        href = self.url('teams') + '#case=' + key + '&amp;tools=' + ','.join(products)
        more = self.url(key) if embedded else self.url(products[0])
        return f"""<article class="caseBody" data-panel="{key}"{hidden}>
  <div class="caseText">
    <div class="logos">{labels}</div>
    <{level}>{p[key+'H']}</{level}><p>{p[key+'D']}</p>
    <ol class="steps">{''.join(steps)}</ol>
    <div class="choices">
      <a class="button primary" href="{href}">{p["caseStart"]} {svg("right")}</a>
      <a class="textLink" href="{more}" data-more>{p["more"] if embedded else p["backTool"]}</a>
    </div>
  </div>
  <div class="caseViewer">
    <div class="demo-stage {key if key != 'business' else 'report'}">
      <div aria-live="polite" aria-atomic="true">{''.join(slides)}</div>
      <div class="stagefoot" hidden>
        <button type="button" class="circle" data-shift="-1" aria-label="{p['previous']}">{svg("prev")}</button>
        <span><b>01</b> <i></i> 03</span>
        <button type="button" class="circle" data-shift="1" aria-label="{p['next']}">{svg("forward")}</button>
      </div>
    </div>{note}
  </div>
</article>"""

    def workflows(self):
        p, t = self.copy, self.t
        cards = []
        for key, products in CASES.items():
            labels = ''.join(self.product_label(k) for k in products)
            cards.append(f"""<a class="caseCard" href="{self.url(key)}">
  <div class="labelrow"><span>{p[key]}</span>{svg('right')}</div>
  <h2>{p[key+'H']}</h2><p>{p[key+'D']}</p><div class="logos">{labels}</div></a>""")
        return f"""<section class="container cases">
  <p class="kicker">{t["workflows"]}</p><h1>{t["workflows.title"]}</h1>
  <p class="lead">{t["workflows.info"]}</p>
  <div class="caseIndex">{''.join(cards)}
    <aside class="caseCard"><h2>{t['flow.pdf']}</h2><p>{t['flow.pdf.body']}</p>
      <div class="logos"><a href="{self.url('trippanel')}">{self.product_label('trippanel')}</a>
      <a href="{self.url('docdrop')}">{self.product_label('docdrop')}</a></div>
    </aside>
  </div>
</section>"""

    def explorer(self):
        p, t = self.copy, self.t
        buttons, panels = [], []
        # Keep TripPanel as the initial product for existing /projects/ URLs.
        for index, key in enumerate(self.apps):
            buttons.append(f'<button type="button" aria-pressed="{str(index == 0).lower()}" aria-controls="feature-{key}">'
                           f'{self.product_label(key)}{svg("forward")}</button>')
            if key == "trippanel":
                launch = self.trip_demo()
                label = t['show.demo']
            else:
                launch = self.launch_url(key)
                label = self.launch_label(key)
            if key == 'oneleft':
                example = self.library_directory()
                example_label = t['oneleft.directory']
            elif key == 'statusdrop':
                example = self.public_status()
                example_label = t['statusdrop.public']
            else:
                example = self.url(product_case(key))
                example_label = p["look"]
            access = 'preview' if self.apps[key]['status'] == 'preview' else (
                'public' if key == 'statusdrop' else 'hosted')
            panels.append(f"""<article id="feature-{key}"{'' if index == 0 else ' hidden'}>
  <div class="featureCopy"><div><h2><a href="{self.url(key)}">{escape(self.apps[key]["name"])}</a></h2>
    <p>{p["d_"+key]}</p><span class="catalog-access">{t["explore."+access]}</span></div>
    <a href="{self.url('teams')}#tools={key}" class="button primary">{p["onePlan"]}{svg("right")}</a>
  </div>
  {self.showcase_frame(key, priority=index == 0)}
  <div class="exampleLink"><a href="{example}" class="textLink">{example_label} {svg("right")}</a>
    <div class="explore-actions">
      <a class="textLink" href="{self.url(key)}">{t["show.details"]} {svg("right")}</a>
      <a class="textLink" href="{launch}">{label} {svg("external")}</a>
    </div></div>
</article>""")
        return f"""<section class="commercial explorer">
  <p class="kicker">{t['tools']}</p><h1>{t["tools.title"]}</h1>
  <div class="catalogGrid">
    <div class="items switch-products" role="group" aria-label="{t['tools']}" hidden>{''.join(buttons)}</div>
    <div class="feature" aria-live="polite">{''.join(panels)}</div>
  </div>
</section>"""

    def teams(self):
        t, p = self.t, self.copy
        checkboxes, guides = [], []
        for key in ORDER:
            label = self.product_label(key)
            checkboxes.append(f'<label>{label}<input name="tool" type="checkbox" value="{key}"></label>')
            guides.append(f'<a class="textLink" data-guide="{key}" href="{GITHUB}/{key}#readme">{label}{svg("external")}</a>')
        options = ''.join(f'<option value="{v}">{v.replace("-", "–")}</option>' for v in ('1-10', '11-50', '51-200', '201+'))
        hosting = ''.join(f'<option value="{v}">{p[v]}</option>' for v in ('unknown', 'own', 'cloud'))
        examples = ''.join(f'<p class="briefline" data-context="{k}" hidden>{p[k]} · {p[k+"H"]}</p>' for k in CASES)
        steps = ''.join(f'<article><span>0{i}</span>{svg(icon)}<h3>{p["title"+k]}</h3><p>{p["body"+k]}</p></article>'
                        for i, (icon, k) in enumerate(zip(('box', 'server', 'shield'), 'ABC'), 1))
        questions = ''.join(f'<details name="questions"><summary>{p["faq"+i]}{svg("plus")}</summary>'
                            f'<p>{p["ans"+i]}</p></details>' for i in '123')
        contact = 'https://hesperialabs.com' + ('/es' if self.lang == 'es' else '') + '/company/contact/'
        return f"""<section class="planning">
  <div class="container teamgrid">
    <div class="offer">
      <p class="kicker">{t['teams']}</p>{heading(t["teams.first"], t["teams.last"])}
      <p class="lead">{t["teams.info"]}</p>
      <a href="{self.url('tools')}" class="textLink">{t['explore']} {svg("right")}</a>
    </div>
    <div class="plan-area">
      <section class="planner" hidden aria-labelledby="plan-heading">
        <h2 id="plan-heading">{p['plan']}</h2>
        <div class="plan-body">
          <div id="summary-fields">
            <div class="plan-choice">
              <div class="labelrow" hidden><span>{p["toolsFor"]}</span>
                <button data-pick class="textLink" aria-haspopup="dialog">{svg("edit")} {p["change"]}</button>
              </div>
              {examples}
              <div class="picks" hidden></div>
              <button data-pick class="pickFirst" aria-haspopup="dialog">{svg("plus")} {p['choose']}</button>
              <small class="optional">{p['ask']}</small>
            </div>
            <div class="fields">
              <label>{p['size']}<select id="size"><option value="unknown">{p['unknown']}</option>{options}</select></label>
              <label>{p['host']}<select id="host">{hosting}</select></label>
            </div>
            <button class="button blue" id="make-plan">{p['planAction']} {svg("right")}</button>
            <small>{p['intro']}</small>
          </div>
          <div id="result" hidden>
            <div class="labelrow"><label for="plan-text">{p["purpose"]}</label>
              <button id="change-plan" class="textLink">{svg('edit')} {p['change']}</button>
            </div>
            <textarea id="plan-text" rows="5" readonly></textarea>
            <button class="button blue" id="copy-plan" data-success="{p['copied']}" data-help="{p['copyHelp']}">{p['copy']} {svg("layers")}</button>
            <small role="status"></small>
            <h3>{p["guides"]}</h3>
            <div class="guides">{''.join(guides)}</div>
            <p class="empty">{p["startPlan"]} <a class="textLink" href="{self.url("tools")}">{t["tools"]} →</a></p>
          </div>
        </div>
      </section>
      <section class="plan-guides" aria-labelledby="guide-heading">
        <h2 id="guide-heading">{p["guides"]}</h2>
        <div class="guides">{''.join(guides)}</div>
      </section>
    </div>
    <dialog aria-labelledby="choose-tools">
      <div class="labelrow"><h2 id="choose-tools">{p['choose']}</h2>
        <button data-dismiss class="square" aria-label="{t['close']}">{svg("close")}</button></div>
      <div class="picker">{''.join(checkboxes)}</div>
      <button id="apply-tools" class="button primary">{p['done']} {svg("check")}</button>
    </dialog>
  </div>
</section>
<section class="container referral">
  <div><h2>{p["partner"]}</h2><p>{p["partnerD"]}</p></div>
  <a class="button ghost" target="_blank" rel="noopener noreferrer" href="{contact}" hreflang="{'es' if self.lang == 'es' else 'en'}"
    aria-label="{p["contact"]} · {p["outside"]}">{p["contact"]} {svg("external")}</a>
</section>
<section class="container scope"><p class="kicker">{p['process']}</p><h2>{p['included']}</h2>
  <div class="deliverables">{steps}</div>
</section>
<section class="faq"><div class="container"><h2>{p["scope"]}</h2><div>{questions}</div></div></section>"""
