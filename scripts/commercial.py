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


# The story is readable without JS. The badges describe how the step starts,
# not a guarantee that the next tool will publish or save something.
STEPS = {
    'agency':   (('pixelforge', 'manual'), ('docdrop', 'manual'), ('docdrop', 'manual')),
    'events':   (('linkup', 'manual'), ('qr-forge', 'integrated'), ('linkup', 'manual')),
    'direct':   (('qr-forge', 'manual'), ('qr-forge', 'autoCount'), ('qr-forge', 'manual')),
    'business': (('device', 'manual'), ('docdrop', 'manual'), ('secretdrop', 'manual')),
    'tech':     (('statusdrop', 'autoAlert'), ('statusdrop', 'manual'), ('statusdrop', 'confirm')),
    'group':    (('trippanel', 'manual'), ('tabup', 'integrated'), ('trippanel', 'confirm')),
}


def switcher(key, label, choices):
    controls = ''.join(f'<button type="button" data-value="{value}" aria-pressed="{str(index == 0).lower()}">{name}</button>'
                       for index, (value, name) in enumerate(choices))
    return (f'<div class="guide-switch" data-toggle="{key}" role="group" aria-label="{label}" hidden>'
            f'{controls}</div>')


def variants(first, second, key='route'):
    return f'<span data-{key}="first">{first}</span><span data-{key}="second" hidden>{second}</span>'


def action(key, text, symbol='right'):
    return (f'<button type="button" class="guide-action" data-action="{key}" hidden>'
            f'{text}{svg(symbol)}</button>')


def figure_row(symbol, title, detail):
    return f'<div class="fileRow">{svg(symbol)}<div><b>{title}</b><small>{detail}</small></div></div>'


def agency_scene(i, p, embedded):
    if i == 0:
        priority = 'loading="lazy"' if embedded else 'fetchpriority="high"'
        return f"""<div class="studio-image">
          <img width="1152" height="768" {priority} src="{ART}/studio-cut-v1.webp" alt="" data-view="cut">
          <img width="1152" height="768" loading="lazy" src="{ART}/studio-original-v1.webp" alt="" data-view="source" hidden>
        </div>
        {switcher("image", p["imageCompare"], [("cut", p["cut"]), ("source", p["original"])])}
        <div class="image-file"><b>{variants("FORMA.png", "Original.webp", "image")}</b><span>1 152 × 768 px</span></div>"""
    label = p['files'] if i == 1 else p['recipient']
    rows = ''.join(f'<div class="deliverable"><img width="60" height="40" loading="lazy" alt="" '
                   f'src="{ART}/studio-{photo}-v1.webp"><b>{name}</b>{svg("lock" if i == 1 else "check")}</div>'
                   for photo, name in [('cut', 'FORMA.png'), ('original', 'Original.webp')])
    return (f'<div class="screenTitle">{label}</div>{rows}' +
            (figure_row("shield", p['bundleTotal'], "72 h") if i == 1 else figure_row("docdrop", p["groupLink"], p["expiry"])))


def event_scene(i, p):
    # The same two images are used before and after changing each route's destination.
    paper = (svg("linkup") if i == 0 else artwork("forma-static"))
    alternate = (svg("qr-forge") if i == 0 else artwork("forma-dynamic"))
    poster = f"""<div class="pass"><span>FORMA<span>.</span></span><small>LIVE / MADRID 26</small>
          {variants(paper, alternate)}</div>"""
    target = p["programme" if i == 2 else "tickets"]
    address = variants('go.example/forma', 'qr.example/r/forma')
    row = figure_row("right", target, address)
    if not i:
        return poster + row
    metric = variants(p['clicks'], p['scans'])
    return (poster + row +
            f'<div class="measure"><span>{metric} <b data-count>0</b></span>{action("scan", p["scan"], "qr-forge")}</div>'
            f'<div class="scan-reply" role="status" hidden>{p["scanResult"]} · {target}</div>')


def business_scene(i, p):
    symbol = ('lock', 'docdrop', 'key')[i]
    heading = (p['archive'], p['mailLink'], p['chatLink'])[i]
    title = ('Q4.zip', 'Q4.zip', p['zipPass'])[i]
    detail = (p['encrypted'] + ' · AES-256', '1 × ' + p['download'], p['read'])[i]
    if i == 2:
        title = variants(title, p['readDone'], 'read')
        detail = variants(detail, 'FORMA · 26', 'read')
    visual = (f'<div class="veil"><small>{heading}</small>{svg(symbol)}'
              + ('<code>drop.example/…<b>#••••</b></code>' if i == 1 else '') + '</div>')
    extra = action("reveal", variants(p['unlock'], p['demoReset'], 'read'), 'key') if i == 2 else ''
    return visual + figure_row(symbol, title, detail) + extra


