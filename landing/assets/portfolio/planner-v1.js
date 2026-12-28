// This planner has no backend. Only predefined identifiers may enter the fragment.
(() => {
  'use strict';
  const byId = id => document.getElementById(id);
  const planner = document.querySelector('.planner');
  const dialog = byId('tool-dialog');
  if (!planner || !dialog?.showModal || !window.URLSearchParams) return;

  const fields = byId('summary-fields');
  const result = byId('result');
  const selection = byId('selection');
  const title = byId('case-title');
  const trial = byId('trial');
  const summary = byId('plan-text');
  const status = byId('feedback');
  const pickers = [...fields.querySelectorAll('[data-pick]')];
  const options = [byId('size'), byId('host')];
  const goals = [...fields.querySelectorAll('[data-context]')];
  const tools = new Map([...dialog.querySelectorAll('input[name=tool]')].map(input => {
    const label = input.labels[0].querySelector('.product');
    const note = document.querySelector('[data-install="' + input.value + '"]');
    return [input.value, {input, label, name: label.textContent.trim(), note}];
  }));
  const qr = byId('qr-choice');
  const diagram = document.querySelector('.topology');
  const diagramDefaults = [...diagram.querySelectorAll('.edge-node')].map(node => node.dataset.id);
  const languages = document.querySelectorAll('.kn-languages a');
  const text = el => el.textContent.trim();
  const matches = (a, b) => a.length === b.length && a.every(key => b.includes(key));
  let chosen = [];
  let goal = null;
  let revision = 0;

  // A partial, modified or unrelated set cannot carry the old instructions.
  // Events also has a direct, dynamic route using QR-Forge alone.
  function choose(ids, context) {
    const allowed = [...tools.keys()].filter(key => ids.includes(key));
    const expected = context?.dataset.tools.split(',') || [];
    if (context && matches(allowed, expected)) {
      goal = context;
      chosen = expected;
    } else {
      goal = context?.dataset.context === 'events' && matches(allowed, ['qr-forge']) ? context : null;
      chosen = allowed;
    }
  }

  function save(show, push = false) {
    const params = new URLSearchParams();
    if (goal) params.set('case', goal.dataset.context);
    if (chosen.length) params.set('tools', chosen.join(','));
    for (const select of options) {
      if (select.value !== 'unknown') params.set(select.id, select.value);
    }
    if (show) params.set('view', 'plan');
    const fragment = params.toString();
    const url = new URL(location.href);
    url.hash = fragment;
    if (url.href !== location.href) {
      if (push) history.pushState({plannerResult: fragment}, '', url);
      else history.replaceState(history.state, '', url);
    }
    for (const link of languages) link.hash = fragment;
  }

  function drawTools() {
    const ids = chosen.length ? chosen : diagramDefaults;
    diagram.dataset.count = Math.min(ids.length, 3);
    diagram.querySelectorAll('.edge-node').forEach((node, i) => {
      if (!ids[i]) return;
      node.dataset.id = ids[i];
      if (i === 2 && ids.length > 3) node.textContent = '+' + (ids.length - 2);
      else node.replaceChildren(tools.get(ids[i]).label.querySelector('svg').cloneNode(true));
    });
  }

  function readText(open) {
    byId('plain-plan').hidden = !open;
    byId('read-plan').setAttribute('aria-expanded', String(open));
  }

  function buildSummary(direct) {
    const items = chosen.map(key => tools.get(key));
    title.textContent = direct ? title.dataset.direct : (goal ? text(goal.querySelector('b')) : title.dataset.custom);
    result.querySelector('.plan-products').replaceChildren(...items.map(tool => tool.label.cloneNode(true)));
    const lines = ['KaiCorp Labs · ' + text(byId('result-heading')), text(title),
      items.map(t => t.name).join(' + '), ''];
    for (const select of options) {
      const option = select.selectedOptions[0];
      const label = select.dataset.label || text(select.labels[0].querySelector('span'));
      const heading = label + ' · ' + text(option);
      byId(select.id + '-label').textContent = heading;
      byId(select.id + '-advice').textContent = option.dataset.advice;
      lines.push(heading, option.dataset.advice, '');
    }
    const single = items.length === 1;
    const testFor = item => text(item.note.querySelector('.tool-trial span'));
    trial.textContent = direct ? trial.dataset.direct : goal ? goal.dataset.test :
      (single ? testFor(items[0]) : trial.dataset.custom);
    lines.push(text(trial.previousElementSibling), text(trial), '', text(byId('guide-title')));
    const note = byId('case-note');
    note.textContent = direct ? note.dataset.direct : goal?.dataset.note || '';
    note.hidden = !goal;
    if (goal) lines.push(text(note));
    for (const item of items) {
      const test = item.note.querySelector('.tool-trial');
      test.hidden = single || Boolean(goal);
      lines.push('', item.name, text(item.note.querySelector('.requirements > p')));
      if (!test.hidden) lines.push(text(test));
      lines.push(item.note.querySelector('[data-guide]').href);
    }
    lines.push('', text(document.querySelector('.plan-limit')));
    summary.value = lines.join('\n');
    summary.scrollTop = 0;
  }

  function render(show = false, push = false) {
    revision++;
    const events = goal?.dataset.context === 'events';
    const direct = events && chosen.length === 1;
    const empty = !chosen.length;
    show = show && !empty;
    fields.hidden = show;
    result.hidden = !show;
    planner.setAttribute('aria-labelledby', show ? 'result-heading' : 'plan-heading');
    byId('install-guides').hidden = !show;
    byId('preflight').hidden = show;
    for (const [key, tool] of tools) tool.note.hidden = !show || !chosen.includes(key);
    for (const key of chosen) byId('install-guides').querySelector('.setup-list').append(tools.get(key).note);
    for (const button of goals) button.setAttribute('aria-pressed', String(button === goal));
    qr.hidden = !events;
    for (const button of qr.querySelectorAll('button')) {
      button.setAttribute('aria-pressed', String(button.dataset.mode === (direct ? 'dynamic' : 'static')));
    }
    const eventButton = fields.querySelector('[data-context="events"]');
    eventButton.querySelector('small').textContent = direct ? tools.get('qr-forge').name :
      eventButton.dataset.tools.split(',').map(key => tools.get(key).name).join(' + ');
    pickers[0].setAttribute('aria-pressed', String(!empty && !goal));
    pickers[1].hidden = empty;
    byId('reset-choices').hidden = empty && options.every(select => select.value === 'unknown');
    selection.classList.remove('warning');
    selection.textContent = empty ? selection.dataset.prompt : chosen.map(key => tools.get(key).name).join(' + ');
    status.textContent = '';
    readText(false);
    if (show) buildSummary(direct);
    else {
      summary.value = '';
      result.querySelector('.plan-products').replaceChildren();
    }
    drawTools();
    save(show, push);
    planner.hidden = false;
  }

  function restore() {
    if (dialog.open) dialog.close();
    const params = new URLSearchParams(location.hash.slice(1));
    const context = goals.find(el => el.dataset.context === params.get('case'));
    const ids = params.get('tools') ?? context?.dataset.tools ?? '';
    choose(ids.split(','), context);
    for (const select of options) {
      // Also accept a literal '+' in older, hand-written 201+ links.
      const value = params.get(select.id);
      const choice = select.id === 'size' && value === '201 ' ? '201+' : value;
      select.value = [...select.options].some(opt => opt.value === choice) ? choice : 'unknown';
    }
    render(params.get('view') === 'plan');
  }

  function focusOn(node) {
    node.focus({preventScroll:true});
    const rect = node.getBoundingClientRect();
    if (rect.top < 76 || rect.bottom > innerHeight) node.scrollIntoView({block:'start'});
  }

  for (const button of goals) button.addEventListener('click', () => {
    if (button === goal) return;
    choose(button.dataset.tools.split(','), button);
    render();
  });
  for (const button of qr.querySelectorAll('button')) button.addEventListener('click', () => {
    choose(button.dataset.mode === 'dynamic' ? ['qr-forge'] : goal.dataset.tools.split(','), goal);
    render();
  });
  for (const select of options) select.addEventListener('change', () => render());

  function checked() {
    return [...tools.keys()].filter(key => tools.get(key).input.checked);
  }
  function count() {
    const n = checked().length;
    byId('pick-count').textContent = '(' + n + ')';
    byId('apply-tools').disabled = !n;
  }
  for (const button of pickers) button.addEventListener('click', () => {
    for (const [key, tool] of tools) tool.input.checked = chosen.includes(key);
    count();
    button.focus({preventScroll:true});
    dialog.showModal();
    dialog.querySelector('.tool-list').scrollTop = 0;
  });
  for (const button of dialog.querySelectorAll('[data-dismiss]')) button.addEventListener('click', () => dialog.close());
  dialog.addEventListener('change', count);
  byId('apply-tools').addEventListener('click', () => {
    choose(checked(), goal);
    dialog.close();
    render();
    focusOn(pickers[1]);
  });
  byId('make-plan').addEventListener('click', () => {
    if (!chosen.length) {
      selection.textContent = selection.dataset.invalid;
      selection.classList.add('warning');
      focusOn(goals[0]);
      return;
    }
    render(true, true);
    focusOn(byId('result-heading'));
  });
  byId('change-plan').addEventListener('click', () => {
    if (history.state?.plannerResult === location.hash.slice(1)) history.back();
    else {render(); focusOn(byId('plan-heading'));}
  });
  byId('see-guides').addEventListener('click', () => {
    const heading = byId('guide-title');
    heading.focus({preventScroll:true});
    heading.scrollIntoView({block:'start'});
  });
  function reset() {
    choose([], null);
    options.forEach(select => { select.value = 'unknown'; });
    render();
    focusOn(byId('plan-heading'));
  }
  byId('clear-plan').addEventListener('click', reset);
  byId('reset-choices').addEventListener('click', reset);

  // Clipboard access and file creation only happen in response to these buttons.
  byId('read-plan').addEventListener('click', () => readText(byId('plain-plan').hidden));
  function manual(button) {
    readText(true);
    summary.focus();
    summary.select();
    status.textContent = button.dataset.help;
  }
  byId('copy-plan').addEventListener('click', async event => {
    const button = event.currentTarget;
    const atClick = revision;
    try {
      await navigator.clipboard.writeText(summary.value);
      if (atClick === revision) status.textContent = button.dataset.success;
    } catch {
      if (atClick === revision) manual(button);
    }
  });
  byId('save-plan').addEventListener('click', event => {
    try {
      const link = document.createElement('a');
      link.href = URL.createObjectURL(new Blob([summary.value], {type:'text/plain;charset=utf-8'}));
      link.download = 'kaicorp-labs-plan-' + document.documentElement.lang + '.txt';
      document.body.append(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(link.href), 30000);
    } catch {
      manual(event.currentTarget);
    }
  });
  window.addEventListener('hashchange', () => {
    restore();
    focusOn(byId(result.hidden ? 'plan-heading' : 'result-heading'));
  });
  window.addEventListener('pageshow', event => { if (event.persisted) restore(); });
  restore();
})();
