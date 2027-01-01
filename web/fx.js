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
  window.slr1UI = {
    tabs: TABS,
    tab(name) {
      const key = String(name || '').toLowerCase();
      if (!TABS.includes(key)) return false;
      const b = document.querySelector(`#tabs button[data-tab="${key}"]`);
      if (!b) return false;
      window.slr1Kiosk?.close();
      b.click();
      b.scrollIntoView?.({ block: 'nearest', behavior: 'smooth' });
      return true;
    },
    silent(on) {
      const value = !!on;
      try { localStorage.setItem('slr1_silent', value ? '1' : '0'); } catch (e) { /* private window */ }
      document.querySelector('#kiosk .k-silentb')?.setAttribute('aria-pressed', String(value));
      return value;
    }
  };
})();