def tech_scene(i, p):
    if i == 0:
        return f"""<div class="audience">{svg("lock")}{p["internal"]}</div>
          <div class="screenTitle">FORMA API <span class="lightdot warn"></span></div>
          <div class="latency-bars">
            <div><i></i>610 ms</div><div><i></i>740 ms</div>
            <small>{p["limit"]} · 500 ms</small>
          </div>
          {figure_row("statusdrop", p["latency"], "10:29 UTC")}"""
    state = p['opening' if i == 1 else 'closing']
    description = p['issue' if i == 1 else 'normal']
    stamp = ('10:34' if i == 1 else '10:46') + ' UTC'
    view = switcher('audience', p['incidentView'], [('page', p['post']), ('mail', p['emailView'])])
    public = f"""<div data-view="page">
       <div class="screenTitle">FORMA API <span class="lightdot{' warn' if i == 1 else ''}"></span></div>
       <p>{description}</p>{figure_row("statusdrop", p["investigating" if i == 1 else "resolved"], stamp)}</div>"""
    mail = f"""<div data-view="mail" hidden>
       <div class="screenTitle">{state}</div><p>{description}</p>
       {figure_row("statusdrop", "FORMA API", stamp)}</div>"""
    return view + public + mail


def group_scene(i, p, euro):
    price = euro(120)
    if i == 0:
        return (f'<div class="sea"><small>08:30 / 10:15</small><b>Coron → El Nido</b></div>'
                + figure_row("trippanel", price + ' · 4 ' + p['passenger'], 'Mia · Jo · Ari · Luca'))
    label = p['groupReview']
    balance = variants('+' + euro(90), '−' + euro(30), 'balance')
    due = variants(p['owed'], p['owes'], 'balance')
    if i == 1:
        controls = ('<div class="payer"><span>' + p['payer'] + '</span>' +
                    switcher('payer', p['payer'], [('mia', 'Mia'), ('jo', 'Jo')]) + '</div>')
    else:
        label = variants(label, p['booked'], 'confirmed')
        controls = (action('confirm', variants(p['groupIssue'], p['demoReset'], 'confirmed'), 'check') +
                    f'<small class="split-info" data-confirmed="second" hidden>{p["nothingDue"]}</small>')
    return f"""<div class="screenTitle">{label}</div>
       <div class="split"><span>{price} ÷ 4</span><b>{euro(30)} {p["each"]}</b></div>
       {controls if i == 1 else ''}
       <div class="balance"><span>{p["mia"]}<small>{due}</small></span><b>{balance}</b></div>
       {controls if i == 2 else ''}"""


