'use strict';
// Click feedback for every button: a short synthesised chime (no audio file) and a small bounce.
(() => {
  let ctx = null, muted = false;
  try { muted = localStorage.getItem('slr1_mute') === '1'; } catch (e) { /* storage unavailable */ }
  const TUNES = {                       // [frequency Hz, start s, duration s]
    tap: [[784, 0, .09], [1175, .06, .14]],
    close: [[880, 0, .08], [587, .06, .12]],
    stop: [[330, 0, .16], [220, .14, .22]],
    happy: [[659, 0, .09], [880, .07, .09], [1319, .14, .2]],
  };
  const fx = window.slr1Fx = {
    played: 0,
    get muted() { return muted; },
    toggle() { muted = !muted; try { localStorage.setItem('slr1_mute', muted ? '1' : '0'); } catch (e) { /* ignore */ } return muted; },
    play(name = 'tap') {
      const Audio = window.AudioContext || window.webkitAudioContext;
      if (muted || !Audio) return;
      ctx = ctx || new Audio();
      if (ctx.state === 'suspended') ctx.resume();
      for (const [f, at, len] of TUNES[name]) {
        const o = ctx.createOscillator(), g = ctx.createGain(), t = ctx.currentTime + at;
        o.type = 'triangle'; o.frequency.value = f;
        g.gain.setValueAtTime(0.0001, t);
        g.gain.exponentialRampToValueAtTime(0.16, t + 0.012);
        g.gain.exponentialRampToValueAtTime(0.0001, t + len);
        o.connect(g); g.connect(ctx.destination); o.start(t); o.stop(t + len + 0.02);
      }
      fx.played++;
    },
  };
  document.addEventListener('click', e => {
    const b = e.target.closest?.('button, .kiosk-open');
    if (!b || b.disabled) return;
    fx.play(b.matches('.k-stop') ? 'stop' : b.matches('.k-close') ? 'close' : b.closest('.k-rate') ? 'happy' : 'tap');
    b.classList.remove('fx-pop'); void b.offsetWidth; b.classList.add('fx-pop');
  }, true);
  document.addEventListener('animationend', e => { if (e.animationName === 'fx-pop') e.target.classList.remove('fx-pop'); });
  document.addEventListener('pointerdown', e => {                 // the light ripple starts under the finger
    const b = e.target.closest?.('button');
    if (!b) return;
    const r = b.getBoundingClientRect();
    b.style.setProperty('--x', (e.clientX - r.left) + 'px'); b.style.setProperty('--y', (e.clientY - r.top) + 'px');
  }, true);
})();

// Offline mode: everything served by the local library server keeps working; Internet services are not called.
(() => {
  let manual = false, down = false;
  try { manual = localStorage.getItem('slr1_offline') === '1'; } catch (e) { /* private window */ }
  const changed = () => dispatchEvent(new CustomEvent('slr1net', { detail: net.offline }));
  const setDown = v => { if (down !== v) { down = v; changed(); } };
  const net = window.slr1Net = {
    get manual() { return manual; },
    get offline() { return manual || down || navigator.onLine === false; },
    down: setDown,
    toggle() {
      manual = !manual;
      try { localStorage.setItem('slr1_offline', manual ? '1' : '0'); } catch (e) { /* not remembered */ }
      if (!manual) setDown(false);
      changed();
      if (!manual) probe();
    }
  };
  const probe = async () => {
    if (manual || navigator.onLine === false) { setDown(false); return; }
    try {
      const root = (localStorage.getItem('slr1_api_base') || '').replace(/\/$/, '');
      const ctrl = new AbortController(), timer = setTimeout(() => ctrl.abort(), 2500);
      const r = await fetch(root + '/health', { cache: 'no-store', signal: ctrl.signal });
      clearTimeout(timer);
      setDown(!r.ok);
    } catch (e) { setDown(true); }
  };
  addEventListener('online', changed);
  addEventListener('offline', changed);
  setTimeout(probe, 1200);
  setInterval(probe, 10000);
})();

