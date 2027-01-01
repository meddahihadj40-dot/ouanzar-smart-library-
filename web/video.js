'use strict';
(() => {
  const { $, h, card, btn } = window.slr1;
  const box = $('[data-page="video"]');
  if (!box) return;

  const S = [
    { icon: '🤖', ar: 'أهلاً بكم في مكتبة سعيدة الذكية', fr: 'Bienvenue à la bibliothèque intelligente de Saïda',
      capAr: 'الروبوت SL-R1 يرحّب بكم: ابحثوا، اقرؤوا، استكشفوا… دون تعرّف على الوجوه.',
      capFr: 'Le robot SL-R1 vous accueille : cherchez, lisez, explorez… sans reconnaissance faciale.',
      voice: 'video-intro', color: '#0e7490' },
    { icon: '🏛️', ar: 'مرحباً بكم في مكتبة وانزار عبد الكريم بسعيدة', fr: 'Bienvenue à la bibliothèque OUANZAR ABDELKRIM de Saïda',
      capAr: 'واجهة موحّدة: وضع الكيوسك للمترجمين ووضع Console للإدارة.',
      capFr: 'Une interface unifiée : Mode Kiosque pour le public, Console pour l’équipe.',
      voice: 'video-home', color: '#0e7490' },
    { icon: '📚', ar: 'ابحث في الفهرس', fr: 'Chercher dans le catalogue',
      capAr: 'ابحث بالعنوان أو المؤلف أو الموضوع، أو تصفّح الأقسام والمقترحات فوراً.',
      capFr: 'Recherchez par titre, auteur ou sujet, ou parcourez les rayons dès l’ouverture.',
      voice: 'video-search', color: '#1d4ed8' },
    { icon: '📖', ar: 'جدار الكتب', fr: 'Le mur des livres',
      capAr: 'المس غلافاً لفتح بطاقة الكتاب: قسمه، رفّه، توفره، الحجز ورمز الهاتف.',
      capFr: 'Touchez une couverture : fiche en livre ouvert, cote, disponibilité, réservation et QR.',
      voice: 'video-wall', color: '#a16207' },
    { icon: '📍', ar: 'أين أنت؟', fr: 'Où êtes-vous ?',
      capAr: 'المس مكانك على الخريطة ليُعدّ لك المسار خطوة بخطوة، مع خيار بدون درج.',
      capFr: 'Touchez votre place sur le plan : itinéraire pas-à-pas, distance et accès sans escaliers.',
      voice: 'video-map', color: '#0f766e' },
    { icon: '📷', ar: 'امسح الرمز', fr: 'Scanner un code',
      capAr: 'الكاميرا تقرأ الباركود وملصقات الرفوف SHELF، دون حفظ الصور أو تعرف على الوجوه.',
      capFr: 'La caméra lit codes-barres et étiquettes SHELF, sans enregistrer d’image ni reconnaître de visage.',
      voice: 'video-scan', color: '#7c3aed' },
    { icon: '🎙️', ar: 'الصوت والذكاء', fr: 'Voix et intelligence',
      capAr: 'المساعد الصوتي بمفتاح خادم آمن وحدّ يومي، أو وضع محلي بلا أي اتصال بـ Google.',
      capFr: 'Assistant vocal via jeton serveur limité, ou mode local sans aucun appel à Google.',
      voice: 'video-voice', color: '#2563eb' },
    { icon: '📖', ar: 'حكاة سعيدة', fr: 'Conteur de Saïda',
      capAr: 'نصوص موثّقة تقرأ جملة بجملة مع ترجمة فورية، من بطاقة المكتبة وسيرة الأستاذ وانزار.',
      capFr: 'Des textes vérifiés, lus phrase par phrase avec sous-titres, sans rien inventer.',
      voice: 'video-story', color: '#b45309' },
    { icon: '🗺️', ar: 'الوصول إلى المكتبة', fr: 'Venir à la bibliothèque',
      capAr: 'العنوان، الهاتف، الإحداثيات وخريطة الوصول — مع حساب المسافة داخل المتصفح فقط.',
      capFr: 'Adresse, téléphone, coordonnées et itinéraire ; la distance est calculée dans votre navigateur.',
      voice: 'video-visit', color: '#15803d' },
  ];

  const PER = 6000;
  let i = 0, timer = null, playing = false, startAt = 0, elapsed = 0, speakOn = true;
  const lang = () => (window.slr1Lang?.get?.() === 'ar' ? 'ar' : 'fr');
  const capText = s => lang() === 'ar' ? s.capAr : s.capFr;
  const titleText = s => lang() === 'ar' ? s.ar : s.fr;

  const stage = h('div', { class: 'video-stage', id: 'videoStage' });
  const title = h('h2', { class: 'video-title', dir: 'auto' });
  const caption = h('p', { class: 'video-caption', dir: 'auto' });
  const badge = h('span', { class: 'video-badge' });
  const bar = h('div', { class: 'video-bar' }, h('i', { id: 'videoFill' }));
  const playBtn = btn('⏸ Pause', () => toggle(), 'secondary');
  const narrBtn = btn('🔊 Voix', () => {
    speakOn = !speakOn; narrBtn.textContent = speakOn ? '🔊 Voix' : '🔇 Voix';
    if (!speakOn) speechSynthesis?.cancel(); else say(S[i]);
    voiceStatus();
  }, 'secondary');
  const prevBtn = btn('⏮', () => jump(i - 1), 'secondary');
  const nextBtn = btn('⏭', () => jump(i + 1), 'secondary');
  const voiceInfo = h('p', { class: 'video-voice-info' });
  const heroImg = h('img', { class: 'video-hero', alt: 'Bibliothèque de Saïda · OUANZAR SL-R1' });
  const fileIn = h('input', { type: 'file', accept: 'image/*', style: 'display:none', onchange: () => {
    const f = fileIn.files?.[0]; if (!f) return;
    const rd = new FileReader();
    rd.onload = () => {
      try { localStorage.setItem('slr1_video_hero', String(rd.result)); } catch (e) { /* storage full */ }
      render(); say(S[i]);
    };
    rd.readAsDataURL(f);
  } });
  const imgBtn = btn('📷 Image', () => fileIn.click(), 'secondary');
  const resetImgBtn = btn('↺', () => {
    try { localStorage.removeItem('slr1_video_hero'); } catch (e) {}
    render(); say(S[i]);
  }, 'secondary');
  const heroSrc = () => {
    try { const c = localStorage.getItem('slr1_video_hero'); if (c) return c; } catch (e) {}
    return window.slr1HeroSrc || 'saida-hero.svg';
  };

  function voiceStatus() {
    const V = window.slr1Voices?.() || { find: () => null };
    const v = V.find(lang());
    if (!speakOn) return voiceInfo.textContent = '🔇 Narration désactivée · السرد معطّل';
    if (v) return voiceInfo.textContent = `🔊 ${v.name} (${v.lang})`;
    if (lang() === 'ar' && V.find('fr'))
      return voiceInfo.textContent = '⚠️ الصوت العربي غير مثبّت → السرد بالفرنسية مع الترجمة العربية (Windows > Heure et langue > Voix)';
    voiceInfo.textContent = '⚠️ Aucune voix disponible pour cette langue : sous-titres uniquement';
  }
  function say(s) {
    voiceStatus();
    if (!speakOn || !window.speechSynthesis) return;
    const V = window.slr1Voices?.() || { find: () => null };
    const l = lang();
    let v = V.find(l), text = titleText(s) + '. ' + capText(s);
    if (!v && l === 'ar' && V.find('fr')) { v = V.find('fr'); text = s.fr + '. ' + s.capFr; }
    if (!v) return;
    const sentences = text.match(/[^.!?؟]+[.!?؟]*/g)?.map(x => x.trim()).filter(Boolean) || [text];
    let idx = 0;
    const next = () => { if (idx < sentences.length && speakOn) window.slr1Speak(sentences[idx++], v.lang, null, next); };
    next();
  }
  function visual(s) {
    const mini = (label, tone) => h('div', { class: 'video-mini', style: `--v:c${tone}` }, label);
    if (s.voice === 'video-intro') {
      heroImg.src = heroSrc();
      return h('div', { class: 'video-hero-wrap' }, heroImg);
    }
    if (s.voice === 'video-home') return h('div', { class: 'video-mock' },
      mini('🏛️ مكتبة سعيدة · Saïda'), h('div', { class: 'video-row' }, mini('🤖 Console'), mini('📺 Kiosque')),
      mini('🟢 Catalogue local actif'));
    if (s.voice === 'video-search') return h('div', { class: 'video-mock' },
      mini('🔎 تاريخ الجزائر / Histoire'), mini('📖 Histoire de l’Algérie · HIS-301'), mini('📖 Initiation aux sciences · SCI-001'));
    if (s.voice === 'video-wall') return h('div', { class: 'video-mock' },
      h('div', { class: 'video-row' }, mini('📕Couverture'), mini('📗Couverture'), mini('📘Couverture')),
      mini('📖 Cote · Rayon · Réserver · 📱 QR'));
    if (s.voice === 'video-map') return h('div', { class: 'video-mock' },
      mini('📍 Vous êtes ici'), mini('↑ 4 · → 2 · ↕ Étage 1'), mini('♿ Sans escaliers · 12,5 m'));
    if (s.voice === 'video-scan') return h('div', { class: 'video-mock' },
      mini('📷 [| ||| | |] SHELF:HIS-001'), mini('✅ Rayon identifié · Guide-moi'));
    if (s.voice === 'video-voice') return h('div', { class: 'video-mock' },
      mini('🎙️ Parler · تكلّم'), h('div', { class: 'video-row' }, mini('🟢 Gemini (serveur)'), mini('🔒 Mode local')));
    if (s.voice === 'video-story') return h('div', { class: 'video-mock' },
      mini('📖 ' + (lang() === 'ar' ? 'حكاة سعيدة' : 'Conteur de Saïda')),
      mini(lang() === 'ar' ? 'جملة أولى…' : 'Première phrase…'), mini(lang() === 'ar' ? 'جملة ثانية…' : 'Deuxième phrase…'));
    return h('div', { class: 'video-mock' }, mini('📍 34.8367438, 0.14808'),
      mini('🗺️ Google Maps · OpenStreetMap'), mini('📍 Ma distance (navigateur)'));
  }
  function render() {
    const s = S[i];
    badge.textContent = `${i + 1} / ${S.length}`;
    title.textContent = `${s.icon} ${titleText(s)}`;
    caption.textContent = capText(s);
    stage.style.setProperty('--v', s.color);
    stage.replaceChildren(h('div', { class: 'video-scene', key: s.voice },
      h('div', { class: 'video-emoji' }, s.icon), visual(s)));
    $('#videoFill').style.width = `${((i + 1) / S.length) * 100}%`;
    playBtn.textContent = playing ? '⏸ Pause' : '▶ Lecture';
    voiceStatus();
  }
  function schedule() {
    clearTimeout(timer);
    if (!playing) return;
    startAt = performance.now(); elapsed = 0;
    timer = setTimeout(() => {
      if (i < S.length - 1) { i++; render(); say(S[i]); schedule(); }
      else { playing = false; render(); }
    }, PER);
  }
  function toggle() {
    if (playing) { playing = false; clearTimeout(timer); speechSynthesis?.cancel(); render(); }
    else { playing = true; if (i >= S.length - 1) i = 0; render(); say(S[i]); schedule(); }
  }
  function jump(n) {
    i = Math.max(0, Math.min(S.length - 1, n));
    render(); say(S[i]); if (playing) schedule();
  }
  box.append(card('🎬 ' + (lang() === 'ar' ? 'فيديو تعريفي' : 'Vidéo explicative'),
    h('div', { class: 'video-wrap', id: 'slr1Video' }, stage, badge, title, caption, bar,
      h('div', { class: 'library-actions' }, prevBtn, playBtn, nextBtn, narrBtn,
        btn('↻', () => { i = 0; playing = true; render(); say(S[0]); schedule(); }, 'secondary'),
        imgBtn, resetImgBtn, fileIn), voiceInfo),
    h('p', { class: 'notice' }, lang() === 'ar'
      ? 'فيديو تفاعلي بالصوت والترجمة بالعربية والفرنسية، يعمل دون إنترنت من خادم المكتبة.'
      : 'Vidéo interactive avec voix et sous-titres arabe/français, fonctionne hors ligne depuis le serveur de la bibliothèque.')));
  render();
  const serverHero = new Image();
  serverHero.onload = () => { window.slr1HeroSrc = 'video-hero.jpg'; render(); };
  serverHero.src = 'video-hero.jpg';
  addEventListener('slr1lang', () => { render(); if (playing) say(S[i]); });
  window.slr1Video = { toggle, jump, get playing() { return playing; }, get index() { return i; }, get count() { return S.length; } };
})();