def visual(key, step, p, lang, embedded):
    if key == 'agency':
        return agency_scene(step, p, embedded)
    if key == 'group':
        return group_scene(step, p, lambda n: f'€{n}' if lang == 'en' else f'{n} €')
    return {'events': event_scene, 'business': business_scene, 'tech': tech_scene}[key](step, p)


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
        bar = f'<nav class="caseBar" aria-label="{p["pick"]}">{"".join(nav)}</nav>'
        if current:
            return f"""<section class="container cases walkthrough" id="how">
  <div class="case-top">
    <a class="textLink" href="{self.url("workflows")}">{svg("back")} {t["workflows"]}</a>
    {bar}
  </div>
  {self.case_panel(current)}
</section>"""
        return f"""<section class="container cases walkthrough embedded" id="how">
  <div class="sectionHead"><div><p class="kicker">{t["workflows"]}</p><h2>{t["workflows.title"]}</h2></div>
    <a class="textLink" href="{self.url("workflows")}">{p["caseLink"]} {svg("right")}</a></div>
  {bar}
  {''.join(self.case_panel(k, embedded=True) for k in CASES)}
</section>"""

    def case_panel(self, key, embedded=False):
        p, products = self.copy, CASES[key]
        level = 'h3' if embedded else 'h1'
        labels = '<span aria-hidden="true">+</span>'.join(
            f'<a href="{self.url(k)}">{self.product_label(k)}</a>' for k in products)
        hidden = ' hidden' if embedded and key != 'agency' else ''
        routes = ''
        if key == 'events':
            routes = switcher('route', p['route'], [('static', p['short']), ('dynamic', p['dynamic'])])
            alternative = ''.join(f'<li>{p["direct"+str(j)]}</li>' for j in range(1, 4))
            routes += f'<details class="guide-fallback"><summary>{p["flowAlt"]}</summary><ol>{alternative}</ol></details>'

        def instruction(path, index):
            app, method = STEPS[path][index]
            who = p['device'] if app == 'device' else escape(self.apps[app]['name'])
            return (f'<span class="step-content"><small>{p[method]} · {who}</small>'
                    f'{p[path + str(index+1)]}</span>')

        steps, slides, captions = [], [], []
        for i, (app, _) in enumerate(STEPS[key]):
            # Confirmation happens inside TripPanel. Show the resulting expense in TabUp.
            tool = 'tabup' if key == 'group' and i == 2 else app
            label = self.product_label(tool) if tool != 'device' else f'<span class="device">{svg("lock")}{p["device"]}</span>'
            copy = instruction(key, i)
            if key == 'events':
                copy = variants(copy, instruction('direct', i))
                if tool != 'qr-forge':
                    label += '<span class="alt-product" hidden>' + self.product_label('qr-forge') + '</span>'
            captions.append(('<div class="current">' if not i else '<div>') + copy + '</div>')
            target = f'example-{key}-{i}'
            steps.append(f'<li><button type="button" data-step="{i}" aria-pressed="{str(i == 0).lower()}" '
                         f'id="{target}-step" aria-controls="{target}" disabled><span class="step-index">0{i+1}</span>{copy}</button></li>')
            slides.append(f"""<div data-slide="{i}" id="{target}" role="group" aria-labelledby="{target}-step"{'' if i == 0 else ' hidden'}>
        <div class="stagehead">{label}<span>{p['example']}</span></div>
        <div class="scene"><div class="sample art-{key} art-{i}">{visual(key, i, p, self.lang, embedded)}</div></div>
      </div>""")
        notice = {'events': 'posterPreview', 'group': 'groupPreview'}.get(key, 'previewOnly')
        href = self.url('teams') + '#case=' + key + '&amp;tools=' + ','.join(products)
        more = self.url(key) if embedded else self.url(products[0])
        return f"""<article class="caseBody" data-panel="{key}"{hidden}>
  <div class="caseText">
    <div class="guide-intro">
      <div class="logos">{labels}</div>
      <{level}>{p[key+'H']}</{level}><p>{p[key+'D']}</p>
      {routes}
    </div>
    <ol class="steps">{''.join(steps)}</ol>
    <div class="step-summary" aria-hidden="true">{''.join(captions)}</div>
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
      <small class="guide-privacy">{p[notice]}</small>
    </div>
    <small class="caption">{p[key+"Note"]}</small>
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

    def planner_diagram(self):
        # The decorative nodes show a sample until a visitor selects their tools.
        nodes = ''.join(f'<span class="edge-node" data-id="{k}">{svg(k)}</span>'
                        for k in ('docdrop', 'linkup', 'statusdrop'))
        return f"""<div class="topology" data-count="3" aria-hidden="true">
        <svg class="routes" viewBox="0 0 480 198" fill="none">
          <path d="M84 32H152C202 32 199 99 251 99H308"/>
          <path d="M84 99H308"/>
          <path d="M84 166H152C202 166 199 99 251 99H308"/>
        </svg>
        <span class="server-stack"><img src="{ART}/servers-v1.svg" width="218" height="198" alt="">
          <img class="ribbon" src="{STUDIO}/k-ribbon-v1.svg" alt="" width="52" height="56">
        </span>
        {nodes}
      </div>"""

    def planner_picker(self):
        p, t = self.copy, self.t
        items = []
        for key in ORDER:
            items.append(f'''<label>
            <span>{self.product_label(key)}<small>{t[key+'.catalog']}</small></span>
            <input name="tool" type="checkbox" value="{key}" autocomplete="off">
          </label>''')
        return f"""<dialog id="tool-dialog" aria-labelledby="choose-tools">
      <div class="dialog-head"><h2 id="choose-tools">{p['choose']}</h2>
        <button type="button" data-dismiss class="square" aria-label="{t['close']}">{svg("close")}</button></div>
      <div class="tool-list">{''.join(items)}</div>
      <div class="dialog-foot">
        <button type="button" data-dismiss class="textLink">{t['team.cancel']}</button>
        <button type="button" id="apply-tools" class="button blue">{p['done']} <span id="pick-count"></span></button>
      </div>
    </dialog>"""

    def planner_fields(self):
        p, t = self.copy, self.t
        choices = []
        for case, keys in CASES.items():
            tools = ' + '.join(escape(self.apps[k]['name']) for k in keys)
            mark = keys[-1] if case in ('events', 'business', 'group') else keys[0]
            choices.append(f'''<button type="button" class="task" data-context="{case}" data-tools="{','.join(keys)}"
              aria-pressed="false" data-test="{t['team.test.'+case]}" data-note="{t['team.note.'+case]}">
              <span class="task-icon" data-id="{mark}">{svg(mark)}</span>
              <span class="task-name"><b>{t['team.task.'+case]}</b><small>{tools}</small></span>
              <span class="picked">{svg("check")}</span>
            </button>''')
        sizes = ''.join(f'<option value="{v}" data-advice="{t["team.people."+v]}">'
                        f'{p["unknown"] if v == "unknown" else v.replace("-", "–")}</option>'
                        for v in ('unknown', '1-10', '11-50', '51-200', '201+'))
        hosts = ''.join(f'<option value="{v}" data-advice="{t["team.environment."+v]}">{p[v]}</option>'
                        for v in ('unknown', 'own', 'cloud'))
        return f"""<div id="summary-fields">
          <div class="planner-title">
            <h2 id="plan-heading" tabindex="-1">{p['plan']}</h2>
            <span class="plan-index" aria-label="{t['team.step1']}" role="img">01 / 02</span>
          </div>
          <div class="task-grid" role="group" aria-labelledby="plan-heading">
            {''.join(choices)}
            <button type="button" class="task custom" data-pick aria-pressed="false" aria-haspopup="dialog" aria-controls="tool-dialog">
              <span class="task-icon">{svg("plus")}</span>
              <span class="task-name"><b>{t['team.custom']}</b><small>{t["team.customHint"]}</small></span>
              <span class="picked">{svg("check")}</span>
            </button>
          </div>
          <div class="selection-row">
            <div id="qr-choice" hidden role="group" aria-label="{t['team.qr']}">
              <button type="button" data-mode="static">{t['team.static']}</button>
              <button type="button" data-mode="dynamic">{t['team.dynamic']}</button>
            </div>
            <span id="selection" role="status" data-prompt="{p['ask']}" data-invalid="{p['startPlan']}">{p['ask']}</span>
            <button type="button" data-pick class="textLink" hidden aria-haspopup="dialog" aria-controls="tool-dialog"
              aria-label="{t["team.adjust"]}">{svg('edit')}{p["change"]}</button>
            <button type="button" id="reset-choices" class="square" hidden title="{t['team.clear']}" aria-label="{t['team.clear']}">{svg('close')}</button>
          </div>
          <div class="fields">
            <label><span>{p['size']}</span><select id="size" autocomplete="off" data-label="{t['team.people']}">{sizes}</select></label>
            <label><span>{p['host']}</span><select id="host" autocomplete="off">{hosts}</select></label>
          </div>
          <button type="button" class="button blue" id="make-plan">{p['planAction']} {svg("right")}</button>
          <small class="plan-privacy">{svg("lock")} {p['intro']}</small>
        </div>"""

    def planner_result(self):
        p, t = self.copy, self.t
        return f"""<div id="result" hidden>
          <div class="planner-title">
            <h2 id="result-heading" tabindex="-1">{t["team.planLabel"]}</h2>
            <span class="plan-index" role="img" aria-label="{t['team.step2']}">02 / 02</span>
          </div>
          <div class="result-case">
            <strong id="case-title" data-custom="{t['team.personal']}" data-direct="{t['team.task.direct']}"></strong>
            <button type="button" id="change-plan" class="textLink" aria-label="{t['team.stepBack']}">{svg('edit')}{p['change']}</button>
          </div>
          <div class="plan-products"></div>
          <ol class="pilot">
            <li>{svg("server")}<div><b id="host-label"></b><p id="host-advice"></p></div></li>
            <li>{svg("people")}<div><b id="size-label"></b><p id="size-advice"></p></div></li>
            <li>{svg("check")}<div><b>{t['team.steps']}</b>
              <p id="trial" data-direct="{t['team.test.direct']}" data-custom="{t['team.tryCustom']}"></p></div></li>
          </ol>
          <button type="button" id="see-guides" class="textLink" aria-controls="install-guides">{t["team.guideLink"]}{svg("right")}</button>
          <div class="plan-actions">
            <button type="button" class="button blue" id="copy-plan" data-success="{p['copied']}" data-help="{p['copyHelp']}">{svg("layers")}{p['copy']}</button>
            <button type="button" class="button ghost" id="save-plan" data-help="{t['team.saveHelp']}">{svg("file")}{t['team.file']}</button>
          </div>
          <p id="feedback" role="status"></p>
          <div class="plan-end">
            <button type="button" id="read-plan" aria-expanded="false" aria-controls="plain-plan">{t["team.read"]}{svg("forward")}</button>
            <button type="button" id="clear-plan">{t['team.clear']}</button>
          </div>
          <div id="plain-plan" hidden>
            <label for="plan-text">{p['purpose']}</label>
            <textarea id="plan-text" rows="8" readonly spellcheck="false"></textarea>
          </div>
        </div>"""

    def teams(self):
        p, t = self.copy, self.t
        guides, notes = [], []
        for key in ORDER:
            label = self.product_label(key)
            source = f'{GITHUB}/{key}#readme'
            trial = {'statusdrop': 'team.test.tech', 'qr-forge': 'team.test.direct'}.get(key, 'team.trial.'+key)
            setup = (t['team.secret'] + ' ' if key == 'secretdrop' else '') + t[key+'.self']
            guides.append(f'<a class="textLink" data-guide="{key}" href="{source}">{label}{svg("external")}</a>')
            notes.append(f'''<article data-install="{key}" hidden>
        <h3><a href="{self.url(key)}">{label}</a></h3>
        <div class="requirements"><p>{setup}</p>
          <p class="tool-trial"><b>{t["team.steps"]}</b> <span>{t[trial]}</span></p></div>
        <a class="textLink" data-guide="{key}" href="{source}" aria-label="{t["team.guide"]} · {escape(self.apps[key]["name"])}">{t["team.guide"]}{svg("external")}</a>
      </article>''')
        steps = ''.join(f'<article><span>0{i}</span>{svg(icon)}<h3>{p["title"+k]}</h3><p>{p["body"+k]}</p></article>'
                        for i, (icon, k) in enumerate(zip(('box', 'server', 'shield'), 'ABC'), 1))
        pairs = [(p["faq"+i], p["ans"+i]) for i in '123']
        pairs.extend([(t['team.price'], t['team.cost']), (t['team.faqPlan'], t['team.ansPlan'])])
        questions = ''.join(f'<details name="questions"><summary>{q}{svg("plus")}</summary>'
                            f'<p>{answer}</p></details>' for q, answer in pairs)
        contact = 'https://hesperialabs.com' + ('/es' if self.lang == 'es' else '') + '/company/contact/'
        return f"""<section class="planning team-hero">
  <div class="container teamgrid">
    <div class="offer">
      <p class="kicker">{t['teams']}</p>{heading(t["teams.first"], t["teams.last"])}
      <p class="lead">{t["teams.info"]}</p>
      <a href="{self.url('tools')}" class="textLink">{t['team.try']} {svg("right")}</a>
      {self.planner_diagram()}
    </div>
    <div class="plan-area">
      <section class="planner" hidden aria-labelledby="plan-heading">
        <div class="plan-body">
          {self.planner_fields()}
          {self.planner_result()}
        </div>
      </section>
      <section class="plan-guides" aria-labelledby="guide-heading">
        <h2 id="guide-heading">{p["guides"]}</h2>
        <p>{t["team.fallback"]}</p>
        <div class="guides">{''.join(guides)}</div>
      </section>
    </div>
    {self.planner_picker()}
  </div>
</section>
<section id="install-guides" class="container" aria-labelledby="guide-title" hidden>
  <p class="kicker">{p['guides']}</p>
  <h2 id="guide-title" tabindex="-1">{t["team.requirements"]}</h2>
  <p id="case-note" hidden data-direct="{t['team.note.direct']}"></p>
  <div class="setup-list">{''.join(notes)}</div>
  <p class="plan-limit">{t['team.scope']}</p>
</section>
<section class="container scope" id="preflight"><p class="kicker">{p['process']}</p><h2>{p['included']}</h2>
  <div class="deliverables">{steps}</div>
</section>
<section class="container referral">
  <div><p class="kicker">{t["team.opter"]}</p><h2>{p["partner"]}</h2><p>{p["partnerD"]}</p></div>
  <a class="button ghost" target="_blank" rel="noopener noreferrer" href="{contact}" hreflang="{'es' if self.lang == 'es' else 'en'}"
    aria-label="{p["contact"]} · {p["outside"]}">{p["contact"]} {svg("external")}</a>
</section>
<section class="faq"><div class="container"><h2>{p["scope"]}</h2><div>{questions}</div></div></section>"""
