'use strict';
// SL-R1 V2 tabs. All dynamic text goes through textContent (no HTML injection).
(() => {
  const $ = (s, r = document) => r.querySelector(s);
  const h = (tag, props = {}, ...kids) => {
    const el = tag === 'svg' || tag === 'rect' || tag === 'circle' || tag === 'polyline' || tag === 'text'
      ? document.createElementNS('http://www.w3.org/2000/svg', tag) : document.createElement(tag);
    for (const [k, v] of Object.entries(props)) {
      if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
      else if (v !== false && v != null) el.setAttribute(k, v === true ? '' : v);
    }
    el.append(...kids.flat().filter(x => x != null).map(x => x instanceof Node ? x : String(x)));
    return el;
  };
  const card = (title, ...kids) => h('div', { class: 'library-card' }, h('h2', {}, title), ...kids);
  const btn = (label, onclick, cls = '') => h('button', { type: 'button', class: cls, onclick }, label);
  const select = (id, options) => h('select', { id }, options.map(([v, t]) => h('option', { value: v }, t)));
  const page = n => $(`[data-page="${n}"]`);
  const base = () => (($('#apiBaseUrl').value || location.origin).replace(/\/$/, ''));
  window.slr1Auth = { token: null, role: null };

  async function api(path, opts = {}) {
    const headers = { ...(opts.headers || {}) };
    const asStaff = !headers.Authorization && !!window.slr1Auth.token;
    if (asStaff) headers.Authorization = 'Bearer ' + window.slr1Auth.token;
    if (opts.json !== undefined) { headers['Content-Type'] = 'application/json'; opts.body = JSON.stringify(opts.json); }
    const r = await fetch(base() + path, { method: opts.method || (opts.body ? 'POST' : 'GET'), headers, body: opts.body });
    const data = await r.json().catch(() => ({}));
    if (!r.ok) {
      if (r.status === 401 && asStaff) { window.slr1Auth = { token: null, role: null }; renderAdmin(); }
      // A 422 lists the refused fields: say which one and why, in plain words.
      const FIELDS = { code: 'Code', name: 'Nom', address: 'Adresse', opening_hours: 'Horaires', phone: 'Téléphone', services: 'Services', title_ar: 'Titre arabe', title_fr: 'Titre français', location: 'Emplacement' };
      const why = x => x.type === 'string_too_long' ? `trop long (${x.ctx.max_length} caractères au maximum)`
        : x.type === 'string_too_short' ? `trop court (${x.ctx.min_length} caractères au minimum)` : x.msg;
      const list = Array.isArray(data.detail) ? data.detail.map(x => `${FIELDS[x.loc.at(-1)] || x.loc.at(-1)} : ${why(x)}`).join(' · ') : '';
      throw new Error(typeof data.detail === 'string' ? data.detail : list || 'HTTP ' + r.status);
    }
    return data;
  }
  const report = (el, e) => { el.textContent = '⚠️ ' + e.message; };

  // ---------- privacy indicator ----------
  const flags = { mic: false, cam: false };
  function privacy() {
    const voice = $('#statusText').textContent !== 'IDLE';
    const mic = flags.mic || voice, cam = flags.cam || voice, bar = $('#privacyBar');
    bar.classList.toggle('live', mic || cam);
    bar.textContent = mic || cam
      ? `🔴 ${mic ? 'الميكروفون يعمل · Micro actif' : ''} ${cam ? '| الكاميرا تعمل · Caméra active' : ''}${voice ? (window.slr1Mode?.local ? ' | treated en local' : ' | إرسال إلى Gemini · envoi vers Gemini') : ''}`
      : '🔒 الميكروفون والكاميرا متوقفان · Micro et caméra éteints';
  }
  new MutationObserver(privacy).observe($('#statusText'), { childList: true, characterData: true, subtree: true });
  addEventListener('slr1mode', () => {
    const box = $('#localOnly');
    if (box) { box.checked = !!window.slr1Mode.local; box.disabled = !!window.slr1Mode.local; }
    const note = $('#micNotice');
    if (note) note.textContent = window.slr1Mode.local
      ? (window.slr1Mode.stt ? 'Mode local : l’audio est traité par le serveur vocal local de la bibliothèque, aucun envoi à Google.'
        : 'Mode local : aucun appel à Google. Aucun moteur vocal local configuré (LOCAL_STT_URL) : écrivez votre question.')
      : 'La reconnaissance vocale de Chrome/Edge peut envoyer l’audio à un service en ligne. L’historique reste dans cet onglet.';
    privacy();
  });

  // ---------- chat + voice ----------
  const history = [];
  const log = h('div', { class: 'chat-log', id: 'chatLog', 'aria-live': 'polite' });
  const input = h('input', { id: 'chatInput', placeholder: 'اكتب سؤالك · Votre question · Ask', style: 'flex:1;min-width:200px' });
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  let recog = null, meterStop = null, lastLang = 'ar';
  const micState = h('span', { id: 'micState' }, 'Micro : arrêté');
  const meter = h('meter', { min: 0, max: 0.3, value: 0, id: 'micMeter' });

  function addMsg(role, text, note) {
    log.append(h('div', { class: 'msg ' + role, dir: 'auto' }, text, note ? h('small', {}, note) : null));
    log.scrollTop = log.scrollHeight;
  }
  const stopSpeaking = () => window.speechSynthesis?.cancel();
  let voicesReady = false;
  if (window.speechSynthesis) {
    const loadVoices = () => { if (speechSynthesis.getVoices().length) voicesReady = true; };
    loadVoices();
    speechSynthesis.onvoiceschanged = loadVoices;
    setTimeout(loadVoices, 800);
  }
  function speak(text, lang) {
    if (!$('#ttsOn').checked || !window.speechSynthesis) return;
    stopSpeaking();
    const u = new SpeechSynthesisUtterance(text.replace(/[•📖·]/g, ' '));
    u.lang = { ar: 'ar-SA', fr: 'fr-FR', en: 'en-US' }[lang];
    const voices = speechSynthesis.getVoices().filter(x => !window.slr1Net?.offline || x.localService);
    const v = voices.find(x => x.lang.toLowerCase().startsWith(lang)) || voices.find(x => x.lang.toLowerCase().startsWith(lang.slice(0, 2)));
    if (v) u.voice = v;
    speechSynthesis.speak(u);
  }
  async function send() {
    const text = input.value.trim();
    if (!text) return;
    input.value = ''; stopSpeaking(); addMsg('user', text);
    const chosen = $('#chatLang').value;
    try {
      const r = await api('/api/v2/chat', { json: { text, language: chosen || null, local_only: $('#localOnly').checked || !!window.slr1Mode?.local || !!window.slr1Net?.offline, history } });
      lastLang = r.language;
      history.push({ role: 'user', text }, { role: 'assistant', text: r.reply.slice(0, 1000) });
      history.splice(0, Math.max(0, history.length - 10));
      addMsg('assistant', r.reply, `${r.agent} · ${r.provider}`);
      speak(r.reply, r.language);
      if (r.data.section_code) showRoute(r.data.section_code);
    } catch (e) { addMsg('assistant', '⚠️ ' + e.message); }
  }
  async function startMeter() {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const ac = new AudioContext(), an = ac.createAnalyser();
    ac.createMediaStreamSource(stream).connect(an);
    const buf = new Float32Array(an.fftSize);
    const timer = setInterval(() => {             // simple energy-based voice activity detection
      an.getFloatTimeDomainData(buf);
      const rms = Math.sqrt(buf.reduce((s, x) => s + x * x, 0) / buf.length);
      meter.value = rms;
      micState.textContent = rms > 0.02 ? 'Micro : parole détectée 🗣️' : 'Micro : écoute…';
    }, 100);
    return () => { clearInterval(timer); stream.getTracks().forEach(t => t.stop()); ac.close(); meter.value = 0; };
  }
  function micOff() {
    recog?.abort(); recog = null; meterStop?.(); meterStop = null;
    flags.mic = false; micState.textContent = 'Micro : arrêté'; privacy();
  }
  async function localStt() {
    if (!window.slr1Mode?.stt) {
      micState.textContent = 'Mode local : aucun moteur vocal local configuré (LOCAL_STT_URL). Écrivez votre question.';
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') {
      micState.textContent = 'Enregistrement vocal indisponible dans ce navigateur.';
      return;
    }
    let stream = null, rec = null;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const chunks = [];
      rec = new MediaRecorder(stream);
      rec.ondataavailable = e => { if (e.data.size) chunks.push(e.data); };
      const done = new Promise(resolve => { rec.onstop = resolve; });
      flags.mic = true; privacy();
      micState.textContent = 'Mode local : écoute…';
      rec.start();
      setTimeout(() => { if (rec.state === 'recording') rec.stop(); }, 8000);
      await done;
      const blob = new Blob(chunks, { type: rec.mimeType || 'audio/webm' });
      const body = new FormData();
      body.append('audio', blob, 'voice.webm');
      const r = await api('/api/v2/stt?language=' + encodeURIComponent($('#chatLang').value || lastLang), { method: 'POST', body });
      if (r.text) { input.value = r.text; send(); }
      else micState.textContent = 'Aucune parole reconnue';
    } catch (e) { micState.textContent = 'Reconnaissance locale : ' + e.message; }
    finally {
      if (rec?.state === 'recording') rec.stop();
      stream?.getTracks().forEach(t => t.stop());
      micOff();
    }
  }
  async function micOn() {
    stopSpeaking();                                // barge-in: speaking to the robot interrupts it
    if (window.slr1Mode?.local) return localStt();
    if ($('#localOnly').checked) { micState.textContent = 'Mode local : reconnaissance vocale désactivée (elle passe par un service en ligne).'; return; }
    if (window.slr1Net?.offline) { micState.textContent = 'Mode hors ligne : écrivez votre question.'; return; }
    if (!SR) { micState.textContent = 'Reconnaissance vocale non disponible dans ce navigateur (utilisez Chrome ou Edge).'; return; }
    if (recog) return micOff();
    const r = recog = new SR();
    r.lang = { ar: 'ar-DZ', fr: 'fr-FR', en: 'en-US' }[$('#chatLang').value || lastLang];
    r.interimResults = true;
    r.onresult = e => {
      input.value = [...e.results].map(x => x[0].transcript).join('');
      if (e.results[e.results.length - 1].isFinal) { micOff(); send(); }
    };
    r.onerror = e => { const msg = e.error; micOff(); micState.textContent = 'Micro : erreur « ' + msg + ' »'; };
    r.onend = () => { if (recog === r) micOff(); };
    flags.mic = true; privacy();
    try { meterStop = await startMeter(); r.start(); }
    catch (e) { micOff(); micState.textContent = 'Micro refusé ou indisponible'; }
  }
  input.addEventListener('keydown', e => { if (e.key === 'Enter') send(); });
  page('chat').append(card('💬 OUANZAR AI BRAIN',
    h('div', { class: 'row' }, h('label', {}, 'Langue'), select('chatLang', [['', 'Auto'], ['ar', 'العربية'], ['fr', 'Français'], ['en', 'English']]),
      h('label', {}, h('input', { type: 'checkbox', id: 'ttsOn', checked: true }), ' 🔊 Réponse vocale'),
      h('label', {}, h('input', { type: 'checkbox', id: 'localOnly', onchange: () => micOff() }), ' 🔒 Local uniquement')),
    log,
    h('div', { class: 'row' }, input, btn('إرسال', send), btn('🎤', micOn, 'secondary'), btn('⏹ مقاطعة', () => { stopSpeaking(); micOff(); }, 'danger'),
      btn('Effacer', () => { history.length = 0; log.replaceChildren(); }, 'secondary')),
    h('div', { class: 'row' }, meter, micState),
    h('p', { class: 'notice', id: 'micNotice' }, 'La reconnaissance vocale de Chrome/Edge peut envoyer l’audio à un service en ligne. L’historique reste dans cet onglet.')));

  // ---------- map ----------
  let mapData = null, route = null, floor = 0, robot = null, obstacleMode = false;
  const mapInfo = h('p', { class: 'notice' }, ''), mapBox = h('div', { class: 'map-wrap' }), robotMapBox = h('div', { class: 'map-wrap' });
  function drawMap(box, interactive) {
    if (!mapData) return;
    const grid = mapData.floors[floor].grid, S = 24;
    const svg = h('svg', { viewBox: `0 0 ${grid[0].length * S} ${grid.length * S}`, role: 'img', 'aria-label': 'Plan de la bibliothèque' });
    grid.forEach((row, y) => [...row].forEach((t, x) => svg.append(h('rect', {
      x: x * S, y: y * S, width: S, height: S, stroke: '#0f172a',
      fill: { '#': '#475569', s: '#a16207', L: '#0e7490' }[t] || '#1e293b',
      onclick: interactive ? () => toggleObstacle(x, y) : null }))));
    const cells = interactive && robot ? [robot.position, ...robot.route] : route?.cells || [];
    const pts = cells.filter(c => c.floor === floor).map(c => `${c.x * S + S / 2},${c.y * S + S / 2}`).join(' ');
    if (pts) svg.append(h('polyline', { points: pts, fill: 'none', stroke: '#22c55e', 'stroke-width': 4, 'stroke-dasharray': '7 5', 'pointer-events': 'none' }));
    for (const [code, p] of Object.entries(mapData.points)) if (p.floor === floor)
      svg.append(h('text', { x: p.x * S + S / 2, y: p.y * S + S / 2 + 4, 'text-anchor': 'middle', fill: '#fde68a', 'font-size': 11, 'font-weight': 700, 'pointer-events': 'none' }, code));
    if (interactive && robot) {
      for (const o of robot.obstacles) if (o.floor === floor) svg.append(h('rect', { x: o.x * S + 4, y: o.y * S + 4, width: S - 8, height: S - 8, fill: '#dc2626', 'pointer-events': 'none' }));
      if (robot.position.floor === floor) svg.append(h('circle', { cx: robot.position.x * S + S / 2, cy: robot.position.y * S + S / 2, r: 9, fill: '#60a5fa', stroke: '#fff', 'stroke-width': 2 }));
    } else svg.append(h('circle', { cx: mapData.home.x * S + S / 2, cy: mapData.home.y * S + S / 2, r: 7, fill: '#60a5fa' }));
    box.replaceChildren(svg);
  }
  async function loadMap() {
    if (!mapData) {
      mapData = await api('/api/v2/map');
      $('#floorSel').replaceChildren(...mapData.floors.map(f => h('option', { value: f.id }, f.name)));
      const sections = (await api('/api/library/sections')).items;
      $('#secButtons').replaceChildren(...sections.map(s => btn(s.code + ' · ' + s.name, () => showRoute(s.code), 'secondary')));
      $('#robotTarget').replaceChildren(...sections.map(s => h('option', { value: s.code }, s.code)));
    }
    drawMap(mapBox, false);
  }
  async function showRoute(code) {
    try {
      if (!mapData) await loadMap();
      route = await api(`/api/v2/map/route?section=${encodeURIComponent(code)}&accessible=${$('#accessible').checked}`);
      mapInfo.textContent = `${route.target} · ${route.distance_m} m${route.accessible ? ' · ♿' : ''}${route.demo_map ? ' · PLAN DE DÉMONSTRATION' : ''}`;
      drawMap(mapBox, false);
    } catch (e) { report(mapInfo, e); }
  }
  async function mapSearch() {
    const q = $('#mapSearch').value.trim(), out = $('#mapResults');
    try {
      const d = await api('/api/books/search?limit=8&q=' + encodeURIComponent(q));
      out.replaceChildren(...d.items.map(b => h('div', { class: 'book-row' }, h('strong', { dir: 'auto' }, b.title),
        h('small', {}, `${b.shelf_code} · ${b.availability}`), btn('📍 على الخريطة', () => showRoute(b.section_code || ''), 'secondary'))));
      if (!d.items.length) out.textContent = 'Aucun résultat';
    } catch (e) { report(out, e); }
  }
  page('map').append(card('🗺️ خريطة المكتبة · Plan',
    h('div', { class: 'row' }, select('floorSel', []), h('label', {}, h('input', { type: 'checkbox', id: 'accessible', onchange: () => route && showRoute(route.target) }), ' ♿ Accessible')),
    h('div', { class: 'row', id: 'secButtons' }),
    h('div', { class: 'row' }, h('input', { id: 'mapSearch', placeholder: 'كتاب · livre · book' }), btn('بحث', mapSearch)),
    h('div', { id: 'mapResults', class: 'catalog-results' }), mapInfo, mapBox));
  $('#floorSel').addEventListener('change', e => { floor = +e.target.value; drawMap(mapBox, false); });

  // ---------- robot ----------
  const robotTable = h('table', { id: 'robotTable' }), robotMsg = h('p', { class: 'notice' }), physBox = h('div', { id: 'physBox' });
  function showRobot(r) {
    robot = r;
    const at = c => `étage ${c.floor} (${c.x}, ${c.y})`;
    const rows = [['Mode', 'SIMULATION'], ['État', r.state], ['Batterie (simulée)', r.battery_percent + ' %'], ['Position', at(r.position)],
      ['Cible', r.target || '—'], ['Route restante', r.route.length + ' cases'], ['Obstacle devant', r.obstacle_ahead ? 'OUI' : 'non'],
      ['Mouvement', r.moving ? 'en cours (virtuel)' : 'arrêté'], ['Arrêt d’urgence', r.emergency_stop ? 'ACTIF' : 'non']];
    robotTable.replaceChildren(...rows.map(([a, b]) => h('tr', {}, h('td', {}, a), h('td', {}, b))));
    drawMap(robotMapBox, true);
  }
  const sim = async (path, opts) => { try { const r = await api('/api/v2/sim' + path, opts); showRobot(r); robotMsg.textContent = r.accepted === false ? 'Refusé : ' + r.reason : ''; } catch (e) { report(robotMsg, e); } };
  const toggleObstacle = (x, y) => sim('-obstacle', { json: { floor, x, y, present: !robot.obstacles.some(o => o.x === x && o.y === y && o.floor === floor) } });
  async function refreshPhysical() {
    if (!window.slr1Auth.token) { physBox.textContent = 'Connectez-vous (onglet Admin) pour voir l’état du robot physique.'; return; }
    try {
      const s = await api('/api/v2/robot/status');
      physBox.replaceChildren(h('p', {}, `Connecté : ${s.connected ? 'oui' : 'non'} · Armé : ${s.armed ? 'oui' : 'non'} · Télémétrie : ${s.telemetry ? JSON.stringify(s.telemetry) : 'aucune'}`),
        h('p', { class: 'notice' }, s.blockers.length ? 'Mouvement bloqué : ' + s.blockers.join(' ; ') : 'Conditions réunies.'),
        window.slr1Auth.role === 'admin' ? h('div', { class: 'row' }, btn('Réarmer après arrêt', async () => { await api('/api/v2/robot/estop_reset', { method: 'POST' }); refreshPhysical(); }, 'secondary')) : null);
    } catch (e) { report(physBox, e); }
  }
  async function emergency() {
    try { await api('/api/v2/robot/estop', { method: 'POST' }); await sim('/status'); refreshPhysical(); } catch (e) { report(robotMsg, e); }
  }
  page('robot').append(
    card('🤖 روبوت افتراضي · Robot virtuel', h('span', { class: 'badge' }, 'SIMULATION — aucun mouvement réel'),
      h('div', { class: 'row' }, select('robotTarget', []), btn('Aller', () => sim('/goto', { json: { section: $('#robotTarget').value } })),
        btn('Stop', () => sim('/stop', { method: 'POST' }), 'secondary'), btn('🛑 ARRÊT D’URGENCE', emergency, 'danger'),
        btn('Lever l’arrêt (simu)', () => sim('/estop_reset', { method: 'POST' }), 'secondary'), btn('Réinitialiser', () => sim('/reset', { method: 'POST' }), 'secondary')),
      h('p', { class: 'notice' }, 'Cliquez une case pour ajouter ou retirer un obstacle virtuel.'), robotMsg, robotTable, robotMapBox),
    card('🔌 Robot physique (ESP32-S3)', physBox));
  setInterval(() => { if (page('robot').classList.contains('active')) sim('/status'); }, 700);

  // ---------- children ----------
  const kids = h('div', { id: 'kidsOut' });
  let score = 0, answered = 0;
  async function kidsQuiz() {
    try {
      const d = await api(`/api/v2/kids/quiz?age=${$('#age').value}&lang=${$('#kidsLang').value}`);
      score = 0; answered = 0;
      const total = h('p', {});
      kids.replaceChildren(...d.items.map(q => {
        const why = h('p', { class: 'notice' });
        const row = h('div', { class: 'row' }, q.choices.map((c, i) => btn(c, e => {
          if (row.dataset.done) return;
          row.dataset.done = 1; answered++;
          const ok = i === q.answer_index; if (ok) score++;
          e.target.classList.add('choice', ok ? 'right' : 'wrong');
          row.children[q.answer_index].classList.add('choice', 'right');
          why.textContent = q.explanation; total.textContent = `⭐ ${score} / ${answered}`;
        }, 'secondary')));
        return h('div', { class: 'book-row', dir: 'auto' }, h('strong', {}, q.question), row, why);
      }), total, h('p', { dir: 'auto' }, '🎯 ' + d.challenge), h('p', { dir: 'auto' }, '🎲 ' + d.game));
    } catch (e) { report(kids, e); }
  }
  async function kidsStories() {
    try {
      const d = await api(`/api/v2/recommend?age=${$('#age').value}&lang=${$('#kidsLang').value}`);
      kids.replaceChildren(...d.items.map(b => h('div', { class: 'book-row', dir: 'auto' }, h('strong', {}, '📖 ' + b.title), h('small', {}, b.why.join(' · ')))));
      if (!d.items.length) kids.textContent = 'Aucun récit classé pour cet âge. / لا توجد قصص مصنفة لهذا العمر بعد.';
    } catch (e) { report(kids, e); }
  }
  page('kids').append(card('🧒 ركن الأطفال · Espace jeunesse',
    h('div', { class: 'row' }, select('age', [['6-8', '6–8'], ['9-11', '9–11'], ['12-15', '12–15']]), select('kidsLang', [['ar', 'العربية'], ['fr', 'Français'], ['en', 'English']]),
      btn('🧠 مسابقة · Quiz', kidsQuiz), btn('📚 قصص · Histoires', kidsStories)),
    h('p', { class: 'notice' }, 'Aucun nom, âge exact ou réponse d’enfant n’est enregistré.'), kids));

  // ---------- vision ----------
  const video = h('video', { id: 'visionVideo', autoplay: true, playsinline: true, muted: true }), vOut = h('p', { dir: 'auto' }, '');
  let stream = null, scanTimer = null, busy = false;
  const grab = () => new Promise(res => {
    const c = h('canvas'); c.width = video.videoWidth; c.height = video.videoHeight;
    c.getContext('2d').drawImage(video, 0, 0); c.toBlob(res, 'image/jpeg', 0.85);
  });
  async function see(task, blobs) {
    const f = new FormData(); Object.entries(blobs).forEach(([k, v]) => f.append(k, v, k + '.jpg'));
    return api('/api/v2/vision/' + task, { body: f });
  }
  function camOff() { clearInterval(scanTimer); stream?.getTracks().forEach(t => t.stop()); stream = null; video.srcObject = null; flags.cam = false; privacy(); }
  async function camOn() {
    if (stream) return;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ video: true });
      video.srcObject = stream; flags.cam = true; privacy();
      scanTimer = setInterval(async () => {
        if (busy || !video.videoWidth) return;
        busy = true;
        try {
          const d = await see('codes', { image: await grab() });
          if (d.codes.length) {
            const code = d.codes[0].data;
            if (d.shelves.length) vOut.textContent = 'Étagère identifiée : ' + d.shelves[0];
            else {
              const found = await api('/api/inventory/scan', { json: { barcode: code } }).catch(() => null);
              vOut.textContent = found ? `${code} → ${found.title} (${found.shelf_code})` : `${code} : absent du catalogue`;
            }
          }
        } catch (e) { report(vOut, e); }
        busy = false;
      }, 1000);
    } catch (e) { vOut.textContent = 'Caméra refusée ou indisponible'; }
  }
  async function cover() {
    if (!stream) return vOut.textContent = 'Activez d’abord la caméra';
    try {
      const d = await see('cover', { image: await grab() });
      vOut.textContent = d.book_id ? `Couverture reconnue : livre ID ${d.book_id}` : d.references ? 'Couverture non reconnue' : 'Aucune image de référence dans data/covers/';
    } catch (e) { report(vOut, e); }
  }
  async function movement() {
    if (!stream) return vOut.textContent = 'Activez d’abord la caméra';
    try {
      const previous = await grab(); await new Promise(r => setTimeout(r, 700));
      const d = await see('motion', { previous, image: await grab() });
      vOut.textContent = (d.movement_detected ? 'Mouvement détecté' : 'Pas de mouvement') + ` (${(d.motion_ratio * 100).toFixed(1)} %)`;
    } catch (e) { report(vOut, e); }
  }
  page('vision').append(card('📷 الرؤية · Vision par ordinateur',
    h('div', { class: 'row' }, btn('Activer la caméra', camOn), btn('Couper', camOff, 'secondary'), btn('Reconnaître la couverture', cover, 'secondary'), btn('Détecter un mouvement', movement, 'secondary')),
    video, vOut, h('p', { class: 'notice' }, 'QR, codes-barres et étiquettes d’étagère sont lus en continu. Aucune reconnaissance faciale ; les images ne sont pas enregistrées.')));

  // ---------- administration ----------
  const adminOut = h('div', { id: 'adminOut' });
  async function importBooks(preview) {
    const chosen = document.querySelector('#csv').files[0];
    if (!chosen) throw new Error('Choisissez un fichier .xlsx ou .csv');
    const f = new FormData(); f.append('file', chosen);
    const d = await api('/api/v2/books/import?preview=' + preview, { body: f });
    adminOut.replaceChildren(h('div', { class: 'card', id: 'importReport', dir: 'auto' },
      h('h3', {}, preview ? `Vérification : ${d.added} livre(s) seraient ajoutés (rien n’est encore enregistré)` : `${d.added} ajouté(s)`),
      h('p', {}, `${d.skipped} déjà présent(s) · ${d.error_count} ligne(s) en erreur`),
      h('p', {}, 'Colonnes reconnues : ' + Object.values(d.columns).join(' · ')),
      d.ignored_columns.length ? h('p', {}, '⚠️ Colonnes ignorées : ' + d.ignored_columns.join(' · ')) : null,
      ...d.sample.map(b => h('p', { dir: 'auto' }, `📖 ${b.title} — ${b.author} · ${b.shelf_code}`)),
      ...d.errors.slice(0, 10).map(e => h('p', {}, `Ligne ${e.line} : ${e.error}`))));
  }
  const field = (id, ph, type = 'text') => h('input', { id, placeholder: ph, type, autocomplete: 'off' });
  async function login() {
    try {
      const d = await api('/api/v2/auth/login', { json: { username: $('#user').value, password: $('#pass').value } });
      window.slr1Auth = { token: d.token, role: d.role }; renderAdmin();
    } catch (e) { report($('#loginMsg'), e); }
  }
  const list = (title, rows) => card(title, rows.length ? h('table', {}, rows.map(r => h('tr', {}, h('td', { dir: 'auto' }, r.label), h('td', {}, r.count)))) : h('p', {}, '—'));
  const run = (el, fn) => async () => { try { await fn(); } catch (e) { report(el, e); } };
  async function dashboard() {
    const d = await api('/api/v2/admin/dashboard');
    const stat = (v, l) => h('div', { class: 'stat' }, h('b', {}, v), h('span', {}, l));
    const pending = (await api('/api/v2/assistance')).items;
    adminOut.replaceChildren(
      h('div', { class: 'stat-grid' }, stat(d.total, `interactions (${d.days} j)`), stat(d.books, 'livres'), stat(d.pending_assistance, 'demandes en attente'),
        stat(d.ai.mode, 'mode IA'), stat(d.ai.local.available ? 'oui' : 'non', 'IA locale'), stat(d.ai.cloud.available ? 'oui' : 'non', 'IA cloud'),
        stat(d.robot_simulation.completed + '/' + d.robot_simulation.missions, 'missions simulées'), stat(d.health.disk_free_mb + ' Mo', 'disque libre')),
      list('Livres les plus demandés', d.most_requested_books), list('Catégories recherchées', d.searched_categories),
      list('Questions fréquentes', d.frequent_questions), list('Demandes sans réponse', d.unanswered), list('Usage par agent', d.by_agent), list('Fournisseur IA', d.by_provider),
      card('Demandes d’assistance', ...(pending.length ? pending.map(p => h('div', { class: 'row', dir: 'auto' }, `#${p.id} ${p.reason}`,
        btn('Traité', run(adminOut, async () => { await api('/api/v2/assistance/' + p.id, { method: 'PATCH' }); await dashboard(); }), 'secondary'))) : [h('p', {}, '—')])));
  }
  function syncTech() {
    const ok = !!window.slr1Auth.token && !!page('admin')?.classList.contains('active');
    if (ok) document.body.dataset.adminTech = '1'; else delete document.body.dataset.adminTech;
  }
  function ollamaCard() {
    const out = h('p', { class: 'notice', id: 'ollamaOut' });
    const box = h('div', { class: 'row' });
    const modelIn = field('ollamaModel', 'ex. qwen2.5:3b');
    const load = run(out, async () => {
      const d = await api('/api/v2/ollama');
      out.textContent = d.available
        ? `🟢 Ollama actif · ${d.url} · modèle : ${d.model || 'aucun'} · installés : ${d.installed.join(', ') || 'aucun'}`
        : `⚪ Ollama indisponible · ${d.hint}`;
      box.replaceChildren(...d.installed.map(m => btn(m + (m === d.model ? ' ✓' : ''), run(out, async () => {
        await api('/api/v2/ollama', { method: 'PUT', json: { model: m } }); load();
      }), 'secondary')));
    });
    load();
    return card('🦙 Ollama · IA locale',
      h('div', { class: 'row' }, btn('Actualiser', load, 'secondary'), modelIn,
        btn('Télécharger le modèle', run(out, async () => {
          await api('/api/v2/ollama/pull', { method: 'POST', json: { model: modelIn.value.trim() } }); load();
        }), 'secondary')),
      box, out);
  }
  function renderAdmin() {
    syncTech();
    const p = page('admin');
    if (!window.slr1Auth.token) {
      p.replaceChildren(card('🔐 Connexion du personnel', h('div', { class: 'row' }, field('user', 'utilisateur'), field('pass', 'mot de passe', 'password'), btn('Se connecter', login)),
        h('p', { id: 'loginMsg', class: 'notice' }, 'Créez le premier compte avec create_admin_windows.bat')));
      refreshPhysical(); return;
    }
    const msg = h('p', { class: 'notice' });
    const file = h('input', { type: 'file', accept: '.xlsx,.csv', id: 'csv' });
    p.replaceChildren(
      card('Outils · ' + window.slr1Auth.role,
        h('div', { class: 'row' }, btn('Tableau de bord', run(msg, dashboard)),
          btn('Sauvegarde', run(msg, async () => { msg.textContent = 'Sauvegarde : ' + (await api('/api/v2/admin/backup', { method: 'POST' })).file; }), 'secondary'),
          btn('Déconnexion', () => { window.slr1Auth = { token: null, role: null }; adminOut.replaceChildren(); renderAdmin(); }, 'secondary')),
        h('div', { class: 'row' }, 'Catalogue Excel ou CSV', file,
          btn('1. Vérifier', run(msg, () => importBooks(true)), 'secondary'), btn('2. Importer', run(msg, () => importBooks(false)), 'secondary'),
          btn('⬇️ Modèle Excel', run(msg, async () => {
            const r = await fetch(base() + '/api/v2/books/template.xlsx', { headers: { Authorization: 'Bearer ' + window.slr1Auth.token } });
            if (!r.ok) throw new Error('Modèle indisponible (' + r.status + ')');
            h('a', { href: URL.createObjectURL(await r.blob()), download: 'modele_catalogue.xlsx' }).click();
          }), 'secondary')),
        h('div', { class: 'row' }, 'Inventaire', field('invCode', 'ISBN'), field('invShelf', 'cote observée'), btn('Enregistrer', run(msg, async () => {
          const d = await api('/api/v2/inventory/scan', { json: { code: $('#invCode').value, shelf: $('#invShelf').value } });
          msg.textContent = `${d.result} · ${d.title || 'inconnu'} · attendu ${d.expected_shelf || '—'}`;
        }), 'secondary')),
        h('div', { class: 'row' }, 'Lecteur', field('card', 'n° de carte'), field('pin', 'PIN', 'password'), btn('Créer', run(msg, async () => {
          await api('/api/v2/readers', { json: { card_code: $('#card').value, pin: $('#pin').value } }); msg.textContent = 'Carte créée';
        }), 'secondary'), field('bookId', 'ID ou ISBN scanné'), btn('Prêter', run(msg, async () => {
          const typed = $('#bookId').value.trim(), isbn = typed.replace(/\D/g, '').length >= 8;
          const book_id = isbn ? (await api('/api/v2/scan?code=' + encodeURIComponent(typed))).book.id : +typed;
          const d = await api('/api/v2/loans', { json: { card_code: $('#card').value, book_id } }); msg.textContent = 'Prêt n° ' + d.loan_id;
        }), 'secondary'), field('loanId', 'n° prêt'), btn('Retour', run(msg, async () => {
          await api(`/api/v2/loans/${+$('#loanId').value}/return`, { method: 'POST' }); msg.textContent = 'Retour enregistré';
        }), 'secondary')),
        msg),
      ollamaCard(), adminOut);
    window.slr1.adminExtra?.(p);
    refreshPhysical();
    dashboard().catch(e => report(msg, e));
  }
  function askText(text) {
    $('#tabs button[data-tab="chat"]')?.click();
    input.value = text;
    send();
  }
  async function initialCatalogue() {
    const box = $('#catalogResults');
    if (!box) return;
    try {
      const d = await api('/api/books/search?limit=6');
      const items = d.items || [];
      const cats = ['HIS', 'LIT', 'SCI', 'CHD'];
      box.replaceChildren(
        h('div', { class: 'library-actions' }, ...cats.map(c => btn('📂 ' + c, () => {
          const sel = $('#filterSection'); if (sel) sel.value = c;
          $('#searchBookBtn').click();
        }, 'secondary'))),
        ...items.slice(0, 4).map(b => h('div', { class: 'book-row', dir: 'auto' },
          h('strong', {}, b.title), h('small', {}, `${b.author || ''} · ${b.shelf_code || ''} · ${b.availability || ''}`))));
    } catch (e) { /* keep placeholder when offline */ }
  }
  page('assistant').append(card('✨ Questions fréquentes',
    h('div', { class: 'library-actions' },
      btn('📚 Où sont les livres d’histoire ?', () => askText('Où se trouvent les livres d’histoire ?'), 'secondary'),
      btn('🧒 Un roman pour enfants', () => askText('Recommande-moi un roman pour enfants'), 'secondary'),
      btn('🕘 Horaires d’ouverture', () => askText('Quels sont les horaires de la bibliothèque ?'), 'secondary'))));
  initialCatalogue();
  window.slr1 = { $, h, card, btn, select, field, page, api, base, report, askText,
    showRoute, mapSearch, kidsQuiz, kidsStories, camOn, camOff, cover, sim, loadMap };
  renderAdmin();
  addEventListener('DOMContentLoaded', () => window.slr1Mode?.sync(base()));

  // ---------- tabs ----------
  $('#tabs').addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    const name = b.dataset.tab;
    document.querySelectorAll('#tabs button').forEach(x => x.classList.toggle('active', x === b));
    document.querySelectorAll('.tab-page').forEach(x => x.classList.toggle('active', x.dataset.page === name));
    syncTech();
    if (name !== 'vision') camOff();
    if (name !== 'chat') { micOff(); stopSpeaking(); }
    if (name === 'map') loadMap().catch(err => report(mapInfo, err));
    if (name === 'robot') loadMap().then(() => sim('/status')).then(refreshPhysical).catch(err => report(robotMsg, err));
  });
})();
