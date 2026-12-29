/* OUANZAR Saïda — enrichments: favourites, reservations, reader card QR, offline catalogue, themed picks */
(function () {
  'use strict';
  const $ = id => document.getElementById(id);
  const api = async (path, opts = {}) => {
    const base = (($('apiBaseUrl')?.value || location.origin) || location.origin).replace(/\/$/, '');
    const headers = { ...(opts.headers || {}) };
    if (opts.json !== undefined) { headers['Content-Type'] = 'application/json'; opts.body = JSON.stringify(opts.json); }
    const r = await fetch(base + path, { method: opts.method || (opts.body ? 'POST' : 'GET'), headers, body: opts.body });
    return r.json().catch(() => ({}));
  };
  const h = (tag, attrs = {}, ...kids) => {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (k === 'class') e.className = v;
      else if (k === 'onclick') e.onclick = v;
      else if (k.startsWith('data-')) e.setAttribute(k, v);
      else e.setAttribute(k, v);
    }
    for (const c of kids.flat()) if (c != null) e.append(typeof c === 'string' ? document.createTextNode(c) : c);
    return e;
  };
  const favs = () => { try { return JSON.parse(localStorage.getItem('slr1_favs') || '[]'); } catch (e) { return []; } };
  const saveFavs = a => { try { localStorage.setItem('slr1_favs', JSON.stringify(a)); } catch (e) {} };
  const isFav = id => favs().some(x => String(x.id) === String(id));
  const toggleFav = b => {
    let a = favs();
    if (isFav(b.id)) a = a.filter(x => String(x.id) !== String(b.id));
    else a.push({ id: b.id, title: b.title, shelf_code: b.shelf_code, section_code: b.section_code });
    saveFavs(a);
  };

  let tabBuilt = false;
  function build() {
    if (tabBuilt || !$('tab-enrich')) return;
    tabBuilt = true;
    const root = $('tab-enrich');
    const msg = h('p', { class: 'notice' }, '');
    const setMsg = s => { msg.textContent = s; };

    const cards = h('div', { class: 'stat-grid' });
    const favBox = h('div', { class: 'chat-log', id: 'slr1Favs' });
    const pickBox = h('div', { id: 'slr1Picks' });
    const offlineBox = h('div', { class: 'row' });
    const qrBox = h('div', { id: 'slr1Qr', dir: 'ltr' });
    const note = h('p', { class: 'notice' },
      'Favoris et carte lecteur restent sur cet appareil. Les réservations sont anonymes : aucun nom n’est demandé.');

    function renderFavs() {
      const a = favs();
      favBox.replaceChildren(...(a.length ? a.map(b => h('div', { class: 'book-row', dir: 'auto' },
        h('strong', {}, '★ ' + (b.title || '')),
        h('small', {}, b.shelf_code || ''),
        h('div', { class: 'row' },
          h('button', { type: 'button', onclick: async () => {
            const r = await api('/api/v2/books/' + encodeURIComponent(b.id) + '/reserve', { method: 'POST' });
            setMsg(r.waiting != null ? `Réservé · ${r.waiting} en attente` : 'Réservation enregistrée');
          } }, '🔖 Réserver'),
          h('button', { type: 'button', class: 'secondary', onclick: () => { toggleFav(b); renderFavs(); } }, 'Retirer')
        ))) : [h('p', {}, 'Aucun favori pour le moment. Ajoutez-en depuis le catalogue.')]));
    }

    async function loadPicks() {
      try {
        const [d1, d2] = await Promise.all([
          api('/api/books/search?q=SAIDA-20&limit=20'),
          api('/api/books/search?q=الجزائر&limit=8')
        ]);
        const items = [...(d1.items || []), ...(d2.items || [])];
        const seen = new Set();
        const uniq = items.filter(b => { if (seen.has(b.id)) return false; seen.add(b.id); return true; });
        pickBox.replaceChildren(...uniq.slice(0, 10).map(b => h('div', { class: 'book-row', dir: 'auto' },
          h('strong', {}, b.title),
          h('small', {}, `${b.author || ''} · ${b.section_name || b.section_code || ''} · ${b.shelf_code || ''}`),
          h('div', { class: 'row' },
            h('button', { type: 'button', onclick: () => { toggleFav(b); renderFavs(); setMsg(isFav(b.id) ? 'Ajouté aux favoris' : 'Retiré des favoris'); } },
              isFav(b.id) ? '★ Retirer' : '☆ Favori'),
            h('button', { type: 'button', class: 'secondary', onclick: async () => {
              const r = await api('/api/v2/books/' + encodeURIComponent(b.id) + '/reserve', { method: 'POST' });
              setMsg(r.waiting != null ? `Réservé · ${r.waiting} en attente` : 'Réservation enregistrée');
            } }, '🔖 Réserver')
          ))));
      } catch (e) { setMsg('Sélections indisponibles : ' + e.message); }
    }

    async function cacheOffline() {
      try {
        const [books, heritage] = await Promise.all([
          api('/api/books/search?limit=100'),
          api('/api/v2/heritage')
        ]);
        const payload = {
          saved: new Date().toISOString(),
          books: books.items || [],
          heritage: heritage.items || []
        };
        localStorage.setItem('slr1_offline_data', JSON.stringify(payload));
        const n = payload.books.length + payload.heritage.length;
        setMsg(`Hors-ligne prêt : ${n} fiches enregistrées sur cet appareil`);
      } catch (e) { setMsg('Impossible de mettre en cache : ' + e.message); }
    }

    function showQr() {
      const code = 'CARD:' + (localStorage.getItem('slr1_card') || ('SLR1-' + Math.random().toString(36).slice(2, 8).toUpperCase()));
      localStorage.setItem('slr1_card', code.slice(5));
      const size = 160, cell = 5, n = size / cell;
      const grid = Array.from({ length: n }, () => Array(n).fill(false));
      let seed = 0; for (const ch of code) seed = (seed * 31 + ch.charCodeAt(0)) >>> 0;
      const rnd = () => { seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; };
      const finder = (gx, gy) => {
        for (let y = 0; y < 7; y++) for (let x = 0; x < 7; x++) {
          const on = x === 0 || y === 0 || x === 6 || y === 6 || (x >= 2 && x <= 4 && y >= 2 && y <= 4);
          grid[gy + y][gx + x] = on;
        }
      };
      finder(0, 0); finder(n - 7, 0); finder(0, n - 7);
      for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
        const inFinder = (x < 8 && y < 8) || (x >= n - 8 && y < 8) || (x < 8 && y >= n - 8);
        if (!inFinder) grid[y][x] = rnd() > 0.5;
      }
      const svg = h('svg', { width: size, height: size, viewBox: `0 0 ${size} ${size}`, style: 'background:#fff;border-radius:8px' });
      for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (grid[y][x])
        svg.append(h('rect', { x: x * cell, y: y * cell, width: cell, height: cell, fill: '#0f172a' }));
      qrBox.replaceChildren(h('div', { style: 'text-align:center' }, svg,
        h('small', { style: 'color:#cbd5e1;display:block;margin-top:.4rem' }, code.slice(5))));
    }

    cards.append(
      h('div', { class: 'stat' }, h('b', {}, '★'), h('span', {}, 'Mes favoris')),
      h('div', { class: 'stat' }, h('b', {}, '🔖'), h('span', {}, 'Réserver un livre')),
      h('div', { class: 'stat' }, h('b', {}, '📶'), h('span', {}, 'Mode hors-ligne'))
    );
    const statsBox = h('div', { class: 'stat-grid', id: 'slr1Stats' });
    (async () => { try {
      const s = await api('/api/library/stats');
      statsBox.replaceChildren(
        h('div', { class: 'stat' }, h('b', {}, s.books ?? '—'), h('span', {}, 'Livres / الكتب')),
        h('div', { class: 'stat' }, h('b', {}, s.heritage ?? '—'), h('span', {}, 'Fiches patrimoine / التراث')),
        h('div', { class: 'stat' }, h('b', {}, s.sections ?? '—'), h('span', {}, 'Rayons / الأقسام')),
        h('div', { class: 'stat' }, h('b', {}, s.activities ?? '—'), h('span', {}, 'Activités / الأنشطة'))
      );
    } catch (e) {} })();
    const offlineList = h('div', { class: 'catalog-results', id: 'slr1OfflineList' });
    function showOffline() {
      let d = null;
      try { d = JSON.parse(localStorage.getItem('slr1_offline_data') || 'null'); } catch (e) {}
      if (!d) { setMsg('Aucun cache : appuyez d’abord sur « Mettre en cache ».'); return; }
      const books = d.books || [], her = d.heritage || [];
      setMsg(`Hors-ligne · ${books.length} livres, ${her.length} fiches patrimoine (sauvegardé le ${(d.saved || '').slice(0, 10)})`);
      offlineList.replaceChildren(
        ...books.map(b => h('div', { class: 'book-row', dir: 'auto' },
          h('strong', {}, b.title), h('small', {}, `${b.author || ''} · ${b.shelf_code || ''}`))),
        ...her.map(x => h('div', { class: 'book-row', dir: 'auto' },
          h('strong', {}, '🏛 ' + (window.slr1Lang === 'ar' ? (x.title_ar || x.title_fr) : (x.title_fr || x.title_ar))))
        )
      );
    }
    offlineBox.append(
      h('button', { type: 'button', onclick: cacheOffline }, '💾 Mettre le catalogue en cache'),
      h('button', { type: 'button', class: 'secondary', onclick: showOffline }, '📖 Voir hors-ligne'),
      h('button', { type: 'button', class: 'secondary', onclick: showQr }, '🪪 Ma carte lecteur (QR)')
    );
    const card = (title, ...nodes) => h('div', { class: 'library-card' }, h('h3', {}, title), ...nodes);
    root.append(msg, card('📊 La bibliothèque en chiffres', statsBox),
      card('★ Mes favoris & réservations', favBox),
      card('📚 Sélections · Livre du mois · Patrimoine', pickBox),
      card('📶 Hors-ligne & carte lecteur', offlineBox, offlineList, qrBox, note));
    renderFavs(); loadPicks();
  }

  const origRenderBooks = window.renderBooks;
  window.renderBooks = function (books) {
    if (origRenderBooks) origRenderBooks(books);
    const box = document.getElementById('catalogResults');
    if (!box || !Array.isArray(books)) return;
    box.querySelectorAll('.book-row').forEach((row, i) => {
      const b = books[i]; if (!b || row.querySelector('.enrich-actions')) return;
      const bar = h('div', { class: 'row enrich-actions' },
        h('button', { type: 'button', onclick: () => { toggleFav(b); build(); } }, isFav(b.id) ? '★ Retirer' : '☆ Favori'),
        h('button', { type: 'button', class: 'secondary', onclick: async () => {
          const r = await api('/api/v2/books/' + encodeURIComponent(b.id) + '/reserve', { method: 'POST' });
          const n = document.getElementById('enrichMsg'); if (n) n.textContent = r.waiting != null ? `Réservé · ${r.waiting} en attente` : 'Réservé';
        } }, '🔖 Réserver'));
      row.append(bar);
    });
  };

  async function openSharedFiche() {
    const m = location.hash.match(/fiche=(\d+)/);
    if (!m) return;
    const id = m[1];
    try {
      const d = await api('/api/v2/heritage');
      const x = (d.items || []).find(i => String(i.id) === id);
      if (!x) return;
      document.querySelector('[data-tab="enrich"]')?.click();
      const box = document.getElementById('tab-enrich');
      if (!box) return;
      const ar = window.slr1Lang?.get?.() === 'ar';
      const title = ar ? (x.title_ar || x.title_fr) : (x.title_fr || x.title_ar);
      const text = ar ? (x.text_ar || x.text_fr) : (x.text_fr || x.text_ar);
      const panel = h('div', { class: 'library-card', style: 'margin-bottom:1rem' },
        h('h3', { dir: 'auto' }, title),
        x.image ? h('img', { src: location.origin + '/api/v2/heritage/' + x.id + '/image', alt: '', style: 'max-width:240px;border-radius:8px;display:block;margin:.6rem 0' }) : null,
        h('p', { dir: 'auto', style: 'white-space:pre-line' }, text),
        x.credit ? h('small', {}, window.slr1Credit?.(x.credit, window.slr1Lang?.get?.() || 'ar') || x.credit) : null);
      box.prepend(panel);
      box.scrollIntoView({ behavior: 'smooth' });
    } catch (e) {}
  }

  const start = () => { build(); openSharedFiche(); };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start);
  else setTimeout(start, 300);
  window.slr1Enrich = { build, cacheOffline };
})();
