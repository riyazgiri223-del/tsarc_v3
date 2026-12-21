/* tsarc v3 — app shell: category filter, alphabetical event index, event view, hover preview */
(() => {
  'use strict';

  const CONTRIBUTE_URL = 'https://forms.gle/Nr3HUnL9G2oaVdBa7';

  const CATS = [
    { key: 'ARCHITECTURE & CONSTRUCTION', label: 'Architecture & Construction', c: '#A8641F' },
    { key: 'COMMUNICATIONS', label: 'Communications', c: '#2C6BB0' },
    { key: 'COMPUTER SCIENCE', label: 'Computer Science', c: '#6350B8' },
    { key: 'LEADERSHIP', label: 'Leadership', c: '#1B8574' },
    { key: 'MANUFACTURING & TRANSPORTATION', label: 'Manufacturing & Transportation', c: '#B0492F' },
    { key: 'STEM & THE ARTS', label: 'STEM & the Arts', c: '#A6477A' },
    { key: 'TECHNOLOGY & RESEARCH', label: 'Technology & Research', c: '#4C7A27' },
  ];
  const CAT_BY_KEY = new Map(CATS.map(c => [c.key, c]));

  const TYPES = {
    video:    { label: 'Video',    c: '#B0492F', bg: 'rgba(176, 73, 47, .10)' },
    document: { label: 'Document', c: '#2C6BB0', bg: 'rgba(44, 107, 176, .10)' },
    pdf:      { label: 'PDF',      c: '#A8641F', bg: 'rgba(168, 100, 31, .11)' },
    website:  { label: 'Website',  c: '#1B8574', bg: 'rgba(27, 133, 116, .10)' },
    article:  { label: 'Article',  c: '#5F6470', bg: 'rgba(95, 100, 112, .10)' },
    social:   { label: 'Social',   c: '#A6477A', bg: 'rgba(166, 71, 122, .10)' },
    audio:    { label: 'Audio',    c: '#6350B8', bg: 'rgba(99, 80, 184, .10)' },
  };
  const typeMeta = t => TYPES[t] || TYPES.website;

  const S = 'stroke="currentColor" fill="none" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"';
  const ICON = {
    arrow: `<svg viewBox="0 0 24 24" ${S}><line x1="5" y1="12" x2="19" y2="12"/><polyline points="13 6 19 12 13 18"/></svg>`,
    back: `<svg viewBox="0 0 24 24" ${S}><line x1="19" y1="12" x2="5" y2="12"/><polyline points="11 6 5 12 11 18"/></svg>`,
    go: `<svg viewBox="0 0 24 24" ${S}><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/></svg>`,
    video: `<svg viewBox="0 0 24 24" ${S}><polygon points="8 5.5 19 12 8 18.5 8 5.5"/></svg>`,
    document: `<svg viewBox="0 0 24 24" ${S}><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><polyline points="14 3 14 8 19 8"/><line x1="9" y1="13" x2="15" y2="13"/><line x1="9" y1="17" x2="15" y2="17"/></svg>`,
    pdf: `<svg viewBox="0 0 24 24" ${S}><path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><polyline points="14 3 14 8 19 8"/><path d="M9 17v-4h1.6a1.3 1.3 0 0 1 0 2.6H9"/><path d="M14 17v-4h1.3a1.6 1.6 0 0 1 1.7 1.6v.8a1.6 1.6 0 0 1-1.7 1.6H14"/></svg>`,
    website: `<svg viewBox="0 0 24 24" ${S}><circle cx="12" cy="12" r="9"/><path d="M3 12h18"/><path d="M12 3a14 14 0 0 1 3.8 9 14 14 0 0 1-3.8 9 14 14 0 0 1-3.8-9A14 14 0 0 1 12 3z"/></svg>`,
    article: `<svg viewBox="0 0 24 24" ${S}><rect x="3.5" y="5" width="17" height="14" rx="2"/><line x1="7.5" y1="9" x2="13" y2="9"/><line x1="7.5" y1="12.5" x2="16.5" y2="12.5"/><line x1="7.5" y1="16" x2="14" y2="16"/></svg>`,
    social: `<svg viewBox="0 0 24 24" ${S}><path d="M21 11.5a8.4 8.4 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.4 8.4 0 0 1-3.8-.9L3 21l1.9-5.7a8.4 8.4 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.5 8.4 8.4 0 0 1 3.8-1h.5a8.5 8.5 0 0 1 8 8z"/></svg>`,
    audio: `<svg viewBox="0 0 24 24" ${S}><path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/></svg>`,
  };

  const el = {
    view: document.getElementById('view'),
    chips: document.getElementById('chips'),
    preview: document.getElementById('preview'),
    sr: document.getElementById('sr'),
  };

  const state = {
    events: [],
    bySlug: new Map(),
    byId: new Map(),
    cat: 'ALL',
    route: { view: 'home', slug: null },
  };

  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, ch => (
    { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]
  ));
  const alpha = (a, b) => a.title.localeCompare(b.title, undefined, { numeric: true, sensitivity: 'base' });

  // ---------- routing ----------
  function parseHash() {
    const raw = location.hash.replace(/^#\/?/, '');
    if (raw.startsWith('e/')) {
      return { view: 'event', slug: decodeURIComponent(raw.slice(2).split('?')[0]) };
    }
    return { view: 'home', slug: null };
  }

  function onHashChange() {
    const r = parseHash();
    const changedView = r.view !== state.route.view || r.slug !== state.route.slug;
    state.route = r;
    hidePreview();
    render();
    if (changedView) window.scrollTo({ top: 0, behavior: 'auto' });
  }

  // ---------- render ----------
  function render() {
    if (state.route.view === 'event') renderEvent(state.route.slug);
    else renderHome();
  }

  function chipCounts() {
    const counts = new Map();
    for (const e of state.events) counts.set(e.tsaCategory, (counts.get(e.tsaCategory) || 0) + 1);
    return counts;
  }

  function renderChips() {
    const counts = chipCounts();
    const items = [{ key: 'ALL', label: 'All events', n: state.events.length, c: null }]
      .concat(CATS.map(c => ({ key: c.key, label: c.label, n: counts.get(c.key) || 0, c: c.c })));
    el.chips.innerHTML = items.map(it => `
      <button class="chip" type="button" data-cat="${esc(it.key)}" aria-pressed="${state.cat === it.key}"${it.c ? ` style="--c:${it.c}"` : ''}>
        ${it.c ? '<span class="dot" aria-hidden="true"></span>' : ''}
        <span>${esc(it.label)}</span>
        <span class="n">${it.n}</span>
      </button>`).join('');
    el.chips.hidden = false;
  }

  function renderHome() {
    renderChips();
    const groups = [];
    for (const cat of CATS) {
      if (state.cat !== 'ALL' && state.cat !== cat.key) continue;
      const evs = state.events
        .filter(e => e.tsaCategory === cat.key)
        .sort((a, b) => a.name.localeCompare(b.name, undefined, { sensitivity: 'base' }));
      if (evs.length) groups.push({ cat, evs });
    }

    el.view.innerHTML = groups.map(({ cat, evs }) => `
      <section class="cat-group" aria-label="${esc(cat.label)}">
        <div class="cat-head" style="--c:${cat.c}">
          <span class="dot" aria-hidden="true"></span>
          <h2>${esc(cat.label)}</h2>
          <span class="rule" aria-hidden="true"></span>
          <span class="cat-n">${evs.length} ${evs.length === 1 ? 'event' : 'events'}</span>
        </div>
        <div class="ev-grid">
          ${evs.map(e => `
            <a class="ev-row${e.examples.length === 0 ? ' ev-zero' : ''}" href="#/e/${encodeURIComponent(e.slug)}">
              <span class="ev-name"><b>${esc(e.name)}</b></span>
              <span class="ev-right">
                <span class="ev-count" title="${e.examples.length} entries">${e.examples.length}</span>
                <span class="ev-arrow" aria-hidden="true">${ICON.arrow}</span>
              </span>
            </a>`).join('')}
        </div>
      </section>`).join('') || emptyBlock('Nothing here', 'Pick another category to see events.');

    document.title = 'tsarc — TSA Resource Center';
    el.sr.textContent = `${state.events.length} events`;
  }

  function emptyBlock(title, body) {
    return `<div class="empty"><h3>${title}</h3><p>${body}</p></div>`;
  }

  function countLabel(n) {
    return `${n} ${n === 1 ? 'entry' : 'entries'}`;
  }

  function renderEvent(slug) {
    el.chips.hidden = true;
    el.chips.innerHTML = '';
    const ev = state.bySlug.get(slug);
    if (!ev) {
      el.view.innerHTML = `
        <a class="back" href="#/">${ICON.back}<span>All events</span></a>
        ${emptyBlock('Event not found', 'That event does not exist. <a href="#/">Back to all events</a>.')}`;
      document.title = 'Not found — tsarc';
      return;
    }
    const cat = CAT_BY_KEY.get(ev.tsaCategory);
    const catLabel = cat ? cat.label : ev.tsaCategory;
    const catColor = cat ? cat.c : '#8A8F99';

    const all = ev.examples;
    const totalAll = all.length;
    const examples = all.filter(x => x.kind === 'example').sort(alpha);
    const resources = all.filter(x => x.kind !== 'example').sort(alpha);

    const descHTML = ev.description
      ? `<p class="ev-desc">${esc(ev.description)}</p>`
      : '';
    const themeHTML = ev.theme
      ? `<div class="ev-theme"><span class="lab">2025–26 Theme / Problem</span><p>${esc(ev.theme)}</p></div>`
      : '';

    const body = `
      ${examples.length
        ? section('Examples', 'Student submissions', examples)
        : `<section class="section"><div class="empty"><h3>No examples yet</h3><p>Nothing has been added for ${esc(ev.name)} yet. Found a good submission? <a href="${CONTRIBUTE_URL}" target="_blank" rel="noopener noreferrer">Send it in</a>.</p></div></section>`}
      ${resources.length ? section('Resources', 'Guides, prompts, news & study material', resources) : ''}`;

    el.view.innerHTML = `
      <a class="back" href="#/">${ICON.back}<span>All events</span></a>
      <header class="ev-head">
        <span class="cat-pill" style="--c:${catColor}"><span class="dot" aria-hidden="true"></span>${esc(catLabel)}</span>
        <h1>${esc(ev.name)}</h1>
        ${descHTML}
        ${themeHTML}
        <p class="ev-stats"><b>${totalAll}</b> entries · <b>${examples.length}</b> examples · <b>${resources.length}</b> resources</p>
      </header>
      ${body}`;

    document.title = `${ev.name} — tsarc`;
    el.sr.textContent = `${ev.name}, ${catLabel}, ${countLabel(totalAll)}`;
  }

  function section(title, desc, items) {
    return `
      <section class="section">
        <div class="sec-head">
          <h2>${esc(title)}</h2>
          <span class="count">${items.length}</span>
          <span class="desc">${esc(desc)}</span>
        </div>
        <div class="cards">
          ${items.map(card).join('')}
        </div>
      </section>`;
  }

  function card(ex) {
    const t = typeMeta(ex.type);
    const tags = (ex.tags || []).slice(0, 2);
    const meta = [t.label].concat(tags).join(' · ');
    return `
      <a class="card" href="${esc(ex.url)}" target="_blank" rel="noopener noreferrer" data-id="${esc(ex.id)}" style="--tc:${t.c};--tbg:${t.bg}">
        <span class="card-ico" aria-hidden="true">${ICON[ex.type] || ICON.website}</span>
        <span class="card-body">
          <span class="card-meta">${esc(meta)}</span>
          <span class="card-title">${esc(ex.title)}</span>
          ${ex.note ? `<span class="card-note">${esc(ex.note)}</span>` : ''}
        </span>
        <span class="card-go" aria-hidden="true">${ICON.go}</span>
      </a>`;
  }

  // ---------- hover preview ----------
  function ytId(url) {
    const m = String(url).match(/(?:youtube\.com\/(?:watch\?[^#]*v=|shorts\/|embed\/)|youtu\.be\/)([A-Za-z0-9_-]{6,})/);
    return m ? m[1] : null;
  }
  function domainOf(url) {
    try { return new URL(url).hostname.replace(/^www\./, ''); } catch { return ''; }
  }

  function previewHTML(ex) {
    const t = typeMeta(ex.type);
    const tags = (ex.tags || []).slice(0, 2);
    const meta = [t.label].concat(tags).join(' · ');
    const id = ytId(ex.url);
    const vid = id ? encodeURIComponent(id) : '';
    const top = id
      ? `<div class="pv-thumb"><img src="https://i.ytimg.com/vi/${vid}/mqdefault.jpg" alt="" loading="lazy" onerror="if(!this.dataset.f){this.dataset.f=1;this.src='https://i.ytimg.com/vi/${vid}/hqdefault.jpg'}else{this.parentNode.remove()}"></div>`
      : `<div class="pv-head" style="--tc:${t.c};--tbg:${t.bg}">${ICON[ex.type] || ICON.website}</div>`;
    return `
      <div class="pv-card">
        ${top}
        <div class="pv-body">
          <div class="pv-meta" style="color:${t.c}">${esc(meta)}</div>
          <div class="pv-title">${esc(ex.title)}</div>
          ${ex.note ? `<div class="pv-note">${esc(ex.note)}</div>` : ''}
          <div class="pv-foot">
            <span class="pv-dom">${esc(domainOf(ex.url))}</span>
            <span class="pv-open">Open in new tab ${ICON.go}</span>
          </div>
        </div>
      </div>`;
  }

  function showPreview(cardEl) {
    if (!cardEl || window.matchMedia('(hover: none)').matches) return;
    const ex = state.byId.get(cardEl.dataset.id);
    if (!ex) return;
    if (el.preview.dataset.for === ex.id && !el.preview.hidden) return;
    el.preview.dataset.for = ex.id;
    el.preview.innerHTML = previewHTML(ex);
    el.preview.hidden = false;

    const r = cardEl.getBoundingClientRect();
    const pw = el.preview.offsetWidth || 320;
    const ph = el.preview.offsetHeight || 220;
    const vw = document.documentElement.clientWidth;
    const vh = window.innerHeight;
    let x = r.right + 12;
    let y = r.top;
    if (x + pw > vw - 12) {
      x = Math.max(12, Math.min(r.left, vw - pw - 12));
      y = r.bottom + 8;
      if (y + ph > vh - 12) y = Math.max(12, r.top - ph - 8);
    }
    if (y + ph > vh - 12) y = Math.max(12, vh - ph - 12);
    if (y < 12) y = 12;
    el.preview.style.left = Math.round(x) + 'px';
    el.preview.style.top = Math.round(y) + 'px';
    el.preview.classList.add('on');
  }

  function hidePreview() {
    el.preview.classList.remove('on');
    el.preview.hidden = true;
    delete el.preview.dataset.for;
  }

  // ---------- events ----------
  function bind() {
    el.chips.addEventListener('click', e => {
      const btn = e.target.closest('[data-cat]');
      if (!btn) return;
      state.cat = btn.dataset.cat;
      renderHome();
    });

    el.view.addEventListener('pointerover', e => {
      const cardEl = e.target.closest('.card');
      if (!cardEl) return;
      showPreview(cardEl);
    });
    el.view.addEventListener('pointerout', e => {
      const cardEl = e.target.closest('.card');
      if (!cardEl) return;
      const to = e.relatedTarget;
      if (to && cardEl.contains(to)) return;
      hidePreview();
    });
    el.view.addEventListener('focusin', e => {
      const cardEl = e.target.closest('.card');
      if (cardEl) showPreview(cardEl);
    });
    el.view.addEventListener('focusout', e => {
      if (e.target.closest('.card')) hidePreview();
    });
    window.addEventListener('scroll', hidePreview, { passive: true });

    window.addEventListener('hashchange', onHashChange);
  }

  // ---------- boot ----------
  function prepare(data) {
    const events = (data.events || []).map(ev => {
      const examples = (ev.examples || []).map(ex => ({ ...ex }));
      return { ...ev, examples };
    });
    state.events = events;
    state.bySlug = new Map(events.map(e => [e.slug, e]));
    state.byId = new Map();
    for (const ev of events) {
      for (const ex of ev.examples) state.byId.set(ex.id, ex);
    }
  }

  async function boot() {
    bind();
    try {
      const res = await fetch('data/examples.json', { cache: 'no-cache' });
      if (!res.ok) throw new Error('HTTP ' + res.status);
      const data = await res.json();
      prepare(data);
    } catch (err) {
      el.view.innerHTML = emptyBlock(
        'Could not load the database',
        'data/examples.json failed to load (' + esc(err.message) + '). If you opened this file directly, serve the folder over HTTP instead — e.g. <code>python -m http.server</code> — and open http://localhost:8000.'
      );
      return;
    }
    onHashChange();
  }

  document.addEventListener('DOMContentLoaded', boot);
})();
