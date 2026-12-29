'use strict';
// V2.1: reader area, catalogue editor, loans follow-up, shelf labels and map editor.
(() => {
  const { $, h, card, btn, select, field, page, api, base, report } = window.slr1;
  const guard = (out, fn) => async () => { try { out.textContent = ''; await fn(); } catch (e) { report(out, e); } };

  // ---------- reader area (token kept in memory only) ----------
  let token = null, idle = null;
  const reader = page('reader');
  const auth = () => ({ Authorization: 'Bearer ' + token });
  function signedOut(message = '') {
    token = null; clearTimeout(idle);
    const msg = h('p', { class: 'notice' }, message);
    const login = guard(msg, async () => {
      token = (await api('/api/v2/reader/login', { json: { card_code: $('#rCard').value, pin: $('#rPin').value } })).token;
      signedIn();
    });
    reader.replaceChildren(card('🪪 فضاء القارئ · Espace lecteur',
      h('div', { class: 'row' }, field('rCard', 'n° de carte'), field('rPin', 'PIN', 'password'), btn('دخول · Entrer', login)), msg));
  }
  function signedIn() {
    const out = h('div', { id: 'readerOut' });
    const touch = () => { clearTimeout(idle); idle = setTimeout(() => signedOut('Déconnexion automatique'), 120000); };
    const loans = guard(out, async () => {
      touch();
      const d = await api('/api/v2/chat', { headers: auth(), json: { text: 'my loans', language: 'fr' } });
      const items = d.data.loans || [];
      out.replaceChildren(...items.map(x => h('div', { class: 'book-row', dir: 'auto' }, h('strong', {}, x.title),
        h('small', {}, `à rendre le ${x.due_at || '—'}${x.overdue ? ' ⚠️ EN RETARD' : ''}`))));
      if (!items.length) out.textContent = 'لا توجد إعارات · Aucun emprunt';
    });
    const suggest = guard(out, async () => {
      touch();
      const q = $('#rInterest').value.trim();
      const d = await api('/api/v2/recommend?lang=fr' + (q ? '&interest=' + encodeURIComponent(q) : ''), { headers: auth() });
      out.replaceChildren(...d.items.map(b => h('div', { class: 'book-row', dir: 'auto' }, h('strong', {}, b.title), h('small', {}, b.why.join(' · ')))));
      if (!d.items.length) out.textContent = 'Indiquez un sujet, ou autorisez l’historique.';
    });
    const consent = value => guard(out, async () => {
      touch();
      await api('/api/v2/reader/consent?history=' + value, { method: 'POST', headers: auth() });
      out.textContent = value ? 'Historique utilisé pour vos suggestions.' : 'Historique non utilisé.';
    });
    reader.replaceChildren(card('🪪 فضاء القارئ · Espace lecteur',
      h('div', { class: 'row' }, btn('📚 إعاراتي · Mes emprunts', loans), field('rInterest', 'sujet · موضوع'), btn('✨ Suggestions', suggest),
        btn('Quitter', () => signedOut(), 'danger')),
      h('div', { class: 'row' }, 'Utiliser mon historique de prêts :', btn('Oui', consent(true), 'secondary'), btn('Non', consent(false), 'secondary')), out));
    touch();
  }
  signedOut();
  $('#tabs').addEventListener('click', e => { const b = e.target.closest('button'); if (b && b.dataset.tab !== 'reader' && token) signedOut(); });

  // ---------- staff tools ----------
  async function download(path, name) {
    const r = await fetch(base() + path, { headers: { Authorization: 'Bearer ' + window.slr1Auth.token } });
    if (!r.ok) throw new Error('HTTP ' + r.status);
    const url = URL.createObjectURL(await r.blob());
    h('a', { href: url, download: name }).click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function catalogueEditor() {
    const msg = h('p', { class: 'notice', id: 'bookMsg' }), found = h('div', { class: 'catalog-results' });
    let editing = null;
    const keys = ['title', 'author', 'isbn', 'subject', 'keywords', 'language', 'shelf_code', 'section_code', 'availability'];
    const labels = ['العنوان · Titre', 'Auteur', 'ISBN', 'Sujet', 'Mots-clés', 'Langue (ar/fr/en)', 'Cote', 'Section (HIS…)', 'Disponibilité'];
    const inputs = Object.fromEntries(keys.map((k, i) => [k, field('b_' + k, labels[i])]));
    const audience = select('b_audience', [['all', 'Tous publics'], ['6-8', '6–8'], ['9-11', '9–11'], ['12-15', '12–15'], ['adult', 'Adultes']]);
    const cover = h('input', { type: 'file', accept: 'image/*' });
    const state = h('strong', {}, 'Nouveau livre');
    function edit(b) {
      editing = b ? b.id : null;
      keys.forEach(k => inputs[k].value = b?.[k] || '');
      audience.value = b?.audience || 'all';
      state.textContent = b ? `Modification du livre n° ${b.id}` : 'Nouveau livre';
    }
    const save = guard(msg, async () => {
      const body = { audience: audience.value };
      keys.forEach(k => { const v = inputs[k].value.trim(); if (v) body[k] = v; });
      const b = await api(editing ? '/api/v2/books/' + editing : '/api/books', { method: editing ? 'PATCH' : 'POST', json: body });
      if (cover.files[0]) {
        const f = new FormData(); f.append('image', cover.files[0]);
        await api(`/api/v2/books/${b.id}/cover`, { body: f });
        cover.value = '';
      }
      edit(null);
      msg.textContent = `Enregistré (n° ${b.id})`;
    });
    const search = guard(msg, async () => {
      const d = await api('/api/books/search?limit=20&q=' + encodeURIComponent($('#bookFind').value.trim()));
      found.replaceChildren(...d.items.map(b => h('div', { class: 'row', dir: 'auto' }, `#${b.id} ${b.title} · ${b.shelf_code} · ${b.availability}`,
        btn('✏️ Modifier', () => edit(b), 'secondary'))));
      if (!d.items.length) found.textContent = 'Aucun résultat';
    });
    return card('📕 Gestion du catalogue',
      h('div', { class: 'row' }, field('bookFind', 'chercher un livre'), btn('Chercher', search), btn('⬇️ Exporter CSV', guard(msg, () => download('/api/v2/books/export', 'catalogue.csv')), 'secondary')),
      found, state, h('div', { class: 'row' }, Object.values(inputs), audience),
      h('div', { class: 'row' }, 'Couverture (facultatif)', cover), h('div', { class: 'row' }, btn('💾 Enregistrer le livre', save), btn('Nouveau', () => edit(null), 'secondary')), msg);
  }

  function loansCard() {
    const out = h('div', { id: 'loansOut' });
    const load = guard(out, async () => {
      const d = await api('/api/v2/loans/active');
      out.replaceChildren(h('p', {}, `${d.items.length} prêt(s) en cours · ${d.overdue} en retard`), ...d.items.map(x =>
        h('div', { class: 'row', dir: 'auto' }, `${x.overdue ? '⚠️ ' : ''}${x.title} · carte ${x.card_code} · ${x.due_at || '—'}`,
          btn('Retour', guard(out, async () => { await api(`/api/v2/loans/${x.loan_id}/return`, { method: 'POST' }); await load(); }), 'secondary'))));
    });
    return card('📆 Prêts en cours', h('div', { class: 'row' }, btn('Afficher les prêts', load),
      btn('🏷️ Étiquettes QR des rayons', guard(out, () => download('/api/v2/labels/shelves.png', 'etiquettes-rayons.png')), 'secondary')), out);
  }

  function sectionsCard() {
    const msg = h('p', { class: 'notice', id: 'secMsg' }), list = h('div', { id: 'secList' });
    const code = h('input', { id: 'secCode', placeholder: 'Code latin court (ex. REL)', maxlength: 12, dir: 'ltr', autocomplete: 'off' });
    const name = h('input', { id: 'secName', placeholder: 'الاسم / Nom du rayon', maxlength: 160, dir: 'auto', autocomplete: 'off', style: 'flex:1;min-width:200px' });
    const load = guard(msg, async () => {
      const d = await api('/api/library/sections');
      list.replaceChildren(...d.items.map(s => h('div', { class: 'row', dir: 'auto' }, `${s.code} — ${s.name}`,
        btn('Modifier', () => { code.value = s.code; name.value = s.name; }, 'secondary'))));
    });
    const save = guard(msg, async () => {
      if (!/^[A-Za-z0-9_-]{2,12}$/.test(code.value.trim())) throw new Error('Le code (case de gauche) s’écrit en lettres latines ou chiffres, 2 à 12 caractères, sans espace : REL, ART, DZ1. Le nom arabe va dans la grande case.');
      if (!name.value.trim()) throw new Error('Saisissez le nom du rayon dans la grande case.');
      const r = await api('/api/v2/sections', { method: 'PUT', json: { code: code.value.trim(), name: name.value.trim() } });
      msg.textContent = (r.created ? 'Rayon ajouté : ' : 'Rayon modifié : ') + r.code + ' · placez-le ensuite sur le plan';
      code.value = name.value = ''; await load();
    });
    load();
    return card('🗂️ Rayons de la bibliothèque', h('div', { class: 'row' }, code, name, btn('Enregistrer le rayon', save)), msg, list);
  }

  function mapEditor() {
    const msg = h('p', { class: 'notice', id: 'mapMsg' }), box = h('div', { class: 'map-wrap' });
    let data = null, floor = 0;
    const tool = select('mapTool', [['#', 'Mur / étagère'], ['.', 'Sol'], ['L', 'Ascenseur'], ['s', 'Escalier'], ['home', 'Point de départ'], ['point', 'Position d’une section']]);
    const code = select('mapCode', []), floors = select('mapFloor', []);
    function draw() {
      const g = data.floors[floor].grid, S = 24, fid = data.floors[floor].id;
      const svg = h('svg', { viewBox: `0 0 ${g[0].length * S} ${g.length * S}` });
      g.forEach((row, y) => [...row].forEach((t, x) => svg.append(h('rect', { x: x * S, y: y * S, width: S, height: S, stroke: '#0f172a',
        'data-cell': `${x},${y}`, fill: { '#': '#475569', s: '#a16207', L: '#0e7490' }[t] || '#1e293b', onclick: () => paint(x, y) }))));
      const mark = (p, text) => p.floor === fid && svg.append(h('text', { x: p.x * S + S / 2, y: p.y * S + S / 2 + 4, 'text-anchor': 'middle',
        fill: '#fde68a', 'font-size': 11, 'font-weight': 700, 'pointer-events': 'none' }, text));
      mark(data.home, '🏠');
      Object.entries(data.points).forEach(([c, p]) => mark(p, c));
      box.replaceChildren(svg);
    }
    function paint(x, y) {
      const t = tool.value, f = data.floors[floor];
      if (t === 'home') data.home = { floor: f.id, x, y };
      else if (t === 'point') data.points[code.value] = { floor: f.id, x, y };
      else f.grid[y] = f.grid[y].slice(0, x) + t + f.grid[y].slice(x + 1);
      msg.textContent = 'Modifications non enregistrées';
      draw();
    }
    const fillFloors = () => floors.replaceChildren(...data.floors.map((f, i) => h('option', { value: i }, f.name)));
    const open = guard(msg, async () => {
      data = await api('/api/v2/map'); delete data.demo;
      code.replaceChildren(...(await api('/api/library/sections')).items.map(s => h('option', { value: s.code }, s.code)));
      floor = 0; fillFloors(); draw();
    });
    const addFloor = guard(msg, async () => {
      if (!data) return;
      const id = Math.max(...data.floors.map(f => f.id)) + 1;
      data.floors.push({ id, name: 'Étage ' + id, grid: [...data.floors[floor].grid] });
      floor = data.floors.length - 1; fillFloors(); floors.value = floor; draw();
    });
    const save = guard(msg, async () => {
      if (!data) return;
      const r = await api('/api/v2/map', { method: 'PUT', json: data });
      msg.textContent = 'Plan enregistré' + (r.not_accessible.length ? ' · non accessible en fauteuil : ' + r.not_accessible.join(', ') : '') + ' · rechargez la page pour l’afficher partout';
    });
    const cols = h('input', { type: 'number', id: 'mapCols', min: 5, max: 80, value: 20, style: 'width:5em' });
    const rows = h('input', { type: 'number', id: 'mapRows', min: 5, max: 80, value: 11, style: 'width:5em' });
    // A new empty room of the chosen size: walls around, nothing placed yet.
    const blank = () => {
      if (!data) { msg.textContent = 'Ouvrez d’abord le plan'; return; }
      const w = Math.min(80, Math.max(5, +cols.value || 20)), n = Math.min(80, Math.max(5, +rows.value || 11));
      if (!confirm('Effacer le dessin et les positions, et partir d’une salle vide ?')) return;
      const grid = Array.from({ length: n }, (_, y) => (y === 0 || y === n - 1) ? '#'.repeat(w) : '#' + '.'.repeat(w - 2) + '#');
      data.floors = [{ id: 0, name: 'RDC / الطابق الأرضي', grid }];
      data.home = { floor: 0, x: 1, y: n - 2 }; data.points = {};
      floor = 0; fillFloors(); draw();
      msg.textContent = 'Salle vide : dessinez les murs, placez le départ et chaque rayon, puis enregistrez';
    };
    floors.addEventListener('change', () => { floor = +floors.value; draw(); });
    return card('✏️ Éditeur du plan (administrateur)', h('div', { class: 'row' }, btn('Ouvrir le plan', open), floors, tool, code,
      btn('+ Étage', addFloor, 'secondary'), btn('💾 Enregistrer le plan', save)),
      h('div', { class: 'row' }, 'Salle : largeur', cols, 'longueur', rows, '(cases de 50 cm)', btn('Plan vide', blank, 'secondary')), msg, box);
  }

  function libraryCard() {
    const msg = h('p', { class: 'notice', id: 'libMsg' });
    const rows = [['name', 'Nom de la bibliothèque'], ['address', 'Adresse · العنوان'], ['opening_hours', 'Horaires · أوقات العمل'], ['phone', 'Téléphone'], ['services', 'Services · الخدمات']];
    const inputs = Object.fromEntries(rows.map(([k, label]) => [k, h('input', { id: 'lib_' + k, placeholder: label, maxlength: { name: 200, address: 300, opening_hours: 600, phone: 60, services: 600 }[k], dir: 'auto', autocomplete: 'off', style: 'flex:1;min-width:220px' })]));
    const fixedBox = h('input', { type: 'checkbox', id: 'lib_fixed', style: 'width:auto' });
    const localBox = h('input', { type: 'checkbox', id: 'lib_local_mode', style: 'width:auto' });
    const load = guard(msg, async () => {
      const d = await api('/api/library/info');
      rows.forEach(([k]) => { inputs[k].value = d[k] || ''; });
      fixedBox.checked = d.robot_fixed;
      localBox.checked = !!d.local_mode;
      window.slr1Mode?.sync(base());
    });
    const save = guard(msg, async () => {
      await api('/api/v2/library/info', { method: 'PUT', json: { ...Object.fromEntries(rows.map(([k]) => [k, inputs[k].value])), robot_fixed: fixedBox.checked, local_mode: localBox.checked } });
      msg.textContent = 'Fiche enregistrée'; await load();
    });
    load();
    return card('🏛️ Fiche de la bibliothèque (affichée par le robot)', rows.map(([k, label]) => h('div', { class: 'row' }, label, inputs[k])),
      h('label', { class: 'row' }, fixedBox, 'Robot fixe (à l’accueil, sans déplacement)'),
      h('label', { class: 'row' }, localBox, '🔒 Mode local : aucun appel à Google (chat via Ollama/local, voix Gemini désactivée)'),
      h('div', { class: 'row' }, btn('💾 Enregistrer la fiche', save)), msg);
  }

  function newsCard() {
    const msg = h('p', { class: 'notice', id: 'newsMsg' }), list = h('div', { id: 'newsList' }), score = h('p', { id: 'rateOut' });
    const ar = field('newsAr', 'العنوان بالعربية'), fr = field('newsFr', 'Titre en français');
    const from = h('input', { type: 'date', id: 'newsFrom' }), to = h('input', { type: 'date', id: 'newsTo' });
    const load = guard(msg, async () => {
      const d = await api('/api/v2/announcements/all'), s = await api('/api/v2/feedback/summary');
      score.textContent = `Avis visiteurs : ${s.total} · 😊 ${s.good} · 😐 ${s.medium} · 🙁 ${s.bad}`;
      list.replaceChildren(...d.items.map(a => h('div', { class: 'row', dir: 'auto' },
        `${a.active ? '🟢' : '⚪'} ${a.title_ar || a.title_fr} · ${[a.starts, a.ends].filter(Boolean).join(' → ')}`,
        btn(a.active ? 'Masquer' : 'Afficher', guard(msg, async () => { await api('/api/v2/announcements/' + a.id, { method: 'PATCH', json: { active: !a.active } }); await load(); }), 'secondary'))));
    });
    const inputs = [ar, fr].map(x => x.matches('input') ? x : x.querySelector('input'));
    const add = guard(msg, async () => {
      await api('/api/v2/announcements', { json: { title_ar: inputs[0].value, title_fr: inputs[1].value, starts: from.value || null, ends: to.value || null } });
      inputs.forEach(i => { i.value = ''; }); msg.textContent = 'Annonce publiée'; await load();
    });
    return card('📣 Annonces du robot et avis des visiteurs', h('div', { class: 'row' }, ar, fr),
      h('div', { class: 'row' }, 'Du', from, 'au', to, btn('Publier', add), btn('Actualiser', load, 'secondary')), msg, list, score);
  }

  // Visitors calling from the robot screen: the librarian's open page beeps and lists them.
  let callTimer = null;
  function beep() {
    try {
      const ctx = new AudioContext(), o = ctx.createOscillator(), g = ctx.createGain();
      o.frequency.value = 660; g.gain.value = 0.2; o.connect(g); g.connect(ctx.destination);
      o.start(); o.stop(ctx.currentTime + 0.4); setTimeout(() => ctx.close(), 900);
    } catch (e) { /* no sound device */ }
  }
  function callsCard() {
    const list = h('div', { id: 'callsList' }), note = h('p', { class: 'notice' });
    let known = null;
    const title = document.title.replace(/^🔔 \(\d+\) /, '');
    const box = card('🔔 Appels des visiteurs', h('p', {}, 'Gardez cette page ouverte : un bip signale chaque nouvel appel.'), list, note);
    async function refresh() {
      if (!window.slr1Auth.token || (known && !box.isConnected)) { clearInterval(callTimer); document.title = title; return; }
      try {
        const items = (await api('/api/v2/assistance')).items;
        if (known && items.some(x => !known.has(x.id))) beep();
        known = new Set(items.map(x => x.id));
        document.title = items.length ? `🔔 (${items.length}) ${title}` : title;
        list.replaceChildren(...(items.length ? items.map(x => h('div', { class: 'row', dir: 'auto' }, `${x.created_at.slice(11, 16)} UTC · ${x.reason}`,
          btn('Traité', async () => { await api('/api/v2/assistance/' + x.id, { method: 'PATCH' }); await refresh(); }, 'secondary'))) : [h('p', {}, 'Aucun appel en attente')]));
        note.textContent = '';
      } catch (e) { note.textContent = 'Actualisation impossible (reconnectez-vous) : ' + e.message; }
    }
    clearInterval(callTimer); callTimer = setInterval(refresh, 5000); refresh();
    return box;
  }

  // Monthly report, shown in Arabic and French, printable (or "save as PDF" from the print window).
  function reportCard() {
    const msg = h('p', { class: 'notice' }), out = h('div', { id: 'reportOut' });
    const month = h('input', { type: 'month', id: 'reportMonth', value: new Date().toISOString().slice(0, 7) });
    const show = guard(msg, async () => {
      const d = await api('/api/v2/report?month=' + month.value);
      const line = (label, value) => h('tr', {}, h('td', {}, label), h('td', {}, String(value)));
      out.replaceChildren(h('div', { class: 'print-report', dir: 'rtl' },
        h('div', {}, 'مديرية الثقافة و الفنون لولاية سعيدة'), h('h2', {}, 'مكتبة المطالعة العمومية وانزار عبد الكريم بسعيدة'), h('p', {}, d.library), h('h3', {}, `التقرير الشهري · Rapport mensuel — ${d.month}`),
        h('table', {},
          line('طلبات عبر المساعد · Demandes à l’assistant', d.questions),
          line('اللغات · Langues', d.languages.map(x => `${x.label}: ${x.count}`).join(' · ') || '—'),
          line('نداءات أمين المكتبة · Appels au bibliothécaire', d.calls),
          line('الإعارات · Prêts', d.loans), line('الإرجاعات · Retours', d.returns),
          line('آراء الزوار · Avis (😊 / 😐 / 🙁)', `${d.feedback.good} / ${d.feedback.medium} / ${d.feedback.bad}`),
          line('Motifs 🙁 : livre introuvable / mauvais rayon / question non comprise', `${d.reasons.not_found} / ${d.reasons.wrong_shelf} / ${d.reasons.not_understood}`),
          line('عدد الكتب حالياً · Livres au catalogue', d.books_now)),
        h('h3', {}, 'طلبات بلا جواب · Demandes sans réponse (à examiner pour les achats)'),
        d.not_found.length ? h('table', {}, d.not_found.map(x => h('tr', {}, h('td', { dir: 'auto' }, x.label), h('td', {}, String(x.count))))) : h('p', {}, '—'),
        h('small', {}, 'La voix Gemini et les demandes des enfants ne sont pas détaillées. المحادثة الصوتية غير محسوبة.'),
        d.may_be_incomplete ? h('p', {}, '⚠️ Mois ancien : certaines traces ont été effacées, chiffres possiblement incomplets.') : null));
      msg.textContent = '';
    });
    const print = () => {                       // print a copy alone on the page, so no blank sheets
      if (!out.firstChild) { msg.textContent = 'Affichez d’abord le rapport'; return; }
      document.querySelector('#printArea')?.remove();
      document.body.append(h('div', { id: 'printArea' }, out.firstChild.cloneNode(true)));
      window.print();
    };
    return card('📊 Rapport mensuel', h('div', { class: 'row' }, month, btn('Afficher', show), btn('🖨️ Imprimer / PDF', print, 'secondary')), msg, out);
  }

  function demoCard() {
    const msg = h('p', { class: 'notice', id: 'demoMsg' }), row = h('div', { class: 'row' });
    const load = guard(msg, async () => {
      const d = await api('/api/v2/admin/demo');
      if (!d.books.length) { row.replaceChildren('Aucun livre de démonstration dans le catalogue.'); return; }
      row.replaceChildren(`${d.books.length} livre(s) de démonstration : ${d.books.join(' · ')}`, btn('🗑️ Supprimer les livres de démonstration', remove));
    });
    const remove = guard(msg, async () => {
      if (!confirm('Supprimer les livres de démonstration et leurs prêts d’essai ? Une sauvegarde est faite avant.')) return;
      const r = await api('/api/v2/admin/demo', { method: 'DELETE' });
      await load();
      msg.textContent = `${r.removed.length} livre(s) supprimé(s)` + (r.backup ? ' · sauvegarde : ' + r.backup : '');
    });
    load();
    return card('🧹 Données de démonstration', row, msg);
  }

  window.slr1.adminExtra = root => {
    root.append(callsCard(), libraryCard(), sectionsCard(), newsCard(), reportCard());
    root.append(catalogueEditor(), loansCard());
    if (window.slr1Auth.role === 'admin') root.append(mapEditor(), demoCard());
  };
})();
