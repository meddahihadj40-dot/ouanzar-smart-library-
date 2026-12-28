const CACHE = 'ouanzar-slr1-v4';
const ASSETS = ['./', './index.html', './app.css', './kiosk.css', './zellige.css', './zellige.png',
  './app.js', './extra.js', './community.js', './fx.js', './about.js', './kiosk.js', './enrich.js',
  './manifest.json', './icons/icon-192.png', './icons/icon-512.png'];
const API_CACHE = 'ouanzar-api-v1';

self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(ASSETS)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(
    keys.filter(k => k !== CACHE && k !== API_CACHE).map(k => caches.delete(k))
  )).then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;

  if (url.pathname.startsWith('/api/')) {
    const cacheable = url.pathname === '/api/books/search' || url.pathname === '/api/v2/heritage'
      || url.pathname === '/api/library/sections' || url.pathname === '/api/library/info'
      || /^\/api\/v2\/heritage\/\d+\/image$/.test(url.pathname);
    if (!cacheable) return;
    e.respondWith(fetch(req).then(r => {
      if (r.ok) { const copy = r.clone(); caches.open(API_CACHE).then(c => c.put(req, copy)); }
      return r;
    }).catch(async () => {
      const hit = await caches.match(req);
      if (hit) return hit;
      if (url.pathname === '/api/books/search')
        return new Response(JSON.stringify({ count: 0, items: [], offline: true }), { headers: { 'Content-Type': 'application/json' } });
      if (url.pathname === '/api/v2/heritage')
        return new Response(JSON.stringify({ items: [], offline: true }), { headers: { 'Content-Type': 'application/json' } });
      return new Response('Offline', { status: 503 });
    }));
    return;
  }

  e.respondWith(fetch(req).then(r => {
    const copy = r.clone();
    caches.open(CACHE).then(c => c.put(req, copy));
    return r;
  }).catch(() => caches.match(req).then(r => r || caches.match('./index.html'))));
});