(() => {
  let voices = [], gen = 0;
  const refresh = () => { try { voices = window.speechSynthesis?.getVoices() || []; } catch (e) { voices = []; } };
  refresh();
  try { window.speechSynthesis?.addEventListener?.('voiceschanged', refresh); } catch (e) { /* older browsers */ }
  const findVoice = l => voices.find(v => v.lang.toLowerCase().startsWith(String(l || '').slice(0, 2))) || null;
  window.slr1Voices = () => { refresh(); return { all: voices, find: findVoice }; };
  window.slr1Speak = (text, lang, onStart, onDone) => {
    const id = ++gen;
    if (!window.speechSynthesis) { onDone?.(); return false; }
    refresh();
    const v = findVoice(lang);
    if (!v) { onDone?.(); return false; }
    window.speechSynthesis.cancel();
    setTimeout(() => {
      if (id !== gen) return;
      const u = new SpeechSynthesisUtterance(String(text || '').replace(/[•📖·]/g, ' '));
      u.lang = v.lang; u.voice = v;
      u.onstart = () => { if (id === gen) onStart?.(); };
      u.onend = u.onerror = () => { if (id === gen) onDone?.(); };
      try { window.speechSynthesis.speak(u); } catch (e) { onDone?.(); }
    }, 70);
    return true;
  };
})();

(() => {
  const mode = window.slr1Mode = { local: false, stt: false };
  const apiRoot = () => {
    let saved = '';
    try { saved = localStorage.getItem('slr1_api_base') || ''; } catch (e) { /* private window */ }
    return (document.getElementById('apiBaseUrl')?.value || saved).replace(/\/$/, '');
  };
  mode.sync = async (root = apiRoot()) => {
    try {
      const r = await fetch(root + '/api/library/info');
      if (!r.ok) return null;
      const d = await r.json();
      mode.local = !!d.local_mode;
      mode.stt = !!d.local_stt;
      dispatchEvent(new CustomEvent('slr1mode', { detail: mode }));
      return d;
    } catch (e) { return null; }
  };
  mode.sync();
})();

// One language for everything the robot says: chosen on the robot screen or next to the voice button.
(() => {
  const all = ['ar', 'fr', 'en'];
  let lang = 'ar';
  try { const saved = localStorage.getItem('slr1_lang'); if (all.includes(saved)) lang = saved; } catch (e) { /* private window */ }
  const sync = () => { for (const id of ['voiceLang', 'chatLang']) { const el = document.getElementById(id); if (el) el.value = lang; } };
  window.slr1Lang = {
    get: () => lang,
    set(next) {
      if (!all.includes(next) || next === lang) return;
      lang = next;
      try { localStorage.setItem('slr1_lang', lang); } catch (e) { /* not remembered */ }
      sync();
      dispatchEvent(new CustomEvent('slr1lang', { detail: lang }));
    }
  };
  sync();
  document.getElementById('voiceLang')?.addEventListener('change', e => window.slr1Lang.set(e.target.value));
  // A running voice session keeps the language it started with: close it, the next press uses the new one.
  addEventListener('slr1lang', () => {
    window.speechSynthesis?.cancel();
    const status = document.getElementById('statusText')?.textContent;
    if (status && status !== 'IDLE' && status !== 'ERROR') document.getElementById('controlBtn').click();
  });
})();

