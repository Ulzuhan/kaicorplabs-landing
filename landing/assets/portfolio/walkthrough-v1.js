// All actions below affect this example only. No credentials or network calls.
((mount) => {
  // Select the compact layout before painting the guide. Without this file,
  // the numbered list and the alternative QR instructions stay readable.
  document.documentElement.classList.add('has-guide');
  function start() {
    try { mount(); }
    catch (error) {
      document.documentElement.classList.remove('has-guide');
      throw error;
    }
  }
  if (document.readyState === 'loading') {
    document.addEventListener('readystatechange', start, {once:true});
  } else start();
})(function mountWalkthrough() {
  'use strict';
  const area = document.querySelector('.walkthrough');
  if (!area) return;
  const embedded = area.classList.contains('embedded');
  const tabs = [...area.querySelectorAll('[data-case]')];
  const stories = new Map();
  const languages = document.querySelectorAll('.kn-languages a');

  function selectCase(key) {
    tabs.forEach(tab => {
      if (tab.dataset.case === key) tab.setAttribute('aria-current', 'true');
      else tab.removeAttribute('aria-current');
    });
    for (const [name, story] of stories) story.article.hidden = key !== name;
  }

  function setup(article) {
    const key = article.dataset.panel;
    const all = selector => [...article.querySelectorAll(selector)];
    const steps = all('[data-step]');
    const slides = all('[data-slide]');
    const viewer = article.querySelector('.caseViewer');
    const footer = viewer.querySelector('.stagefoot');
    const more = article.querySelector('[data-more]');
    const plan = article.querySelector('.choices .primary');
    const fullPlan = plan.href;
    const links = all('.logos a');
    const products = new Map(links.map(link => [link.querySelector('[data-id]').dataset.id, link]));
    const directPlan = new URL(fullPlan);
    if (key === 'events') directPlan.hash = 'case=events&tools=qr-forge';
    const state = {route:'static', image:'cut', audience:'page', payer:'mia', read:false, confirmed:false};
    const visits = {static:0, dynamic:0};
    let current = 0;

    const captions = all('.step-summary > div');
    article.classList.add('guided');

    function show(which, second) {
      all('[data-' + which + ']').forEach(el => {
        el.hidden = (el.dataset[which] === 'second') !== second;
      });
    }

    // Share only the case, route and step. Simulated actions always start fresh.
    function updateAddress(replace) {
      const route = state.route === 'dynamic' ? 'dynamic' : 'step';
      const marker = route + '-' + (current + 1);
      const suffix = marker === 'step-1' ? '' : marker;
      const hash = embedded ? '#how-' + key + (suffix ? '-' + marker : '') : suffix ? '#' + marker : '';
      if (replace && location.hash !== hash) {
        history.replaceState(history.state, '', location.pathname + location.search + hash);
      }
      for (const link of languages) link.hash = hash;
      if (embedded) more.hash = suffix;
    }

    function render() {
      const dynamic = state.route === 'dynamic';
      show('route', dynamic);
      show('image', state.image === 'source');
      show('read', state.read);
      show('balance', state.payer === 'jo');
      show('confirmed', state.confirmed);
      article.dataset.variant = state.route;
      if (key === 'events') {
        links[0].hidden = dynamic;
        links[0].nextElementSibling.hidden = dynamic;
      }
      all('.alt-product').forEach(el => {
        el.hidden = !dynamic;
        el.previousElementSibling.hidden = dynamic;
      });
      all('[data-view]').forEach(el => {
        el.hidden = ![state.image, state.audience].includes(el.dataset.view);
      });
      all('[data-toggle]').forEach(group => {
        for (const button of group.querySelectorAll('button')) {
          button.setAttribute('aria-pressed', String(state[group.dataset.toggle] === button.dataset.value));
        }
      });
      all('[data-count]').forEach(el => { el.textContent = String(visits[state.route]); });
      steps.forEach((step, i) => step.setAttribute('aria-pressed', String(i === current)));
      slides.forEach((slide, i) => {
        slide.hidden = i !== current;
        captions[i].classList.toggle('current', i === current);
      });
      footer.querySelector('b').textContent = String(current+1).padStart(2,'0');
      plan.href = dynamic ? directPlan.href : fullPlan;
      if (!embedded) {
        const app = dynamic ? 'qr-forge' : slides[current].querySelector('[data-id]')?.dataset.id;
        more.href = (products.get(app) || links[0]).href;
      }
    }

    function display(index, update) {
      current = (index + slides.length) % slides.length;
      all('.scan-reply').forEach(el => { el.hidden = true; });
      render();
      updateAddress(update);
    }

    steps.forEach((button, i) => {
      button.disabled = false;
      button.addEventListener('click', () => {
        display(i, true);
        if (matchMedia('(max-width:775px)').matches) {
          viewer.querySelector('.demo-stage').scrollIntoView({block:'nearest'});
        }
      });
    });
    footer.hidden = false;
    all('[data-shift]').forEach(button => {
      button.addEventListener('click', () => display(current + Number(button.dataset.shift), true));
    });
    all('.guide-fallback').forEach(el => { el.hidden = true; });
    all('[data-toggle]').forEach(group => {
      group.hidden = false;
      group.addEventListener('click', event => {
        const choice = event.target.closest('[data-value]');
        if (!choice) return;
        const prop = group.dataset.toggle;
        if (state[prop] === choice.dataset.value) return;
        state[prop] = choice.dataset.value;
        if (prop === 'payer') state.confirmed = false;
        if (prop === 'route') display(current, true);
        else render();
      });
    });
    all('[data-action]').forEach(button => {
      button.hidden = false;
      button.addEventListener('click', () => {
        switch (button.dataset.action) {
          case 'scan':
            visits[state.route]++;
            slides[current].querySelector('.scan-reply').hidden = false;
            break;
          case 'reveal': state.read = !state.read; break;
          case 'confirm':
            if (state.confirmed) {
              state.payer = 'mia';
              state.confirmed = false;
              display(0, true);
              steps[0].focus();
              return;
            }
            state.confirmed = true;
        }
        render();
      });
    });
    render();
    return {article, select:()=>updateAddress(true), restore(route, index) {
      state.route = key === 'events' && route === 'dynamic' ? 'dynamic' : 'static';
      display(index, false);
    }};
  }

  for (const article of area.querySelectorAll('[data-panel]')) stories.set(article.dataset.panel, setup(article));
  if (embedded) {
    for (const tab of tabs) tab.addEventListener('click', event => {
      if (event.button !== 0 || event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
      event.preventDefault();
      const key = tab.dataset.case;
      selectCase(key);
      stories.get(key).select();
    });
  }

  function restore() {
    const fragment = location.hash.slice(1);
    if (embedded) {
      const match = /^how-([a-z]+)(?:-(step|dynamic)-([123]))?$/.exec(fragment);
      if (!match || !stories.has(match[1])) return;
      selectCase(match[1]);
      stories.get(match[1]).restore(match[2], Number(match[3] || 1)-1);
      area.scrollIntoView({block:'start'});
    } else {
      const match = /^(step|dynamic)-([123])$/.exec(fragment);
      if (!match && fragment) return;
      stories.values().next().value.restore(match?.[1], Number(match?.[2] || 1)-1);
      if (match && matchMedia('(max-width:775px)').matches) {
        // Open a shared step with the instruction and the controls in view.
        const anchor = area.querySelector('[data-toggle="route"], .steps');
        anchor.scrollIntoView({block:'start'});
      }
    }
  }
  const initialHash = location.hash;
  restore();
  // WebKit may restore a previous scroll offset after the initial fragment is handled.
  // Re-align a shared step once, without overriding back/forward cache navigation.
  if (initialHash) window.addEventListener('pageshow', event => {
    if (!event.persisted) requestAnimationFrame(() => {
      if (location.hash === initialHash) restore();
    });
  }, {once:true});
  window.addEventListener('hashchange', restore);
});
