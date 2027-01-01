'use strict';
// Robot screen: full-screen face and touch interface. Movement shown here is SIMULATED.
(() => {
  // Opening index.html by double-click cannot work (the server refuses 'null' origins): say so.
  if (location.protocol === 'file:') {
    const d = document.createElement('div');
    d.className = 'file-warning';
    d.innerHTML = 'صفحة مفتوحة من ملف · Page ouverte comme fichier. Lancez start_windows.bat puis ouvrez <a href="http://127.0.0.1:8000">http://127.0.0.1:8000</a>';
    document.body.prepend(d);
    return;
  }
  const { $, h, api, base } = window.slr1;
  const L = {
    ar: { whereAmI: 'أين أنت؟', chooseSpot: 'المس مكانك على الخريطة', nearby: 'قريب منك', themes: 'مسارات', visitUs: 'الوصول إلى المكتبة', myDistance: 'مسافتي', aroundKm: 'على بُعد تقريباً', noCoords: 'إحداثيات المكتبة غير محددة', setHere: 'أنت هنا', offlineEmpty: 'بدون إنترنت · اتصل مرة واحدة لتحميل الفهرس', offlineCatalog: 'وضع بدون إنترنت · الفهرس المحفوظ متاح', bookWall: 'جدار الكتب', backWall: 'العودة إلى الجدار', story: 'حكاة سعيدة', stopStory: 'إيقاف', nextStory: 'التالية', moreInfo: 'معلومات', serviceOk: 'الخدمة متاحة', openNow: 'مفتوح الآن', closedNow: 'مغلق الآن', service: 'الخدمة', cloud: 'Gemini', rules: 'محلي', reserve: 'احجز', reserved: 'تم التسجيل · في الانتظار', phoneQr: 'على هاتفك', silent: 'وضع صامت (نص فقط)', youth: 'فضاء الأطفال', bookOfDay: 'كتاب للاكتشاف', steps: 'الخطوات', dirLeft: 'يساراً', dirRight: 'يميناً', dirUp: 'أماماً', floorWord: 'الطابق', assisted: 'إعارة / إرجاع', staffNeeded: 'سجّل الدخول أولاً في تبويب الإدارة', cardNo: 'رقم البطاقة', pin: 'الرمز السري', signIn: 'دخول', scanBook: 'امسح رمز الكتاب', lend: 'إعارة', giveBack: 'إرجاع', lent: 'تمت الإعارة · الإرجاع بتاريخ', returned: 'تم الإرجاع', activeLoans: 'الإعارات الجارية', noLoan: 'لا توجد إعارات جارية', scan: 'مسح كتاب', shelfFound: 'الرف:', bookMissing: 'الكتاب غير موجود في الفهرس', noCam: 'الكاميرا غير متاحة', noFace: 'لا تعرف على الوجوه · لا تُحفظ الصور', missing: 'لم أجد كتابي', wtitle: 'عنوان الكتاب', wauthor: 'المؤلف (اختياري)', send: 'إرسال', noted: 'شكراً، سجلنا طلبك', enrol: 'سجّلني', places: 'أماكن متبقية', full: 'اكتمل العدد', yname: 'الاسم واللقب', contact: 'رقم الهاتف أو بطاقة القارئ', enrolled: 'تم تسجيلك', already: 'أنت مسجل من قبل، أو اكتمل العدد', need: 'املأ الخانتين من فضلك', privacy: 'يطلع أمين المكتبة وحده على الاسم والرقم. للأطفال: رقم الولي.', unknown: 'هذا الرمز غير موجود في الفهرس', similar: 'كتب قريبة', scanned: 'الكتاب الممسوح', scanhint: 'يمكنك أيضاً مسح رمز الكتاب بالقارئ', am: 'صباح الخير!', pm: 'مساء الخير!', settings: 'الإعدادات', big: 'خط كبير', contrast: 'تباين عالٍ', diagb: 'تشخيص (للتقني)', why: 'ما المشكلة؟', not_found: 'كتاب غير موجود', wrong_shelf: 'رف خاطئ', not_understood: 'سؤال غير مفهوم', walk: 'مشياً، حوالي', sec: 'ثانية', cutvoice: 'انقطعت المحادثة الصوتية، اضغط «تكلّم» من جديد', tour: 'جولة تعريفية', novoice: 'لا يوجد صوت عربي مثبت في هذا الحاسوب', write: 'اكتب', local: 'بدون إنترنت', typeit: 'أنا الآن بدون إنترنت، اكتب سؤالك', offmode: 'وضع بدون إنترنت: اكتب سؤالك، البحث يتم في خادم المكتبة', hello: 'مرحباً بكم في مكتبة المطالعة العمومية وانزار عبد الكريم بسعيدة. كيف أساعدك؟', talk: 'تكلّم', book: 'ابحث عن كتاب', guide: 'دلّني', quiz: 'مسابقة', help: 'أمين المكتبة', stop: 'توقف طارئ', release: 'إلغاء التوقف', type: 'اكتب عنوان الكتاب أو موضوعه', go: 'بحث', where: 'إلى أي قسم؟', confirm: 'هل تريد طلب أمين المكتبة؟', yes: 'نعم', no: 'لا', moving: 'أنا في الطريق (محاكاة)', arrived: 'وصلنا! (محاكاة)', stopped: 'توقف طارئ مفعّل', offline: 'الخادم غير متصل', wait: 'لحظة…', acc: 'مسار بدون درج', sim: 'محاكاة', on: 'الميكروفون/الكاميرا تعمل', off: 'الميكروفون متوقف', again: 'سؤال آخر', hearing: 'تكلّم الآن، أنا أسمعك', silent: 'لا أسمع أي صوت: تحقق من الميكروفون في إعدادات Windows', news: 'الأنشطة', none: 'لا توجد إعلانات حالياً', rate: 'هل أعجبتك الخدمة؟', thanks: 'شكراً لك!', sound: 'هذا اختبار الصوت', info: 'معلومات', hours: 'أوقات العمل', address: 'العنوان', phone: 'الهاتف', services: 'الخدمات', ask: 'اسأل سؤالاً', listen: 'أنا أستمع…', unheard: 'لم أسمع جيداً، أعد المحاولة أو اكتب سؤالك', online: 'التعرف على الصوت يتم عبر المتصفح ويحتاج إلى الإنترنت', pick: 'كتاب يناسبك', who: 'لمن الكتاب؟', ages: ['٦ – ٨ سنوات', '٩ – ١١ سنة', '١٢ – ١٥ سنة', 'للكبار'], theme: 'ماذا تحب أن تقرأ؟', none_book: 'لا يوجد كتاب مطابق حالياً، اسأل أمين المكتبة', take: 'خذه على هاتفك', scan: 'امسح الرمز بكاميرا هاتفك', here: 'أنت هنا — اتبع الخط الأخضر', demo: 'هذا مخطط تجريبي، لم يُدخل مخطط المكتبة بعد' },
    fr: { whereAmI: 'Où êtes-vous ?', chooseSpot: 'Touchez votre place sur le plan', nearby: 'Autour de vous', themes: 'Parcours', visitUs: 'Venir à la bibliothèque', myDistance: 'Ma distance', aroundKm: 'à environ', noCoords: 'Coordonnées de la bibliothèque non renseignées', setHere: 'Vous êtes ici', offlineEmpty: 'Hors ligne · connectez-vous une fois pour charger le catalogue', offlineCatalog: 'Hors ligne · catalogue en cache disponible', bookWall: 'Mur des livres', backWall: 'Retour au mur', story: 'Conteur de Saïda', stopStory: 'Arrêter', nextStory: 'Suivant', moreInfo: 'Infos', serviceOk: 'Service actif', openNow: 'Ouvert', closedNow: 'Fermé', service: 'Service', cloud: 'Gemini', rules: 'local', reserve: 'Réserver', reserved: 'Demande enregistrée · en attente', phoneQr: 'Sur mon téléphone', silent: 'Mode silencieux (texte)', youth: 'Espace jeunesse', bookOfDay: 'Un livre à découvrir', steps: 'Étapes', dirLeft: 'à gauche', dirRight: 'à droite', dirUp: 'tout droit', floorWord: 'Étage', assisted: 'Prêt / retour', staffNeeded: 'Connectez-vous d’abord dans l’onglet Admin', cardNo: 'N° de carte', pin: 'PIN', signIn: 'Entrer', scanBook: 'Scannez un livre', lend: 'Prêter', giveBack: 'Rendre', lent: 'Prêt enregistré · à rendre le', returned: 'Retour enregistré', activeLoans: 'Prêts en cours', noLoan: 'Aucun prêt en cours', scan: 'Scanner', shelfFound: 'Rayon :', bookMissing: 'Livre absent du catalogue', noCam: 'Caméra indisponible', noFace: 'Aucune reconnaissance faciale ; les images ne sont pas enregistrées.', missing: 'Je n’ai pas trouvé mon livre', wtitle: 'Titre du livre', wauthor: 'Auteur (facultatif)', send: 'Envoyer', noted: 'Merci, votre demande est notée', enrol: 'M’inscrire', places: 'places restantes', full: 'Complet', yname: 'Nom et prénom', contact: 'Téléphone ou carte lecteur', enrolled: 'Vous êtes inscrit', already: 'Vous êtes déjà inscrit, ou c’est complet', need: 'Remplissez les deux cases', privacy: 'Seul le bibliothécaire voit le nom et le numéro. Enfants : numéro d’un parent.', unknown: 'Ce code n’est pas au catalogue', similar: 'Livres proches', scanned: 'Livre scanné', scanhint: 'Vous pouvez aussi scanner le code-barres d’un livre', am: 'Bonjour !', pm: 'Bonsoir !', settings: 'Réglages', big: 'Grand texte', contrast: 'Contraste élevé', diagb: 'Diagnostic (technicien)', why: 'Quel était le problème ?', not_found: 'Livre introuvable', wrong_shelf: 'Mauvais rayon', not_understood: 'Question non comprise', walk: 'à pied, environ', sec: 's', cutvoice: 'Conversation vocale interrompue, appuyez de nouveau sur « Parler »', tour: 'Visite guidée', novoice: 'Aucune voix française installée sur cet ordinateur', write: 'Écrire', local: 'Hors ligne', typeit: 'Je suis hors ligne, écrivez votre question', offmode: 'Mode hors ligne : écrivez votre question, la réponse vient du serveur de la bibliothèque', hello: 'Bienvenue à la Bibliothèque publique OUANZAR ABDELKRIM de Saïda. Comment puis-je aider ?', talk: 'Parler', book: 'Chercher un livre', guide: 'Guide-moi', quiz: 'Quiz', help: 'Bibliothécaire', stop: 'ARRÊT', release: 'Lever l’arrêt', type: 'Titre ou sujet du livre', go: 'Chercher', where: 'Vers quel rayon ?', confirm: 'Appeler un bibliothécaire ?', yes: 'Oui', no: 'Non', moving: 'Je suis en route (simulation)', arrived: 'Nous y sommes ! (simulation)', stopped: 'Arrêt d’urgence actif', offline: 'Serveur injoignable', wait: 'Un instant…', acc: 'Sans escaliers', sim: 'Simulation', on: 'Micro/caméra actifs', off: 'Micro éteint', again: 'Autre question', hearing: 'Parlez, je vous écoute', silent: 'Je n’entends rien : vérifiez le micro dans les paramètres Windows', news: 'Activités', none: 'Aucune annonce pour le moment', rate: 'Le service vous a plu ?', thanks: 'Merci !', sound: 'Ceci est un test du son', info: 'Infos', hours: 'Horaires', address: 'Adresse', phone: 'Téléphone', services: 'Services', ask: 'Posez une question', listen: 'J’écoute…', unheard: 'Je n’ai pas compris, réessayez ou écrivez', online: 'La reconnaissance vocale passe par le navigateur et nécessite Internet', pick: 'Un livre pour vous', who: 'Pour qui est le livre ?', ages: ['6 – 8 ans', '9 – 11 ans', '12 – 15 ans', 'Adulte'], theme: 'Qu’aimez-vous lire ?', none_book: 'Aucun livre correspondant pour le moment, demandez au bibliothécaire', take: 'Sur mon téléphone', scan: 'Scannez avec l’appareil photo du téléphone', here: 'Vous êtes ici — suivez la ligne verte', demo: 'Plan d’exemple : le plan de la bibliothèque n’est pas encore saisi' },
    en: { whereAmI: 'Where are you?', chooseSpot: 'Tap your spot on the map', nearby: 'Nearby', themes: 'Guided routes', visitUs: 'How to get here', myDistance: 'My distance', aroundKm: 'about', noCoords: 'Library coordinates not set', setHere: 'You are here', offlineEmpty: 'Offline · connect once to load the catalogue', offlineCatalog: 'Offline · cached catalogue available', bookWall: 'Book wall', backWall: 'Back to wall', story: 'Storyteller of Saïda', stopStory: 'Stop', nextStory: 'Next', moreInfo: 'Info', serviceOk: 'Service active', openNow: 'Open', closedNow: 'Closed', service: 'Service', cloud: 'Gemini', rules: 'local', reserve: 'Reserve', reserved: 'Request saved · waiting', phoneQr: 'On my phone', silent: 'Silent mode (text)', youth: 'Children space', bookOfDay: 'A book to discover', steps: 'Steps', dirLeft: 'left', dirRight: 'right', dirUp: 'straight', floorWord: 'Floor', assisted: 'Lend / return', staffNeeded: 'Sign in on the Admin tab first', cardNo: 'Card number', pin: 'PIN', signIn: 'Sign in', scanBook: 'Scan a book', lend: 'Lend', giveBack: 'Return', lent: 'Loan saved · due', returned: 'Return saved', activeLoans: 'Active loans', noLoan: 'No active loan', scan: 'Scan', shelfFound: 'Shelf:', bookMissing: 'Book not found in catalogue', noCam: 'Camera unavailable', noFace: 'No face recognition; images are not stored.', missing: 'I did not find my book', wtitle: 'Book title', wauthor: 'Author (optional)', send: 'Send', noted: 'Thank you, your request is noted', enrol: 'Sign me up', places: 'places left', full: 'Full', yname: 'Full name', contact: 'Phone number or reader card', enrolled: 'You are registered', already: 'Already registered, or no places left', need: 'Please fill in both boxes', privacy: 'Only the librarian sees the name and number. Children: a parent’s number.', unknown: 'This code is not in the catalogue', similar: 'Related books', scanned: 'Scanned book', scanhint: 'You can also scan a book’s barcode', am: 'Good morning!', pm: 'Good evening!', settings: 'Settings', big: 'Large text', contrast: 'High contrast', diagb: 'Diagnostics (installer)', why: 'What went wrong?', not_found: 'Book not found', wrong_shelf: 'Wrong shelf', not_understood: 'Question not understood', walk: 'on foot, about', sec: 's', cutvoice: 'The voice conversation stopped, press Talk again', tour: 'Guided tour', novoice: 'No English voice is installed on this computer', write: 'Type', local: 'Offline', typeit: 'I am offline, please type your question', offmode: 'Offline mode: type your question, the library server answers', hello: 'Welcome to the OUANZAR ABDELKRIM Public Library of Saida. How can I help?', talk: 'Talk', book: 'Find a book', guide: 'Guide me', quiz: 'Quiz', help: 'Librarian', stop: 'STOP', release: 'Release stop', type: 'Book title or topic', go: 'Search', where: 'Which section?', confirm: 'Call a librarian?', yes: 'Yes', no: 'No', moving: 'On my way (simulation)', arrived: 'Here we are! (simulation)', stopped: 'Emergency stop active', offline: 'Server unreachable', wait: 'One moment…', acc: 'Step-free', sim: 'Simulation', on: 'Mic/camera on', off: 'Mic off', again: 'Another question', hearing: 'Speak, I am listening', silent: 'I hear nothing: check the microphone in Windows settings', news: 'Events', none: 'No announcements yet', rate: 'Did you like the service?', thanks: 'Thank you!', sound: 'This is a sound test', info: 'Info', hours: 'Opening hours', address: 'Address', phone: 'Phone', services: 'Services', ask: 'Ask a question', listen: 'Listening…', unheard: 'I did not catch that, try again or type', online: 'Speech recognition runs through the browser and needs Internet', pick: 'A book for you', who: 'Who is the book for?', ages: ['6 – 8', '9 – 11', '12 – 15', 'Adult'], theme: 'What do you like to read?', none_book: 'No matching book for now, ask the librarian', take: 'To my phone', scan: 'Scan with your phone camera', here: 'You are here — follow the green line', demo: 'Sample map: the library map has not been entered yet' },
  };
  let lang = 'ar', open = false, busy = false, speaking = false, estop = false, moving = false, offline = false;
  let fixed = false, map = null, poller = null, idleTimer = null, wake = null, followRoute = false, happyUntil = 0, origin = null;
  const t = k => L[lang][k];
  const voice = () => $('#statusText').textContent;          // state of the Gemini Live session
  const audible = () => voice() !== 'IDLE' && (window.slr1Voice?.speakingUntil || 0) > performance.now();
  const CACHE_KEY = 'slr1_kiosk_cache';
  let cache = {};
  function loadCache() { try { cache = JSON.parse(localStorage.getItem(CACHE_KEY) || '{}') || {}; } catch (e) { cache = {}; } }
  function saveCache() { try { localStorage.setItem(CACHE_KEY, JSON.stringify(cache)); } catch (e) { /* storage full */ } }
  async function cacheCatalogue() {
    if (window.slr1Net.offline) return;
    const paths = {
      books: '/api/books/search?limit=100', sections: '/api/library/sections', info: '/api/library/info',
      map: '/api/v2/map', announcements: '/api/v2/announcements', stories: '/api/v2/stories'
    };
    const next = { saved: new Date().toISOString(), routes: cache.routes || {} };
    await Promise.all(Object.entries(paths).map(async ([k, p]) => {
      try { const d = await api(p); if (d) next[k] = d; } catch (e) { if (cache[k]) next[k] = cache[k]; }
    }));
    if (next.books?.items?.length) { cache = next; saveCache(); }
  }
  const normText = s => String(s || '').toLowerCase().replace(/[أإآٱ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه')
    .replace(/ؤ/g, 'و').replace(/ئ/g, 'ي').replace(/[\u064b-\u0652]/g, '');
  function localSearch(q) {
    const words = normText(q).split(/\s+/).filter(Boolean);
    const books = cache.books?.items || [];
    return words.length ? books.filter(b => {
      const hay = normText([b.title, b.author, b.shelf_code, b.section_code, b.section_name, b.keywords, b.subject, b.isbn].join(' '));
      return words.every(w => hay.includes(w));
    }) : books;
  }

  const svgNS = 'http://www.w3.org/2000/svg';
  const face = document.createElementNS(svgNS, 'svg');
  face.setAttribute('viewBox', '30 55 780 1235');
  face.setAttribute('role', 'img');
  face.setAttribute('aria-label', 'Robot');
  // Decorative glass panels behind the robot (icons only: they show no figures).
  const holo = (x, y, w, h_, icon) => `<g class="holo" transform="translate(${x} ${y})"><rect width="${w}" height="${h_}" rx="18"/><g transform="translate(20 20)">${icon}</g><path d="M22 ${h_ - 48}H${w - 22}M22 ${h_ - 24}H${w - 60}"/></g>`;
  face.innerHTML = `<g aria-hidden="true">${holo(40, 90, 150, 170, '<path d="M0 8Q28 -6 54 8V70Q28 56 0 70ZM54 8Q80 -6 108 8V70Q80 56 54 70Z"/>')}
${holo(650, 110, 150, 180, '<circle cx="55" cy="34" r="30"/><circle cx="55" cy="34" r="9"/><path d="M38 60L55 92L72 60"/>')}
${holo(662, 330, 138, 160, '<circle cx="50" cy="40" r="38"/><path d="M50 16V40L68 52"/>')}</g>
<ellipse class="shadow" cx="420" cy="1262" rx="340" ry="26"/>
<g class="bot">
 <g class="torso">
  <image href="robot_body.webp" width="840" height="1308"/>
  <circle class="ring" cx="420" cy="608" r="40"/><circle class="core" cx="420" cy="608" r="26"/>
  <path class="base" d="M262 1140Q420 1196 578 1140"/>
 </g>
 <g class="arm">
  <image href="robot_arm.webp" width="840" height="1308"/>
 </g>
 <g class="head">
  <image href="robot_head.webp" width="840" height="1308"/>
  <ellipse class="ear" cx="214" cy="248" rx="7" ry="36"/><ellipse class="ear" cx="626" cy="248" rx="7" ry="36"/>
  <g class="eyes"><ellipse class="eye" cx="357" cy="222" rx="29" ry="36"/><ellipse class="eye" cx="483" cy="222" rx="29" ry="36"/></g>
  <path class="mouth" d="M378 294Q420 322 462 294"/>
  <g class="talk"><rect x="371" y="287" width="14" height="30" rx="6"/><rect x="392" y="277" width="14" height="50" rx="6"/><rect x="413" y="282" width="14" height="40" rx="6"/><rect x="434" y="277" width="14" height="50" rx="6"/><rect x="455" y="287" width="14" height="30" rx="6"/></g>
 </g>
</g>`;    // 3D render (scripts/robot3d) with live lights drawn on top

  const root = h('div', { id: 'kiosk', 'data-state': 'idle' });
  const say = h('div', { class: 'k-say', dir: 'auto', 'aria-live': 'polite' });
  const panel = h('div', { class: 'k-panel' });
  const top = h('div', { class: 'k-top' }), bottom = h('div', { class: 'k-bottom' });
  const level = h('meter', { min: 0, max: 0.4, value: 0, class: 'k-level' });
  const heard = h('div', { class: 'k-heard' });
  const hearing = h('div', { class: 'k-hearing' }, level, heard);
  const diag = h('div', { class: 'k-diag', dir: 'ltr' });   // tells the installer where the voice chain stops
  const rating = h('div', { class: 'k-rate' });             // anonymous one-touch opinion
  const tiles = h('div', { class: 'k-tiles' });              // the two things visitors come for
  const masthead = h('header', { class: 'k-head', dir: 'rtl', lang: 'ar' },
    h('div', {}, 'مديرية الثقافة و الفنون لولاية سعيدة'), h('strong', {}, 'مكتبة المطالعة العمومية وانزار عبد الكريم بسعيدة'));
  const ticker = h('div', { class: 'k-ticker', dir: 'auto' });
  root.append(masthead, top, h('div', { class: 'k-main' }, h('div', { class: 'k-face' }, face, h('div', { class: 'k-wave', 'aria-hidden': 'true' }, [1, 2, 3, 4, 5, 6, 7].map(() => h('i', {}))), say, ticker, tiles, rating, hearing, diag), panel), bottom);
  document.body.append(root, h('button', { type: 'button', class: 'kiosk-open', onclick: () => start() }, '🤖 شاشة الروبوت · Écran robot'));

  const privacyPill = h('span', { class: 'k-pill' }), batteryPill = h('span', { class: 'k-pill k-battery' }, '🔋 …');
  const statusPill = h('span', { class: 'k-pill k-service' });
  let serviceMode = 'local', lastScan = '', lastLatency = null;
  function state() {
    const v = voice();
    const s = performance.now() < happyUntil ? 'happy' : estop ? 'stopped' : offline || v === 'ERROR' ? 'error' : moving ? 'moving' : ear ? 'listening' : speaking || v === 'SPEAKING' || audible() ? 'speaking'
      : busy || v === 'CONNECTING' ? 'thinking' : v === 'LISTENING' ? 'listening' : 'idle';
    root.dataset.state = s;
    root.classList.toggle('k-athome', atHome());
    rating.style.display = tiles.style.display = atHome() ? '' : 'none';
    const live = !!ear || !!camStream || (v !== 'IDLE' && v !== 'ERROR');
    privacyPill.textContent = live ? '🔴 ' + t('on') : '🔒 ' + t('off');
    privacyPill.classList.toggle('live', live);
    $('#kMic')?.classList.toggle('on', live);
  }
  function celebrate() { happyUntil = performance.now() + 2600; state(); }
  // Lets the visitor (and the installer) see whether the microphone really picks up sound.
  function microphone() {
    const v = window.slr1Voice, live = open && voice() === 'LISTENING' && !audible() && !!v;
    root.style.setProperty('--voice', String(live ? Math.min(1, (v?.level || 0) * 6) : 0));
    hearing.style.visibility = live ? 'visible' : 'hidden';
    if (!live) return;
    level.value = v.level;
    const silent = performance.now() - v.lastSound > 6000;
    heard.textContent = silent ? t('silent') : t('hearing');
    heard.classList.toggle('warn', silent);
  }
  const flag = key => { try { return localStorage.getItem(key) === '1'; } catch (e) { return false; } };
  function flip(key) { try { localStorage.setItem(key, flag(key) ? '0' : '1'); } catch (e) { /* not remembered */ } look(); }
  function look() { root.classList.toggle('k-big', flag('slr1_big')); root.classList.toggle('k-contrast', flag('slr1_contrast')); }
  function diagnostic() {
    const d = window.slr1Diag || {};
    const on = voice() !== 'IDLE';
    if (flag('slr1_diag')) {
      const line = window.slr1Mode?.local ? 'Mode local : aucun appel à Google'
        : on ? `Google : ${d.replies} réponse(s) · son reçu : ${d.audio}` : d.closed ? `Session fermée : ${d.closed}` : '';
      const extra = `${t('service')} : ${serviceMode} · caméra : ${camStream ? 'on' : 'off'} · STT local : ${window.slr1Mode?.stt ? 'on' : 'off'}${lastScan ? ' · dernier code : ' + lastScan : ''}${lastLatency != null ? ' · ' + lastLatency + ' ms' : ''}`;
      diag.textContent = [line, extra].filter(Boolean).join(' | ');
    } else diag.textContent = !on && d.closed && !d.closed.startsWith('1000') ? '⚠️ ' + t('cutvoice') : '';
  }
  function openNow(hours) {
    if (/confirmer|indicatif|à vérifier|إرشادية|التأكد/i.test(String(hours || ''))) return null;
    const m = String(hours || '').match(/(\d{1,2})[h:](\d{2})\s*[-–—]\s*(\d{1,2})[h:](\d{2})/);
    if (!m) return null;
    const now = new Date(), cur = now.getHours() * 60 + now.getMinutes();
    return cur >= +m[1] * 60 + +m[2] && cur < +m[3] * 60 + +m[4];
  }
  async function refreshStatus() {
    if (window.slr1Net.offline) {
      statusPill.textContent = '📴 ' + t(cache.books?.items?.length ? 'offlineCatalog' : 'offlineEmpty');
      const a = cache.announcements?.items?.[0];
      ticker.textContent = a ? '📣 ' + title(a) : '';
      return;
    }
    try {
      const [info, ann, ai] = await Promise.all([
        api('/api/library/info'), api('/api/v2/announcements'), api('/api/v2/ai/status').catch(() => null)
      ]);
      const isOpen = openNow(info.opening_hours);
      serviceMode = window.slr1Net.offline ? 'offline' : window.slr1Mode?.local ? t('rules')
        : ai?.cloud?.configured ? t('cloud') : t('rules');
      statusPill.textContent = window.slr1Net.offline ? '📴 ' + t('local')
        : isOpen === null ? '🟢 ' + t('serviceOk')
        : isOpen ? '🟢 ' + t('openNow') : '🔴 ' + t('closedNow');
      ticker.textContent = ann.items?.length ? '📣 ' + title(ann.items[0]) : '';
    } catch (e) { statusPill.textContent = '📴 ' + t('offline'); ticker.textContent = ''; }
  }
  setInterval(() => { if (open) { microphone(); diagnostic(); state(); } }, 200);
  function captionFlash() {
    say.classList.add('k-caption');
    clearTimeout(captionFlash.t);
    captionFlash.t = setTimeout(() => say.classList.remove('k-caption'), 900);
  }
  function speak(text) {
    say.textContent = text;
    captionFlash();
    if (flag('slr1_silent') || !window.speechSynthesis || voice() !== 'IDLE') return;
    window.slr1Speak(text, lang, () => { speaking = true; state(); }, () => { speaking = false; state(); });
  }
  // A whole text: Gemini reads it if a conversation is open, otherwise the browser voice, sentence by sentence.
  function readAloud(lines) {
    if (flag('slr1_silent')) { say.textContent = lines.join(' '); captionFlash(); return; }
    if (voice() !== 'IDLE') { if (!window.slr1Narrator?.read(lines.join('\n'))) say.textContent = t('cutvoice'); return; }
    if (!window.speechSynthesis) return;
    const pieces = lines.join(' ').match(/[^.!?؟]+[.!?؟]*/g)?.map(x => x.trim()).filter(Boolean) || [];
    let idx = 0;
    const next = () => {
      if (idx >= pieces.length) { speaking = false; state(); return; }
      window.slr1Speak(pieces[idx++], lang, () => { speaking = true; state(); }, next);
    };
    next();
  }
  function show(...nodes) {
    if (ear) deafen();
    camOff();
    root.classList.add('has-panel');
    panel.replaceChildren(h('button', { type: 'button', class: 'k-close', onclick: home, 'aria-label': 'Fermer' }, '✕'), ...nodes);
    touch();
  }
  const atHome = () => !root.classList.contains('has-panel') && voice() === 'IDLE' && !moving && !estop;
  function thank() { rating.replaceChildren(h('span', {}, t('thanks'))); setTimeout(ratingRow, 5000); }
  function reasons() {
    const timer = setTimeout(ratingRow, 20000);
    rating.replaceChildren(h('span', {}, t('why')), ...['not_found', 'wrong_shelf', 'not_understood'].map(reason => button(t(reason), async () => {
      clearTimeout(timer); touch();
      try { await api('/api/v2/feedback/reason', { json: { reason, language: lang } }); thank(); } catch (e) { say.textContent = t('offline'); }
    }, 'k-why')));
  }
  function ratingRow() {
    rating.replaceChildren(h('span', {}, t('rate')), ...[['😊', 3], ['😐', 2], ['🙁', 1]].map(([icon, value]) =>
      button(icon, async () => {
        touch();
        try { await api('/api/v2/feedback', { json: { rating: value, language: lang } }); if (value === 1) return reasons(); thank(); }
        catch (e) { say.textContent = t('offline'); }
      }, 'k-r' + value)));
  }
  const title = a => (lang === 'ar' ? a.title_ar || a.title_fr : a.title_fr || a.title_ar);
  const localText = (d, key) => lang === 'ar' ? (d[key + '_ar'] || d[key]) : (d[key] || d[key + '_ar']);
  let notes = [], noteIndex = 0, lastTouch = performance.now();
  async function loadNotes() {
    if (window.slr1Net.offline) { notes = cache.announcements?.items || []; return; }
    try { notes = (await api('/api/v2/announcements')).items; } catch (e) { notes = cache.announcements?.items || []; }
  }
  async function news() {
    await loadNotes();
    let events = [], picks = [];
    try { events = (await api('/api/v2/activities')).items; } catch (e) { /* announcements are still shown */ }
    picks = window.slr1Net.offline ? (cache.books?.items || []).slice(0, 3)
      : await api('/api/books/search?limit=3').then(d => d.items || []).catch(() => (cache.books?.items || []).slice(0, 3));
    show(h('h3', {}, '📣 ' + t('news')), ...(notes.length ? notes.map(a => h('div', { class: 'k-book', dir: 'auto' },
      h('strong', {}, title(a)), h('small', {}, [a.starts, a.ends].filter(Boolean).join(' → ')))) : []), ...(events.length ? events.map(a => h('div', { class: 'k-book', dir: 'auto' },
      h('strong', {}, title(a)), h('small', {}, `${a.day} ${a.time} · ${a.places_left ? a.places_left + ' ' + t('places') : t('full')}`),
      a.places_left ? button('✍️ ' + t('enrol'), () => enrolForm(a), 'k-enrol') : null)) : []),
      picks.length ? h('h3', {}, '✨ ' + t('bookOfDay')) : null,
      ...picks.slice(0, 1).map(b => bookCard(b.title, `${b.author || ''} · ${b.shelf_code || ''} · ${b.availability || ''}`, b.section_code, b.id)),
      button('📖 ' + t('story'), storyteller, 'k-backwall'),
      notes.length || events.length || picks.length ? null : h('p', {}, t('none')));
    speak(notes.length ? notes.map(title).join('. ') : t('none'));
  }
  async function bookWall() {
    stopStory();
    const box = h('div', { class: 'k-bookwall', id: 'kBookWall' }, h('p', {}, t('wait')));
    show(h('h3', {}, '📚 ' + t('bookWall')), box);
    try {
      const items = window.slr1Net.offline ? (cache.books?.items || []).slice(0, 24)
        : (await api('/api/books/search?limit=24')).items || [];
      if (!items.length) { box.textContent = t('offline'); return; }
      box.replaceChildren(...items.map(b => h('button', { type: 'button', class: 'k-booktile', onclick: () => openBook(b) },
        h('img', { src: base() + `/api/books/${b.id}/cover`, alt: '', loading: 'lazy' }),
        h('strong', { dir: 'auto' }, b.title), h('small', { dir: 'auto' }, b.author || ''))));
      celebrate(); speak(t('bookWall'));
    } catch (e) { box.textContent = t('offline'); }
  }
  function openBook(b) {
    const qrBox = h('div', {});
    const right = h('div', { class: 'k-page k-page-right', dir: 'auto' },
      h('p', {}, '📖 ' + (b.shelf_code || '') + ' · ' + (b.section_name || b.section_code || '')),
      h('p', {}, '🟢 ' + (b.availability || '')),
      h('small', {}, [b.language, b.isbn].filter(Boolean).join(' · ')),
      h('div', { class: 'k-book-actions' },
        b.section_code ? button('🧭 ' + t('guide'), () => guide(b.section_code)) : null,
        button('🔖 ' + t('reserve'), async () => {
          try { const r = await api(`/api/v2/books/${b.id}/reserve`, { method: 'POST' }); qrBox.textContent = `🔖 ${t('reserved')} (${r.waiting})`; }
          catch (e) { qrBox.textContent = '⚠️ ' + t('offline'); }
        }),
        button('📱 ' + t('phoneQr'), () => { const q = h('div', {}); takeAway(b.id, q); qrBox.replaceChildren(q); })),
      qrBox, button('↩ ' + t('backWall'), bookWall, 'k-backwall'));
    show(h('h3', {}, '📖 ' + t('bookWall')), h('div', { class: 'k-openbook' },
      h('div', { class: 'k-page k-page-left' },
        h('img', { class: 'k-cover', src: base() + `/api/books/${b.id}/cover`, alt: b.title }),
        h('strong', { dir: 'auto' }, b.title), h('small', { dir: 'auto' }, b.author || '')), right));
    celebrate(); speak(b.title);
  }
  let storyTimer = null;
  function stopStory() { clearInterval(storyTimer); storyTimer = null; window.speechSynthesis?.cancel(); }
  async function storyteller() {
    stopStory();
    let items = [];
    if (window.slr1Net.offline) items = cache.stories?.items || [];
    else try { items = (await api('/api/v2/stories')).items || []; } catch (e) { items = cache.stories?.items || []; }
    const about = window.slr1About?.[lang];
    if (about) items = [...items, { title_ar: about.title, title_fr: about.title,
      text_ar: about.text.join(' '), text_fr: about.text.join(' '), credit: '' }];
    if (!items.length) { show(h('h3', {}, '📖 ' + t('story')), h('p', {}, t('offline'))); return; }
    const label = s => lang === 'ar' ? (s.title_ar || s.title_fr) : (s.title_fr || s.title_ar);
    const pickStory = (s, idx) => {
      stopStory();
      const text = lang === 'ar' ? (s.text_ar || s.text_fr) : (s.text_fr || s.text_ar);
      const lines = text.match(/[^.!?؟]+[.!?؟]*/g)?.map(x => x.trim()).filter(Boolean) || [text];
      const line = h('p', { class: 'k-story-line', dir: 'auto' });
      const view = h('div', { class: 'k-story' }, h('h3', { dir: 'auto' }, label(s)), line,
        s.credit ? h('small', { dir: 'auto' }, s.credit) : null,
        h('div', { class: 'k-book-actions' },
          button('⏹ ' + t('stopStory'), () => { stopStory(); storyteller(); }, 'k-backwall'),
          button('➡ ' + t('nextStory'), () => pickStory(items[(idx + 1) % items.length], (idx + 1) % items.length), 'k-backwall')));
      show(h('h3', {}, '📖 ' + t('story')), view);
      let i = 0;
      const advance = () => {
        if (i >= lines.length) { stopStory(); celebrate(); return; }
        line.textContent = lines[i]; say.textContent = lines[i]; captionFlash();
        if (!flag('slr1_silent') && voice() === 'IDLE' && window.speechSynthesis) {
          speechSynthesis.cancel();
          const u = new SpeechSynthesisUtterance(lines[i]);
          u.lang = { ar: 'ar-SA', fr: 'fr-FR', en: 'en-US' }[lang];
          const found = speechSynthesis.getVoices().filter(x => !window.slr1Net.offline || x.localService)
            .find(x => x.lang.toLowerCase().startsWith(lang.slice(0, 2)));
          if (found) u.voice = found;
          u.onend = () => { i++; storyTimer = setTimeout(advance, 600); };
          speechSynthesis.speak(u);
        } else storyTimer = setTimeout(() => { i++; advance(); }, 4200);
      };
      advance();
    };
    show(h('h3', {}, '📖 ' + t('story')), h('div', { class: 'k-choices' }, items.map((s, i) => button(label(s), () => pickStory(s, i), 'k-theme'))));
  }
  function biography() {
    const a = window.slr1About[lang];
    show(h('h3', {}, '👤 ' + a.title), h('img', { class: 'k-portrait', src: 'ouanzar.webp', alt: a.title }),
      button('🔊 ' + a.listen, () => { touch(); readAloud(a.text); }, 'k-listen'), ...a.text.map(line => h('p', { dir: 'auto' }, line)));
    speak(a.short);
  }
  // Waiting screen: when nobody has touched the robot for 30 s, show the announcements one by one, silently.
  function attract() {
    if (!open || !atHome() || !notes.length || performance.now() - lastTouch < 30000) return;
    say.textContent = '📣 ' + title(notes[noteIndex++ % notes.length]);
  }
  setInterval(attract, 8000);
  setInterval(() => { if (open) { loadNotes(); refreshStatus(); cacheCatalogue(); } }, 60000);
  let gazing = null;
  root.addEventListener('pointerdown', e => {
    lastTouch = performance.now();
    const r = face.getBoundingClientRect(), dx = e.clientX - (r.left + r.width / 2);
    root.dataset.gaze = dx < -40 ? 'left' : dx > 40 ? 'right' : '';
    clearTimeout(gazing); gazing = setTimeout(() => { root.dataset.gaze = ''; }, 2500);
  });
  // Two beeps and a sentence: separates a speaker problem from a Google problem.
  function testSound() {
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    ctx.resume();
    [0, 0.35].forEach(at => {
      const o = ctx.createOscillator(), g = ctx.createGain();
      o.frequency.value = 880; g.gain.value = 0.25; o.connect(g); g.connect(ctx.destination);
      o.start(ctx.currentTime + at); o.stop(ctx.currentTime + at + 0.2);
    });
    setTimeout(() => ctx.close(), 1500);
    root.dataset.soundTests = (+root.dataset.soundTests || 0) + 1;
    if (speak(t('sound')) === false) say.textContent = t('novoice');
  }
  // Question by voice without Gemini: browser recognition -> library server -> browser speech.
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  let ear = null, camStream = null, camTimer = null, camBusy = false, childMode = false;
  function deafen() { const r = ear; ear = null; r?.abort(); state(); }
  async function info() {
    let d;
    if (window.slr1Net.offline) d = cache.info;
    else try { d = await api('/api/library/info'); offline = false; } catch (e) { d = cache.info; offline = true; }
    if (!d) { say.textContent = t('offline'); return state(); }
    const answer = h('div', { id: 'kAnswer', dir: 'auto' });
    const input = h('input', { id: 'kAsk', placeholder: t('ask'), dir: 'auto', autocomplete: 'off' });
    const send = async () => {
      const text = input.value.trim();
      if (!text) return;
      touch();
      const r = await ask({ text });
      if (!r) return;
      const books = r.data.books || [], text_ = books.length ? r.reply.split('\n')[0] : r.reply;   // cards replace the list
      answer.replaceChildren(h('p', { dir: 'auto', style: 'white-space:pre-line' }, text_),
        ...books.slice(0, 5).map(b => bookCard(b.title, `${b.author} · ${b.shelf_code} · ${b.availability}`, b.section_code)));
      speak(text_); say.textContent = '';
    };
    const listen = async () => {
      if (ear || voice() !== 'IDLE') return;                     // Gemini already owns the microphone
      window.speechSynthesis?.cancel(); speaking = false;
      if (window.slr1Mode?.local) {
        if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') { say.textContent = t('typeit'); return; }
        let stream = null, rec = null;
        try {
          stream = await navigator.mediaDevices.getUserMedia({ audio: true });
          const chunks = [];
          rec = new MediaRecorder(stream);
          rec.ondataavailable = e => { if (e.data.size) chunks.push(e.data); };
          const done = new Promise(resolve => { rec.onstop = resolve; });
          say.textContent = t('listen'); state();
          rec.start();
          setTimeout(() => { if (rec.state === 'recording') rec.stop(); }, 8000);
          await done;
          const body = new FormData();
          body.append('audio', new Blob(chunks, { type: rec.mimeType || 'audio/webm' }), 'voice.webm');
          const r = await api('/api/v2/stt?language=' + lang, { method: 'POST', body });
          if (r.text) { input.value = r.text; send(); }
          else say.textContent = t('unheard');
        } catch (e) { say.textContent = t('unheard'); }
        finally { if (rec?.state === 'recording') rec.stop(); stream?.getTracks().forEach(x => x.stop()); state(); }
        return;
      }
      const r = ear = new SR();
      r.lang = { ar: 'ar-DZ', fr: 'fr-FR', en: 'en-US' }[lang];
      r.onresult = e => { input.value = e.results[0][0].transcript; if (e.results[0].isFinal) { ear = null; send(); } };
      r.onerror = () => { if (ear === r) { ear = null; say.textContent = t('unheard'); state(); } };
      r.onend = () => { if (ear === r) { ear = null; say.textContent = t('unheard'); state(); } };
      say.textContent = t('listen'); r.start(); state();
    };
    const canHear = (window.slr1Mode?.local ? window.slr1Mode.stt : !!SR) && !window.slr1Net.offline;
    input.addEventListener('keydown', e => { if (e.key === 'Enter') send(); touch(); });
    show(h('h3', {}, 'ℹ️ ' + t('ask')),
      h('div', { class: 'k-askline' }, input, button(t('go'), send, 'k-send'), canHear ? button('🎤', listen, 'k-ear') : null),
      h('div', { class: 'k-book-actions' }, ...[
        ['📚', 'Où se trouvent les livres d’histoire ?', 'أين توجد كتب التاريخ؟'],
        ['🧒', 'Recommande-moi un roman pour enfants', 'اقترح عليّ رواية للأطفال'],
        ['🕘', 'Quels sont les horaires ?', 'ما أوقات العمل؟']
      ].map(([icon, fr, ar]) => button(icon + ' ' + (lang === 'ar' ? ar : fr), () => { input.value = lang === 'ar' ? ar : fr; send(); }, 'k-theme'))),
      window.slr1Net.offline ? h('small', {}, t('offmode')) : window.slr1Mode?.local ? h('small', {}, window.slr1Mode.stt ? 'Mode local · reconnaissance vocale locale' : t('offmode')) : SR ? h('small', {}, t('online')) : null, answer,
      h('h3', { dir: 'auto' }, localText(d, 'name')),
      ...['hours', 'address', 'phone', 'email', 'tutelle', 'services']
        .map(key => [key, localText(d, key)])
        .filter(([, v]) => v)
        .map(([label, value]) => h('div', { class: 'k-book', dir: 'auto' }, h('strong', {}, t(label) || label),
          h('small', { dir: label === 'phone' || label === 'email' ? 'ltr' : 'auto' }, value))),
      button('📍 ' + t('visitUs'), visitUs, 'k-send'));
  }
  function camOff() {
    clearInterval(camTimer); camTimer = null;
    camStream?.getTracks().forEach(x => x.stop()); camStream = null;
    const v = $('#kScanVideo'); if (v) v.srcObject = null;
    state();
  }
  async function vision(onCode) {
    camOff();
    const video = h('video', { id: 'kScanVideo', class: 'k-scan-video', autoplay: true, playsinline: true, muted: true });
    const result = h('div', { id: 'kScanResult', class: 'k-scan-result', dir: 'auto' });
    show(h('h3', {}, '📷 ' + t('scan')), video, result, h('small', {}, t('noFace')));
    if (!navigator.mediaDevices?.getUserMedia) { result.textContent = t('noCam'); return; }
    try {
      camStream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment' } });
      video.srcObject = camStream; state();
      const canvas = h('canvas');
      camTimer = setInterval(async () => {
        if (camBusy || !video.videoWidth) return;
        camBusy = true;
        try {
          canvas.width = video.videoWidth; canvas.height = video.videoHeight;
          canvas.getContext('2d').drawImage(video, 0, 0);
          const blob = await new Promise(r => canvas.toBlob(r, 'image/jpeg', 0.85));
          const f = new FormData(); f.append('image', blob, 'frame.jpg');
          const d = await api('/api/v2/vision/codes', { body: f });
          if (d.codes.length) {
            const code = d.codes[0].data;
            lastScan = code.slice(0, 40);
            if (onCode) { camOff(); camBusy = false; onCode(code); return; }
            if (d.shelves.length) {
              const shelf = d.shelves[0], sec = shelf.split('-')[0], pt = mapPoints()[sec];
              if (pt) origin = { x: pt.x, y: pt.y, floor: pt.floor };
              result.replaceChildren(h('strong', {}, t('setHere') + ' · ' + shelf),
                button('🧭 ' + t('where'), () => chooseSection(), 'k-send'));
              speak(t('setHere') + ' ' + sec);
            } else {
              const found = await api('/api/v2/scan?code=' + encodeURIComponent(code)).catch(() => null);
              const b = found?.book;
              if (b) {
                result.replaceChildren(h('strong', { dir: 'auto' }, b.title),
                  h('small', { dir: 'auto' }, `${b.author || ''} · ${b.shelf_code || ''} · ${b.availability || ''}`),
                  b.section_code ? button('🧭 ' + t('guide'), () => guide(b.section_code), 'k-send') : null);
                speak(b.title);
              } else {
                result.textContent = `${t('bookMissing')} · ${code}`;
                speak(t('bookMissing'));
              }
            }
            camOff();
          }
        } catch (e) { offline = true; result.textContent = t('offline'); camOff(); }
        camBusy = false;
      }, 1000);
    } catch (e) { camOff(); result.textContent = t('noCam'); }
  }
  // "Find a book that suits you": two touches, then suggestions from the real catalogue with the reason.
  const AGES = ['6-8', '9-11', '12-15', ''];
  function pick() {
    show(h('h3', {}, '✨ ' + t('who')), h('div', { class: 'k-choices' }, AGES.map((age, i) => button(t('ages')[i], () => pickTheme(age), 'k-age'))));
    speak(t('who'));
  }
  async function pickTheme(age) {
    try {
      const d = await api('/api/library/sections');
      show(h('h3', {}, '✨ ' + t('theme')), h('div', { class: 'k-choices' }, d.items.map(s => button(s.name, () => suggest(age, s.code), 'k-theme'))));
      speak(t('theme'));
    } catch (e) { offline = true; say.textContent = t('offline'); state(); }
  }
  function takeAway(id, box) {
    box.replaceChildren(h('img', { class: 'k-qr', alt: 'QR', src: base() + `/api/v2/books/${id}/qr.png` }), h('small', {}, t('scan')));
    touch();
  }
  async function suggest(age, section) {
    try {
      const d = await api(`/api/v2/recommend?lang=${lang}&section=${encodeURIComponent(section)}` + (age ? '&age=' + age : ''));
      offline = false;
      show(h('h3', {}, '✨ ' + t('pick')), ...(d.items.length ? d.items.map(b => {
        const card = bookCard(b.title, `${b.author} · ${b.shelf_code} · ${b.availability}`, b.section_code, b.id), out = h('div', {});
        card.append(h('small', {}, b.why.join(' · ')), out);
        return card;
      }) : [h('p', {}, t('none_book')), button('🙋 ' + t('help'), librarian)]), button(t('again'), pick));
      speak(d.items.length ? t('pick') : t('none_book'));
    } catch (e) { offline = true; say.textContent = t('offline'); state(); }
  }
  function youth() {
    childMode = true;
    show(h('h3', {}, '🧒 ' + t('youth')),
      h('div', { class: 'k-choices' }, AGES.filter(Boolean).map(age => button(t('ages')[AGES.indexOf(age)], () => pickTheme(age), 'k-age'))),
      h('small', {}, 'Mode enfant : aucun envoi au cloud'));
    speak(t('youth'));
  }
  async function assisted(mode = 'lend', cardCode = '') {
    if (!window.slr1Auth?.token) {
      show(h('h3', {}, '📖 ' + t('assisted')), h('p', {}, t('staffNeeded')));
      return;
    }
    const out = h('div', { class: 'k-assisted-out', dir: 'auto' });
    const handleCode = async raw => {
      const code = String(raw || '').trim();
      if (code.length < 4) return;
      codeIn.value = code; lastScan = code.slice(0, 40);
      try {
        const found = await api('/api/v2/scan?code=' + encodeURIComponent(code));
        if (mode === 'lend') {
          if (!cardCode) { out.textContent = '⚠️ ' + t('cardNo'); return; }
          const loan = await api('/api/v2/loans', { method: 'POST', json: { card_code: cardCode, book_id: found.book.id } });
          out.textContent = `✅ ${t('lent')} ${loan.due_at}`; celebrate(); speak(t('lent') + ' ' + loan.due_at);
        } else {
          const active = (await api('/api/v2/loans/active')).items;
          const row = active.find(x => x.title === found.book.title);
          if (!row) { out.textContent = '⚠️ ' + t('noLoan'); return; }
          await api(`/api/v2/loans/${row.loan_id}/return`, { method: 'POST' });
          out.textContent = '✅ ' + t('returned'); celebrate(); speak(t('returned'));
        }
      } catch (e) { out.textContent = '⚠️ ' + e.message; }
    };
    const codeIn = h('input', { id: 'kAssistCode', placeholder: t('scanBook'), dir: 'ltr', autocomplete: 'off' });
    codeIn.addEventListener('keydown', e => { if (e.key === 'Enter') handleCode(codeIn.value); touch(); });
    const camBtn = button('📷', () => vision(handleCode), 'k-send');
    const tabs = () => h('div', { class: 'k-choices' },
      button('📤 ' + t('lend'), () => assisted('lend', cardCode), 'k-age'),
      button('📥 ' + t('giveBack'), () => assisted('return', cardCode), 'k-age'));
    if (mode === 'lend' && !cardCode) {
      const card = h('input', { id: 'kAssistCard', placeholder: t('cardNo'), dir: 'ltr', autocomplete: 'off' });
      const pin = h('input', { id: 'kAssistPin', type: 'password', placeholder: t('pin'), dir: 'ltr', autocomplete: 'off' });
      card.addEventListener('keydown', e => { if (e.key === 'Enter') pin.focus(); touch(); });
      const signIn = async () => {
        try {
          const r = await api('/api/v2/reader/login', { json: { card_code: card.value.trim(), pin: pin.value } });
          if (r?.token) assisted('lend', card.value.trim());
        } catch (e) { out.textContent = '⚠️ ' + e.message; }
      };
      pin.addEventListener('keydown', e => { if (e.key === 'Enter') signIn(); touch(); });
      show(h('h3', {}, '📖 ' + t('assisted')), tabs(mode), card, pin,
        button('🔑 ' + t('signIn'), signIn, 'k-send'), out);
      card.focus();
      return;
    }
    show(h('h3', {}, '📖 ' + t('assisted') + (cardCode ? ' · ' + cardCode : '')), tabs(mode),
      h('div', { class: 'k-askline' }, codeIn, button('🔎', () => handleCode(codeIn.value), 'k-send'), camBtn), out);
    if (mode === 'return') {
      try {
        const rows = (await api('/api/v2/loans/active')).items;
        const list = h('div', { class: 'k-loans' }, ...(rows.length ? rows.map(x => h('div', { class: 'k-book', dir: 'auto' },
          h('strong', {}, x.title), h('small', {}, `${x.card_code} · ${x.due_at || ''}${x.overdue ? ' ⚠️' : ''}`),
          button('✅ ' + t('giveBack'), async () => {
            try { await api(`/api/v2/loans/${x.loan_id}/return`, { method: 'POST' }); out.textContent = '✅ ' + t('returned'); assisted('return', cardCode); }
            catch (e) { out.textContent = '⚠️ ' + e.message; }
          }, 'k-send'))) : [h('p', {}, t('noLoan'))]));
        panel.append(h('h3', {}, t('activeLoans')), list);
      } catch (e) { out.textContent = '⚠️ ' + e.message; }
    } else codeIn.focus();
  }
  function homeTiles() {
    const tile = (icon, key, fn, cls) => h('button', { type: 'button', class: cls, onclick: () => { touch(); fn(); } }, h('span', {}, icon), t(key));
    tiles.replaceChildren(tile('📚', 'book', findBook, 'k-tile-find'), tile('✨', 'pick', pick, 'k-tile-pick'),
      tile('📖', 'bookWall', bookWall, 'k-tile-about k-tile-wall'),
      h('button', { type: 'button', class: 'k-tile-about', onclick: () => { touch(); biography(); } }, h('span', {}, '👤'), window.slr1About[lang].title));
  }
  function home() {
    drawer.hidden = true;
    deafen(); camOff(); stopStory(); childMode = false; origin = null; followRoute = false; root.classList.remove('has-panel'); panel.replaceChildren();
    say.textContent = t(new Date().getHours() < 12 ? 'am' : 'pm') + ' ' + t('hello'); window.speechSynthesis?.cancel(); speaking = false; state();
  }
  function touch() {                              // forget the last visitor after 90 s of silence
    clearTimeout(idleTimer);
    idleTimer = setTimeout(() => { if (!moving && voice() === 'IDLE') home(); else touch(); }, 90000);
  }
  const button = (label, onclick, cls) => h('button', { type: 'button', class: cls, onclick }, label);
  function bookCard(title, info, section, id) {
    const out = h('div', {});
    const reserve = async () => {
      touch();
      try {
        const r = await api(`/api/v2/books/${id}/reserve`, { method: 'POST' });
        out.textContent = `🔖 ${t('reserved')} (${r.waiting})`; speak(t('reserved'));
      } catch (e) { out.textContent = '⚠️ ' + t('offline'); }
    };
    return h('div', { class: 'k-book' }, h('strong', { dir: 'auto' }, title), h('small', { dir: 'auto' }, info),
      section ? button('🗺️ ' + t('guide'), () => guide(section)) : null,
      id ? button('📱 ' + t('phoneQr'), () => { const box = h('div', {}); takeAway(id, box); out.replaceChildren(box); }, 'k-take') : null,
      id ? button('🔖 ' + t('reserve'), reserve, 'k-reserve') : null, out);
  }

  async function ask(body) {
    if (window.slr1Net.offline) {
      const books = localSearch(body.text || '').slice(0, 8);
      return { reply: books.length ? t('offlineCatalog') : t('none_book'), data: { books }, provider: 'cache', language: lang };
    }
    busy = true; say.textContent = t('wait'); state();
    const started = performance.now();
    try {
      const r = await api('/api/v2/chat', { json: { language: lang, local_only: window.slr1Net.offline || !!window.slr1Mode?.local, ...(childMode ? { child_mode: true } : {}), ...body } });
      lastLatency = Math.round(performance.now() - started);
      offline = false; return r;
    } catch (e) {
      if (!window.slr1Net.offline) {
        window.slr1Net.down?.(true);
        const books = localSearch(body.text || '').slice(0, 8);
        return { reply: books.length ? t('offlineCatalog') : t('offline'), data: { books }, provider: 'cache', language: lang };
      }
      offline = true; say.textContent = t('offline'); return null;
    }
    finally { busy = false; state(); }
  }
  function wishForm() {
    const name = h('input', { id: 'kWish', placeholder: t('wtitle'), dir: 'auto', autocomplete: 'off', maxlength: 200 });
    const author = h('input', { id: 'kWishBy', placeholder: t('wauthor'), dir: 'auto', autocomplete: 'off', maxlength: 120 });
    const note = h('p', { id: 'kNote' });
    show(h('h3', {}, '🔎 ' + t('missing')), name, author, button(t('send'), async () => {
      touch();
      if (name.value.trim().length < 2) { note.textContent = t('wtitle'); return; }
      try {
        await api('/api/v2/wishes', { json: { title: name.value, author: author.value } });
        name.value = author.value = ''; note.textContent = t('noted'); speak(t('noted'));
      } catch (e) { note.textContent = t('offline'); }
    }, 'k-send'), note);
  }
  function enrolForm(a) {
    const who = h('input', { id: 'kName', placeholder: t('yname'), dir: 'auto', autocomplete: 'off', maxlength: 100 });
    const contact = h('input', { id: 'kContact', placeholder: t('contact'), dir: 'ltr', autocomplete: 'off', maxlength: 40 });
    const note = h('p', { id: 'kNote' });
    show(h('h3', { dir: 'auto' }, '🗓️ ' + title(a)), h('p', {}, `${a.day} ${a.time}`), who, contact, h('small', {}, t('privacy')),
      button(t('enrol'), async () => {
        touch();
        if (who.value.trim().length < 3 || contact.value.trim().length < 4) { note.textContent = t('need'); return; }
        try {
          await api(`/api/v2/activities/${a.id}/register`, { json: { name: who.value, contact: contact.value } });
          who.value = contact.value = ''; note.textContent = t('enrolled'); speak(t('enrolled'));
        } catch (e) { note.textContent = t('already'); }
      }, 'k-send'), note);
  }
  // A USB barcode reader behaves like a very fast keyboard that ends with Enter.
  let typed = '', typedAt = 0;
  document.addEventListener('keydown', e => {
    if (!open || /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName)) { typed = ''; return; }
    const now_ = performance.now();
    if (now_ - typedAt > 120) typed = '';
    typedAt = now_;
    if (e.key === 'Enter') {
      const code = typed; typed = '';
      if (code.replace(/\D/g, '').length >= 8) { e.preventDefault(); scanned(code); }
    } else if (/^[0-9Xx-]$/.test(e.key)) typed += e.key;
  }, true);
  async function scanned(code) {
    touch();
    if (window.slr1Net.offline) {
      const clean = String(code || '').replace(/\D/g, '');
      const hit = (cache.books?.items || []).find(b => String(b.isbn || '').replace(/\D/g, '') === clean)
        || localSearch(code)[0];
      if (hit) {
        const row = b => bookCard(b.title, `${b.author || ''} · ${b.shelf_code || ''} · ${b.availability || ''}`, b.section_code, b.id);
        show(h('h3', {}, '📖 ' + t('scanned')), row(hit)); celebrate(); speak(hit.title);
      } else show(h('h3', {}, t('unknown')), h('p', { dir: 'ltr' }, code), button('🔎 ' + t('missing'), wishForm, 'k-send'));
      return;
    }
    try {
      const d = await api('/api/v2/scan?code=' + encodeURIComponent(code));
      const row = b => bookCard(b.title, `${b.author} · ${b.shelf_code} · ${b.availability}`, b.section_code, b.id);
      show(h('h3', {}, '📖 ' + t('scanned')), row(d.book), d.similar.length ? h('h3', {}, t('similar')) : null, ...d.similar.map(row));
      celebrate(); speak(d.book.title);
    } catch (e) { show(h('h3', {}, t('unknown')), h('p', { dir: 'ltr' }, code), button('🔎 ' + t('missing'), wishForm, 'k-send')); speak(t('unknown')); }
  }
  function findBook() {
    const input = h('input', { id: 'kQuery', placeholder: t('type'), dir: 'auto', autocomplete: 'off' });
    const results = h('div', { id: 'kResults' });
    const go = async () => {
      if (!input.value.trim()) return;
      if (/^[\d\sXx-]{8,}$/.test(input.value.trim())) return scanned(input.value.trim());      // barcode typed or scanned
      if (window.slr1Net.offline) {
        const books = localSearch(input.value.trim()).slice(0, 8);
        results.replaceChildren(...(books.length ? books.map(b => bookCard(b.title,
          `${b.author || ''} · ${b.shelf_code || ''} · ${b.availability || ''}`, b.section_code, b.id))
          : [h('p', {}, t('none_book'))]));
        speak(books.length ? t('bookWall') : t('none_book'));
        return;
      }
      const r = await ask({ text: input.value.trim(), agent: 'book_search' });
      if (!r) return;
      const books = r.data.books || [];
      results.replaceChildren(...books.map(b => bookCard(b.title, `${b.author} · ${b.shelf_code} · ${b.availability}`, b.section_code, b.id)));
      speak(books.length ? r.reply.split('\n')[0] : r.reply);
    };
    input.addEventListener('keydown', e => { if (e.key === 'Enter') go(); touch(); });
    show(h('h3', {}, t('book')), input, button(t('go'), go), results, h('small', {}, t('scanhint')), button('🔎 ' + t('missing'), wishForm, 'k-missing'));
    input.focus(); speak(t('type'));
  }
  async function chooseSection() {
    if (window.slr1Net.offline && cache.sections?.items?.length) {
      const items = cache.sections.items;
      show(h('h3', {}, t('where')), h('label', {}, h('input', { type: 'checkbox', id: 'kAcc', style: 'width:auto' }), ' ♿ ' + t('acc')),
        h('div', {}, items.map(s => button(s.name, () => guide(s.code)))), button('📍 ' + t('whereAmI'), whereAmI, 'k-send'));
      speak(t('where')); return;
    }
    try {
      const d = await api('/api/library/sections');
      show(h('h3', {}, t('where')), h('label', {}, h('input', { type: 'checkbox', id: 'kAcc', style: 'width:auto' }), ' ♿ ' + t('acc')),
        h('div', {}, d.items.map(s => button(s.name, () => guide(s.code)))), button('📍 ' + t('whereAmI'), whereAmI, 'k-send'));
      speak(t('where'));
    } catch (e) { offline = true; say.textContent = t('offline'); state(); }
  }
  function mapPoints() { return map?.points || cache.map?.points || {}; }
  function nearbySections(at) {
    return Object.entries(mapPoints()).map(([code, p]) => ({ code, dist: Math.abs(p.x - at.x) + Math.abs(p.y - at.y) }))
      .sort((a, b) => a.dist - b.dist).slice(0, 5);
  }
  async function whereAmI() {
    try { map = window.slr1Net.offline ? (cache.map || null) : await api('/api/v2/map'); } catch (e) { map = cache.map || null; }
    if (!map?.floors?.length) { say.textContent = t('offline'); return; }
    const pts = map.points || {}, grid = map.floors[0].grid, S = 26;
    const svg = h('svg', { viewBox: `0 0 ${grid[0].length * S} ${grid.length * S}`, class: 'k-pick-map', dir: 'ltr' });
    const rects = [];
    grid.forEach((row, y) => [...row].forEach((c, x) => {
      const r = h('rect', { x: x * S, y: y * S, width: S, height: S,
        fill: { '#': '#475569', s: '#a16207', L: '#0e7490' }[c] || '#1e293b',
        onclick: () => { origin = { x, y, floor: 0 }; rects.forEach(el => el.removeAttribute('stroke')); r.setAttribute('stroke', '#34d399'); chooseTarget(); } });
      rects.push(r); svg.append(r);
    }));
    Object.entries(pts).forEach(([code, p]) => {
      if (p.floor !== 0) return;
      svg.append(h('text', { x: p.x * S + S / 2, y: p.y * S + S / 2 + 4, 'text-anchor': 'middle',
        fill: '#fde68a', 'font-size': 11, 'font-weight': 700, style: 'pointer-events:none' }, code));
    });
    const chooseTarget = () => {
      const items = cache.sections?.items || [];
      const near = origin ? nearbySections(origin) : [];
      const cellM = map.cell_m || 0.5;
      show(h('h3', {}, '🧭 ' + t('book')),
        origin ? h('p', { class: 'k-walk' }, '📍 ' + t('setHere')) : null,
        h('div', { class: 'k-choices' }, (items.length ? items : Object.keys(pts).map(c => ({ code: c, name: c })))
          .map(s => button(s.name, () => guide(s.code), 'k-theme'))),
        origin ? h('h3', {}, '📍 ' + t('nearby')) : null,
        origin ? h('div', { class: 'k-choices' }, near.map(n => button(`${n.code} · ${Math.round(n.dist * cellM)} m`, () => guide(n.code), 'k-theme'))) : null);
      speak(t('where'));
    };
    show(h('h3', {}, '📍 ' + t('whereAmI')), h('p', {}, t('chooseSpot')), svg,
      h('div', { class: 'k-choices' }, Object.keys(pts).slice(0, 8).map(c => button('📍 ' + c, () => {
        origin = { x: pts[c].x, y: pts[c].y, floor: pts[c].floor }; chooseTarget();
      }, 'k-theme'))));
    speak(t('whereAmI'));
  }
  async function themedRoutes() {
    const items = cache.sections?.items || await api('/api/library/sections').then(d => d.items).catch(() => []);
    const pts = mapPoints();
    const valid = items.filter(s => pts[s.code]);
    if (!valid.length) { say.textContent = t('offline'); return; }
    const name = o => ({ ar: o.ar, fr: o.fr, en: o.en })[lang] || o.fr;
    const groups = [
      { label: { ar: 'جولة في المكتبة', fr: 'Parcours découverte', en: 'Discovery walk' },
        codes: valid.slice(0, 4).map(s => s.code) },
      { label: { ar: 'مسار الأطفال', fr: 'Parcours jeunesse', en: 'Children walk' },
        codes: valid.filter(s => /jeun|enf|child|chd|6-|9-|\d+/i.test(s.name + s.code)).slice(0, 3).map(s => s.code) },
      { label: { ar: 'مسار التاريخ', fr: 'Parcours histoire', en: 'History walk' },
        codes: valid.filter(s => /hist|تاريخ|سعيدة|said|السعيد/i.test(s.name + s.code)).slice(0, 3).map(s => s.code) }
    ].filter(g => g.codes.length >= 2);
    const startRoute = async codes => {
      const steps = []; let from = origin;
      for (const c of codes) {
        const q = `/api/v2/map/route?section=${encodeURIComponent(c)}&accessible=false` +
          (from ? `&x=${from.x}&y=${from.y}&floor=${from.floor}` : '');
        try { const r = await api(q); steps.push(`${c} · ${r.distance_m} m`); from = r.cells[r.cells.length - 1]; }
        catch (e) { steps.push(c); }
      }
      show(h('h3', {}, '🧭 ' + t('themes')), h('p', { class: 'k-steps', dir: 'auto' }, steps.join(' → ')),
        button('🧭 ' + t('guide'), () => guide(codes[0]), 'k-send'));
      speak(steps.join(', '));
    };
    show(h('h3', {}, '🧭 ' + t('themes')), h('div', { class: 'k-choices' },
      groups.map(g => button(name(g.label), () => startRoute(g.codes), 'k-theme'))));
  }
  async function visitUs() {
    const info = cache.info || await api('/api/library/info').catch(() => null);
    if (!info) { say.textContent = t('offline'); return; }
    const q = encodeURIComponent([info.name, info.address].filter(Boolean).join(' '));
    const hasCoords = info.lat && info.lon;
    const gmap = hasCoords ? `https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(info.lat + ',' + info.lon)}`
      : `https://www.google.com/maps/search/?api=1&query=${q}`;
    const osm = hasCoords ? `https://www.openstreetmap.org/?mlat=${encodeURIComponent(info.lat)}&mlon=${encodeURIComponent(info.lon)}#map=17/${encodeURIComponent(info.lat)}/${encodeURIComponent(info.lon)}`
      : `https://www.openstreetmap.org/search?query=${q}`;
    const dist = h('p', { class: 'k-walk', dir: 'auto' });
    const locate = () => {
      if (!hasCoords || !navigator.geolocation) { dist.textContent = t('noCoords'); return; }
      navigator.geolocation.getCurrentPosition(pos => {
        const toRad = d => d * Math.PI / 180;
        const dLat = toRad(+info.lat - pos.coords.latitude), dLon = toRad(+info.lon - pos.coords.longitude);
        const a = Math.sin(dLat / 2) ** 2 + Math.cos(toRad(pos.coords.latitude)) * Math.cos(toRad(+info.lat)) * Math.sin(dLon / 2) ** 2;
        dist.textContent = `📍 ${t('aroundKm')} ${(2 * 6371 * Math.asin(Math.sqrt(a))).toFixed(1)} km`;
        say.textContent = dist.textContent;
      }, () => { dist.textContent = t('noCoords'); }, { enableHighAccuracy: false, timeout: 8000 });
    };
    show(h('h3', {}, '📍 ' + t('visitUs')),
      h('div', { class: 'k-book', dir: 'auto' }, h('strong', {}, localText(info, 'name')), h('small', {}, localText(info, 'address')),
        h('small', {}, localText(info, 'opening_hours')),
        info.phone ? h('small', { dir: 'ltr' }, '☎ ' + info.phone) : null),
      h('div', { class: 'k-book-actions' },
        h('a', { href: gmap, target: '_blank', rel: 'noopener', class: 'k-linkbtn' }, '🗺️ Google Maps'),
        h('a', { href: osm, target: '_blank', rel: 'noopener', class: 'k-linkbtn' }, '🗺️ OpenStreetMap'),
        button('📍 ' + t('myDistance'), locate, 'k-theme')), dist);
  }
  function drawMap(box, robot) {
    if (!map) return;
    const floor = map.floors.find(f => f.id === robot.position.floor) || map.floors[0], S = 24, g = floor.grid;
    const el = (tag, a) => { const n = document.createElementNS(svgNS, tag); for (const [k, v] of Object.entries(a)) n.setAttribute(k, v); return n; };
    const svg = el('svg', { viewBox: `0 0 ${g[0].length * S} ${g.length * S}` });
    g.forEach((row, y) => [...row].forEach((c, x) => svg.append(el('rect', { x: x * S, y: y * S, width: S, height: S, stroke: '#0f172a', fill: { '#': '#475569', s: '#a16207', L: '#0e7490' }[c] || '#1e293b' }))));
    const points = [robot.position, ...robot.route].filter(c => c.floor === floor.id).map(c => `${c.x * S + 12},${c.y * S + 12}`).join(' ');
    svg.append(el('polyline', { points, fill: 'none', stroke: '#22c55e', 'stroke-width': 5, 'stroke-dasharray': '8 5' }));
    for (const [code, p] of Object.entries(map.points)) if (p.floor === floor.id) {
      const label = el('text', { x: p.x * S + 12, y: p.y * S + 16, 'text-anchor': 'middle', fill: '#fde68a', 'font-size': 13, 'font-weight': 800 });
      label.textContent = code; svg.append(label);
    }
    svg.append(el('circle', { cx: robot.position.x * S + 12, cy: robot.position.y * S + 12, r: 10, fill: '#67e8f9', stroke: '#fff', 'stroke-width': 3 }));
    box.replaceChildren(svg);
  }
  function routePanel(target) {
    followRoute = true;
    show(h('h3', {}, `🗺️ ${target || ''} · ${t('sim')}`), h('div', { id: 'kMap' }));
  }
  function routeSteps(cells) {
    const out = [];
    for (let i = 1; i < cells.length; i++) {
      const a = cells[i - 1], b = cells[i];
      if (b.floor !== a.floor) { out.push(`↕ ${t('floorWord')} ${b.floor + 1}`); continue; }
      const arrow = b.x > a.x ? '→' : b.x < a.x ? '←' : b.y > a.y ? '↓' : '↑';
      const last = out[out.length - 1];
      if (last && last.arrow === arrow) last.n++;
      else out.push({ arrow, n: 1 });
    }
    return out.map(s => `${s.arrow} ${s.n}`);
  }
  // Fixed robot: show the way from the desk to the shelf, floor by floor. Nothing moves.
  async function showWay(code, accessible, from = origin) {
    try {
      const rkey = `${code}:${accessible}:${from ? `${from.x},${from.y},${from.floor}` : 'home'}`;
      const params = `/api/v2/map/route?section=${encodeURIComponent(code)}&accessible=${accessible}` +
        (from ? `&x=${from.x}&y=${from.y}&floor=${from.floor}` : '');
      if (window.slr1Net.offline) {
        map = cache.map || null;
        const route = cache.routes?.[rkey];
        if (!map) { say.textContent = t('offline'); return; }
        if (!route) {
          const box = h('div', {});
          drawMap(box, { position: from || map.home, route: [map.points?.[code] || map.home] });
          show(h('h3', {}, `🗺️ ${code}`), h('p', {}, '🔵 ' + t('here')), box); speak(code); return;
        }
        return showRoute(route);
      }
      map = await api('/api/v2/map');
      const route = await api(params);
      cache.routes = cache.routes || {}; cache.routes[rkey] = route; saveCache();
      offline = false;
      return showRoute(route);
    } catch (e) { say.textContent = e.message; }
  }
  function showRoute(route) {
      const floorsUsed = [...new Set(route.cells.map(c => c.floor))];
      const boxes = floorsUsed.map(id => {
        const cells = route.cells.filter(c => c.floor === id), box = h('div', {});
        drawMap(box, { position: cells[0], route: cells.slice(1) });
        return h('div', {}, floorsUsed.length > 1 ? h('h3', { dir: 'auto' }, map.floors.find(f => f.id === id).name) : null, box);
      });
      show(h('h3', {}, `🗺️ ${route.target} · ${route.distance_m} m`), h('p', {}, '🔵 ' + t('here')),
        h('p', { class: 'k-walk' }, `🚶 ${t('walk')} ${Math.max(5, Math.round(route.distance_m / 0.8 / 5) * 5)} ${t('sec')}`),
        h('p', { class: 'k-steps', dir: 'ltr' }, `${t('steps')} : ${routeSteps(route.cells).join(' · ')}`),
        route.demo_map ? h('p', {}, '⚠️ ' + t('demo')) : null, ...boxes);
      speak(t('here'));
  }
  window.addEventListener('slr1:route', e => { if (open) showWay(e.detail, false); });
  window.addEventListener('slr1:scan', e => {
    if (!open) return;
    const code = e.detail && String(e.detail).trim();
    if (code && code.replace(/\D/g, '').length >= 8) scanned(code);
    else vision();
  });
  async function guide(code) {
    const accessible = !!$('#kAcc')?.checked;
    if (fixed) return showWay(code, accessible);
    const r = await ask({ text: code, agent: 'navigation', params: { section: code, robot: true, accessible } });
    if (!r) return;
    const robot = r.data.robot;
    if (!robot || robot.accepted === false) return speak(estop ? t('stopped') : (r.reply || robot?.reason));
    moving = robot.moving; routePanel(code); speak(moving ? t('moving') : t('arrived')); poll();
  }
  async function quiz() {
    try {
      const d = await api(`/api/v2/kids/quiz?age=9-11&lang=${lang}`), q = d.items[0];
      const why = h('p', {});
      const row = h('div', {}, q.choices.map((c, i) => button(c, e => {
        if (row.dataset.done) return;
        row.dataset.done = 1;
        const ok = i === q.answer_index;
        e.currentTarget.style.background = ok ? '#16a34a' : '#dc2626';
        row.children[q.answer_index].style.background = '#16a34a';
        why.textContent = (ok ? '⭐ ' : '💡 ') + q.explanation; speak(q.explanation);
      })));
      show(h('h3', { dir: 'auto' }, q.question), row, why, button(t('again'), quiz));
      speak(q.question);
    } catch (e) { offline = true; say.textContent = t('offline'); state(); }
  }
  function librarian() {
    show(h('h3', {}, t('confirm')), button(t('yes'), async () => {
      const r = await ask({ text: 'robot screen', agent: 'reader_services', params: { reason: 'Demande depuis l’écran du robot' } });
      if (r) { home(); speak(r.reply); }
    }), button(t('no'), home));
    speak(t('confirm'));
  }
  async function emergency() {
    try {
      if (estop) await api('/api/v2/sim/estop_reset', { method: 'POST' });
      else await api('/api/v2/robot/estop', { method: 'POST' });
      offline = false;
    } catch (e) { offline = true; say.textContent = t('offline'); }
    await poll();
    if (estop) speak(t('stopped')); else home();
  }
  const talk = () => {
    deafen(); window.speechSynthesis?.cancel(); speaking = false; touch();
    if (window.slr1Net.offline || window.slr1Mode?.local)
      return info().then(() => { say.textContent = window.slr1Mode?.local && window.slr1Mode.stt ? '' : t('typeit'); $('#kAsk')?.focus(); if (!(window.slr1Mode?.local && window.slr1Mode.stt)) speak(t('typeit')); });
    $('#controlBtn').click();                                   // Gemini Live: needs Internet
  };

  async function loadMode() {
    try {
      const d = await window.slr1Mode.sync();
      if (d) { fixed = window.slr1Fixed = !!d.robot_fixed; offline = false; }
      else offline = true;
    } catch (e) { offline = true; }
    root.classList.toggle('k-fixed', fixed);
    if (fixed) { moving = false; estop = false; }
  }
  loadMode();
  async function poll() {
    if (fixed) return state();                               // no battery, no motion: nothing to follow
    try {
      const r = await api('/api/v2/sim/status');
      offline = false;
      const wasMoving = moving, wasStopped = estop;
      moving = r.moving; estop = r.emergency_stop;
      batteryPill.textContent = `🔋 ${r.battery_percent}% (${t('sim')})`;
      // A voice request ("take me to…") starts the simulator without touching the screen.
      if (moving && !followRoute) { map = map || await api('/api/v2/map'); routePanel(r.target); }
      if (followRoute && $('#kMap')) { map = map || await api('/api/v2/map'); drawMap($('#kMap'), r); }
      if (wasMoving && !moving && r.state === 'arrived') speak(t('arrived'));
      if (wasStopped !== estop) controls();
    } catch (e) { offline = true; }
    state();
  }
  function controls() {
    const key = (icon, label, fn, cls, id) => h('button', { type: 'button', class: cls, id, onclick: () => { touch(); fn(); } }, h('span', {}, icon), label);
    const voiceKey = window.slr1Net.offline || (window.slr1Mode?.local && !window.slr1Mode.stt) ? ['⌨️', t('write')] : ['🎙️', t('talk')];
    bottom.replaceChildren(key(voiceKey[0], voiceKey[1], talk, 'k-mic', 'kMic'), key('📚', t('book'), findBook, '', 'kBook'), key('🧭', t('guide'), chooseSection, '', 'kGuide'),
      key('🧠', t('quiz'), quiz, '', 'kQuiz'), key('🙋', t('help'), librarian, '', 'kHelp'), key('📣', t('news'), news, '', 'kNews'), key('ℹ️', t('info'), info, '', 'kInfo'), fixed ? '' : key('🛑', estop ? t('release') : t('stop'), emergency, 'k-stop', 'kStop'));
  }
  const drawer = h('div', { class: 'k-drawer', hidden: 'hidden' });
  function settings() {
    const toggle = (label, key, cls) => { const b = button(label, () => { flip(key); b.setAttribute('aria-pressed', String(flag(key))); }, cls); b.setAttribute('aria-pressed', String(flag(key))); return b; };
    drawer.replaceChildren(button('📍 ' + t('whereAmI'), () => { drawer.hidden = true; whereAmI(); }, 'k-scan-open'),
      button('🧭 ' + t('themes'), () => { drawer.hidden = true; themedRoutes(); }, 'k-assistedb'),
      button('📍 ' + t('visitUs'), () => { drawer.hidden = true; visitUs(); }, 'k-scan-open'),
      button('📖 ' + t('story'), () => { drawer.hidden = true; storyteller(); }, 'k-assistedb'),
      button('📚 ' + t('bookWall'), () => { drawer.hidden = true; bookWall(); }, 'k-scan-open'),
      button('ℹ️ ' + t('info'), () => { drawer.hidden = true; info(); }, ''),
      button('📷 ' + t('scan'), () => { drawer.hidden = true; vision(); }, 'k-scan-open'),
      button('🔊', testSound, 'k-sound'),
      button(window.slr1Fx?.muted ? '🔕' : '🔔', e => {          // silence the clicks in the reading room
        const off = window.slr1Fx?.toggle();
        e.currentTarget.textContent = off ? '🔕' : '🔔';
        if (!off) window.slr1Fx.play();
      }, 'k-mute'),
      toggle('🔇 ' + t('silent'), 'slr1_silent', 'k-silentb'), toggle('A+ ' + t('big'), 'slr1_big', 'k-bigb'),
      toggle('◐ ' + t('contrast'), 'slr1_contrast', 'k-contrastb'), toggle('🛠 ' + t('diagb'), 'slr1_diag', 'k-diagb'),
      button('🧒 ' + t('youth'), () => { drawer.hidden = true; youth(); }, 'k-youthb'),
      button('📖 ' + t('assisted'), () => { drawer.hidden = true; assisted(); }, 'k-assistedb'),
      button('🎬 Vidéo', () => { drawer.hidden = true; stop(); document.querySelector('[data-tab="video"]')?.click(); }, 'k-tour'),
      button('▶ ' + t('tour'), () => { drawer.hidden = true; tour(); }, 'k-tour'));
  }
  // Guided tour for visitors and open days; any touch ends it and leaves a clean welcome screen.
  let touring = null;
  function endTour() { if (touring === null) return; clearTimeout(touring); touring = null; root.classList.remove('k-touring'); home(); }
  function tour() {
    endTour();
    const steps = [home, chooseSection, pick, news, info];
    let n = 0;
    root.classList.add('k-touring');
    const next = () => { if (!open || n >= steps.length) return endTour(); steps[n++](); touring = setTimeout(next, 7000); };
    next();
  }
  root.addEventListener('pointerdown', () => endTour(), true);
  function header() {
    let hold = null;
    const brand = h('span', { class: 'k-brand', title: 'Maintenir 2 s : visite guidée' }, 'OUANZAR · SL-R1');
    brand.addEventListener('pointerdown', () => { hold = setTimeout(tour, 2000); });
    for (const e of ['pointerup', 'pointerleave', 'pointercancel']) brand.addEventListener(e, () => clearTimeout(hold));
    const exit = button('🏠 Console', stop, 'k-exit');
    exit.title = exit.ariaLabel = 'العودة إلى القائمة · Retour à la console';
    const net = button('', () => window.slr1Net.toggle(), 'k-net');
    const cut = window.slr1Net.offline;
    net.textContent = cut ? '📴 ' + t('local') : '🌐';
    net.title = net.ariaLabel = 'وضع بدون إنترنت · Mode hors ligne';
    net.setAttribute('aria-pressed', String(cut));
    const gear = button('⚙️', () => { drawer.hidden = !drawer.hidden; }, 'k-gear');
    gear.title = gear.ariaLabel = t('settings');
    settings();
    const full = button(document.fullscreenElement ? '🗗' : '⛶', () => document.fullscreenElement
      ? document.exitFullscreen() : root.requestFullscreen?.().catch(() => {}), 'k-full');
    full.title = full.ariaLabel = 'ملء الشاشة · Plein écran';
    full.setAttribute('aria-pressed', String(!!document.fullscreenElement));
    // Fixed places whatever the language: who and where | what the robot is doing | language and way out.
    top.replaceChildren(h('div', { class: 'k-zone k-id' }, brand), h('div', { class: 'k-zone k-status' }, privacyPill, statusPill, batteryPill, net),
      h('div', { class: 'k-zone k-nav' }, h('span', { class: 'k-langs' }, ['ar', 'fr', 'en'].map(c => button({ ar: 'ع', fr: 'FR', en: 'EN' }[c], () => setLang(c), 'k-lang-' + c))), full, gear, exit), drawer);
  }
  document.addEventListener('fullscreenchange', () => {
    const b = top.querySelector('.k-full');
    if (b) { b.textContent = document.fullscreenElement ? '🗗' : '⛶'; b.setAttribute('aria-pressed', String(!!document.fullscreenElement)); }
  });
  addEventListener('slr1net', () => {
    if (window.slr1Net.offline) { deafen(); if (voice() !== 'IDLE') $('#controlBtn').click(); }   // close any cloud voice session
    else cacheCatalogue();
    if (open) { header(); controls(); home(); refreshStatus(); }
  });
  addEventListener('slr1mode', () => {
    if (window.slr1Mode?.local) { deafen(); if (voice() !== 'IDLE') $('#controlBtn').click(); }
    if (open) { header(); controls(); home(); refreshStatus(); }
  });
  function setLang(c) { lang = c; stopStory(); window.slr1Lang.set(c); root.dir = c === 'ar' ? 'rtl' : 'ltr'; header(); controls(); ratingRow(); homeTiles(); home(); }

  async function start() {
    if (open) return;
    document.querySelector('[data-tab="assistant"]').click();       // releases chat mic and vision camera
    open = true; look(); root.classList.add('open'); document.body.style.overflow = 'hidden'; setLang(window.slr1Lang.get()); loadNotes(); lastTouch = performance.now();
    history.replaceState(null, '', '#robot');
    loadCache(); cacheCatalogue();
    loadMode().then(() => { controls(); poll(); refreshStatus(); }); poller = setInterval(poll, 700);
    try { wake = await navigator.wakeLock?.request('screen'); } catch (e) { /* screen may sleep */ }
  }
  function stop() {
    endTour(); drawer.hidden = true;
    deafen(); camOff(); stopStory(); open = false; followRoute = false; document.body.style.overflow = ''; root.classList.remove('open', 'has-panel');
    clearInterval(poller); clearTimeout(idleTimer); window.speechSynthesis?.cancel(); wake?.release(); wake = null;
    history.replaceState(null, '', location.pathname);
    if (document.fullscreenElement) document.exitFullscreen();
  }
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && open) stop(); });

  // Mirror what the Gemini voice session does onto the robot screen.
  new MutationObserver(() => { if (open) state(); }).observe($('#statusText'), { childList: true, characterData: true, subtree: true });
  new MutationObserver(() => {
    const last = [...document.querySelectorAll('#transcriptionContainer .transcription-bubble')].pop();
    if (open && last) { say.textContent = last.textContent; touch(); }
  }).observe($('#transcriptionContainer'), { childList: true });
  new MutationObserver(() => {
    if (!open || voice() === 'IDLE') return;
    const rows = [...document.querySelectorAll('#catalogResults .book-row')].slice(0, 5);
    if (rows.length) { followRoute = false; show(...rows.map(r => bookCard(r.querySelector('strong').textContent, [...r.querySelectorAll('small')].map(s => s.textContent).join(' · ')))); }
  }).observe($('#catalogResults'), { childList: true });

  const VIEWS = { home, find: findBook, pick, wall: bookWall, about: biography, story: storyteller,
    quiz, news, info, map: themedRoutes, settings, youth, visit: visitUs, tour, whereami: whereAmI,
    themes: themedRoutes, librarian, diagnostic, testsound: testSound, wish: wishForm };
  window.slr1Kiosk = {
    views: Object.keys(VIEWS).concat(['enrol', 'assisted']),
    open: start,
    close: stop,
    async show(view, arg = '') {
      if (!open) return false;
      const key = String(view || '').toLowerCase();
      touch();
      if (key === 'enrol') {
        const list = await api('/api/v2/activities').then(d => d.items || []).catch(() => []);
        const q = String(arg || '').toLowerCase();
        const a = list.find(x => JSON.stringify(x).toLowerCase().includes(q)) || list.find(x => x.places_left);
        if (!a) return false;
        enrolForm(a);
        return true;
      }
      if (key === 'assisted') {
        assisted(String(arg || '').toLowerCase() === 'return' ? 'return' : 'lend');
        return true;
      }
      const fn = VIEWS[key];
      if (!fn) return false;
      await fn();
      return true;
    }
  };
  if (location.hash === '#robot') start();
})();