(() => {
  const TABS = ['assistant', 'chat', 'map', 'robot', 'kids', 'reader', 'vision', 'enrich', 'video'];
  const $ = s => document.querySelector(s);
  const ui = window.slr1UI = {
    tabs: TABS,
    tab(name) {
      const key = String(name || '').toLowerCase();
      if (!TABS.includes(key)) return false;
      const b = $(`#tabs button[data-tab="${key}"]`);
      if (!b) return false;
      window.slr1Kiosk?.close();
      b.click();
      b.scrollIntoView?.({ block: 'nearest', behavior: 'smooth' });
      return true;
    },
    silent(on) {
      const value = !!on;
      try { localStorage.setItem('slr1_silent', value ? '1' : '0'); } catch (e) { /* private window */ }
      $('#kiosk .k-silentb')?.setAttribute('aria-pressed', String(value));
      return value;
    }
  };
  const kioskView = async (view, arg = '') => {
    await window.slr1Kiosk?.open();
    return (await window.slr1Kiosk?.show(view, arg)) ? `robot:${view}` : 'robot:home';
  };
  const setFlag = (key, on) => {
    try { localStorage.setItem(key, on ? '1' : '0'); } catch (e) { /* private window */ }
    const b = $(`#kiosk .${key === 'slr1_big' ? 'k-bigb' : 'k-contrastb'}`);
    if (b) b.setAttribute('aria-pressed', String(!!on));
  };
  const ACTIONS = {
    home: () => { window.slr1Kiosk?.close(); return ui.tab('assistant'); },
    search(v) {
      if (!ui.tab('assistant')) return false;
      const input = $('#bookSearch'); if (!input) return false;
      input.value = String(v || '').trim();
      $('#searchBookBtn')?.click();
      return true;
    },
    sections: () => { if (!ui.tab('assistant')) return false; $('#showSectionsBtn')?.click(); return true; },
    libraryinfo: () => { if (!ui.tab('assistant')) return false; $('#libraryInfoBtn')?.click(); return true; },
    route: async v => { if (!ui.tab('map')) return false; await window.slr1?.showRoute(String(v || '').trim()); return true; },
    mapsearch: async v => {
      if (!ui.tab('map')) return false;
      const input = $('#mapSearch'); if (!input) return false;
      input.value = String(v || '').trim();
      await window.slr1?.mapSearch();
      return true;
    },
    chat: v => {
      if (!ui.tab('chat')) return false;
      const text = String(v || '').trim();
      if (text) window.slr1?.askText(text);
      return true;
    },
    kidsquiz: () => { if (!ui.tab('kids')) return false; window.slr1?.kidsQuiz(); return true; },
    kidsstories: () => { if (!ui.tab('kids')) return false; window.slr1?.kidsStories(); return true; },
    vision: async v => {
      if (!ui.tab('vision')) return false;
      const mode = String(v || 'camera').toLowerCase();
      if (mode === 'off') { window.slr1?.camOff(); return true; }
      await window.slr1?.camOn();
      if (mode === 'cover') await window.slr1?.cover();
      return true;
    },
    favorites: () => { window.slr1Enrich?.build(); return ui.tab('enrich'); },
    reader: () => ui.tab('reader'),
    video: v => {
      if (!ui.tab('video')) return false;
      const vid = window.slr1Video; if (!vid) return false;
      const mode = String(v || 'play').toLowerCase();
      if (mode === 'play' && !vid.playing) vid.toggle();
      else if (mode === 'pause' && vid.playing) vid.toggle();
      else if (mode === 'next') vid.jump(vid.index + 1);
      else if (mode === 'prev') vid.jump(vid.index - 1);
      else if (mode === 'restart') vid.jump(0);
      return true;
    },
    display: v => {
      const mode = String(v || '').toLowerCase();
      if (mode === 'big') setFlag('slr1_big', true);
      else if (mode === 'contrast') setFlag('slr1_contrast', true);
      else if (mode === 'normal') { setFlag('slr1_big', false); setFlag('slr1_contrast', false); }
      else return false;
      return true;
    },
    silent: v => { ui.silent(typeof v === 'boolean' ? v : !['off', 'false', '0'].includes(String(v || '').toLowerCase())); return true; },
    quiz: () => kioskView('quiz'),
    stories: () => kioskView('story'),
    about: () => kioskView('about'),
    wall: () => kioskView('wall'),
    pick: () => kioskView('pick'),
    news: () => kioskView('news'),
    youth: () => kioskView('youth'),
    visit: () => kioskView('visit'),
    whereami: () => kioskView('whereami'),
    themedroutes: () => kioskView('themes'),
    wish: () => kioskView('wish'),
    enrol: v => kioskView('enrol', v),
    assisted: v => kioskView('assisted', v),
    librarian: () => kioskView('librarian'),
    settings: () => kioskView('settings'),
    tour: () => kioskView('tour'),
    diagnostic: () => kioskView('diagnostic'),
    testsound: () => kioskView('testSound')
  };
  ui.actions = Object.keys(ACTIONS);
  ui.run = async (action, value = '') => {
    const key = String(action || '').toLowerCase();
    const fn = Object.prototype.hasOwnProperty.call(ACTIONS, key) ? ACTIONS[key] : null;
    if (!fn) return { status: 'error', message: 'Action non autorisée' };
    try {
      return (await fn(value)) ? { status: 'success', action: key } : { status: 'error', message: 'Action indisponible' };
    } catch (e) { return { status: 'error', message: String(e?.message || e) }; }
  };
})();
