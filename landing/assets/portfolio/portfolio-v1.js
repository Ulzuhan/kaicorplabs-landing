// Enhance ordinary links and lists. Never send the plan to a service.
(() => {
  const embedded = document.querySelector('.cases.embedded');
  if (embedded) {
    const links = [...embedded.querySelectorAll('[data-case]')];
    const articles = [...embedded.querySelectorAll('[data-panel]')];
    function select(key) {
      if (!links.some(link => link.dataset.case === key)) return;
      links.forEach(link => {
        if (link.dataset.case === key) link.setAttribute('aria-current', 'true');
        else link.removeAttribute('aria-current');
      });
      articles.forEach(article => { article.hidden = article.dataset.panel !== key; });
      for (const link of document.querySelectorAll('.kn-languages a')) link.hash = 'how-' + key;
    }
    links.forEach(link => link.addEventListener('click', event => {
      if (event.button !== 0 || event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
      event.preventDefault();
      select(link.dataset.case);
      history.replaceState(history.state, '', '#how-' + link.dataset.case);
    }));
    const restore = () => {
      if (!location.hash.startsWith('#how-')) return;
      select(location.hash.slice(5));
      if (links.some(link => '#how-' + link.dataset.case === location.hash)) embedded.scrollIntoView();
    };
    restore();
    window.addEventListener('hashchange', restore);
  }

  for (const article of document.querySelectorAll('[data-panel]')) {
    const slides = [...article.querySelectorAll('[data-slide]')];
    const steps = [...article.querySelectorAll('[data-step]')];
    const footer = article.querySelector('.stagefoot');
    const more = article.querySelector('[data-more]');
    const products = [...article.querySelectorAll('.logos a')];
    let current = 0;
    const display = index => {
      current = (index + slides.length) % slides.length;
      steps.forEach((button, i) => button.setAttribute('aria-pressed', String(i === current)));
      slides.forEach((slide, i) => { slide.hidden = i !== current; });
      footer.querySelector('b').textContent = String(current + 1).padStart(2, '0');
      const id = slides[current].querySelector('[data-id]').dataset.id;
      if (!embedded) more.href = products.find(link => link.firstElementChild.dataset.id === id).href;
    };
    steps.forEach((step, i) => {
      step.disabled = false;
      step.addEventListener('click', () => display(i));
    });
    footer.hidden = false;
    footer.querySelectorAll('button').forEach(button => {
      button.addEventListener('click', () => display(current + Number(button.dataset.shift)));
    });
  }

  const planner = document.querySelector('.planner');
  if (!planner) return;
  const byId = id => document.getElementById(id);
  const dialog = document.querySelector('.planning dialog');
  const tools = [...dialog.querySelectorAll('input[name=tool]')];
  const contexts = [...planner.querySelectorAll('[data-context]')];
  const fields = byId('summary-fields');
  const result = byId('result');
  const summary = byId('plan-text');
  const copy = byId('copy-plan');
  const status = result.querySelector('[role=status]');
  const picks = fields.querySelector('.picks');
  const selects = [byId('size'), byId('host')];
  const draft = { tools: [], context: null };

  // Only recognized options go into the fragment or the language links.
  function save() {
    const params = new URLSearchParams();
    if (draft.context) params.set('case', draft.context.dataset.context);
    if (draft.tools.length) params.set('tools', draft.tools.map(input => input.value).join(','));
    for (const select of selects) {
      if (select.value !== 'unknown') params.set(select.id, select.value);
    }
    if (!result.hidden) params.set('view', 'plan');
    const hash = params.toString();
    const url = new URL(location.href);
    url.hash = hash;
    if (location.href !== url.href) history.replaceState(history.state, '', url);
    for (const link of document.querySelectorAll('.kn-languages a')) link.hash = hash;
  }

  function render() {
    const empty = !draft.tools.length;
    picks.hidden = fields.querySelector('.labelrow').hidden = empty;
    fields.querySelector('.pickFirst').hidden = fields.querySelector('.optional').hidden = !empty;
    contexts.forEach(node => { node.hidden = node !== draft.context; });
    picks.replaceChildren(...draft.tools.map(input => input.previousElementSibling.cloneNode(true)));
    result.querySelector('.empty').hidden = !empty;
    for (const link of result.querySelectorAll('[data-guide]')) {
      link.hidden = !draft.tools.some(input => input.value === link.dataset.guide);
    }
    const products = draft.tools.map(input => input.previousElementSibling.textContent);
    const lines = [
      'KaiCorp Labs · ' + result.querySelector('label').textContent,
      draft.context?.textContent,
      products.length ? products.join(' + ') : '',
      ...selects.map(select => select.labels[0].firstChild.textContent + ' · ' + select.selectedOptions[0].textContent)
    ];
    summary.value = lines.filter(Boolean).join('\n');
    status.textContent = '';
    save();
  }

  function restore() {
    const params = new URLSearchParams(location.hash.slice(1));
    const ids = (params.get('tools') || '').split(',');
    draft.tools = tools.filter(input => ids.includes(input.value));
    draft.context = draft.tools.length && contexts.find(el => el.dataset.context === params.get('case')) || null;
    for (const select of selects) {
      select.value = [...select.options].some(opt => opt.value === params.get(select.id)) ? params.get(select.id) : 'unknown';
    }
    fields.hidden = params.get('view') === 'plan';
    result.hidden = !fields.hidden;
    render();
    planner.hidden = false;
  }

  fields.querySelectorAll('[data-pick]').forEach(button => button.addEventListener('click', () => {
    tools.forEach(input => { input.checked = draft.tools.includes(input); });
    button.focus({ preventScroll: true });
    dialog.showModal();
  }));
  dialog.querySelector('[data-dismiss]').addEventListener('click', () => dialog.close());
  byId('apply-tools').addEventListener('click', () => {
    const selected = tools.filter(input => input.checked);
    if (!selected.some(input => draft.tools.includes(input))) draft.context = null;
    draft.tools = selected;
    dialog.close();
    render();
    fields.querySelector(draft.tools.length ? '.labelrow button' : '.pickFirst').focus();
  });
  selects.forEach(select => select.addEventListener('change', save));
  function viewPlan(show) {
    fields.hidden = show;
    result.hidden = !show;
    render();
    (show ? summary : byId('make-plan')).focus({ preventScroll: true });
    planner.scrollIntoView({ block: 'nearest' });
  }
  byId('make-plan').addEventListener('click', () => viewPlan(true));
  byId('change-plan').addEventListener('click', () => viewPlan(false));
  copy.addEventListener('click', async () => {
    try {
      await navigator.clipboard.writeText(summary.value);
      status.textContent = copy.dataset.success;
    } catch {
      summary.focus();
      summary.select();
      status.textContent = copy.dataset.help;
    }
  });
  restore();
  window.addEventListener('hashchange', restore);
  window.addEventListener('pageshow', event => { if (event.persisted) restore(); });
})();
