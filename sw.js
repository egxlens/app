// EGX Lens PWA service worker (v2.4) - offline app shell + last-data fallback.
// App shell is precached; data API responses are cached network-first so the
// app opens offline with the last fetched prices.
const VERSION = 'egxlens-pwa-v335'; // bump every release so installed PWAs pick up the new shell on next load
const SHELL = 'shell-' + VERSION;
const DATA = 'data-' + VERSION;
const PRECACHE = ['app.03ce71fac5.js', './', 'index.html', 'manifest.webmanifest', 'icon-192.png', 'icon-512.png', 'apple-touch-icon.png', 'icon-maskable-512.png'];
const DATA_HOSTS = ['r.jina.ai', 'query1.finance.yahoo.com', 'query2.finance.yahoo.com', 'fonts.googleapis.com', 'fonts.gstatic.com'];

self.addEventListener('install', (e) => {
  // cache:'reload' bypasses the browser HTTP cache (GitHub Pages serves index.html
  // with max-age=600; a plain addAll can precache a stale shell for 10 minutes).
  e.waitUntil(
    caches
      .open(SHELL)
      .then((c) => c.addAll(PRECACHE.map((u) => new Request(u, { cache: 'reload' }))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== SHELL && k !== DATA).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);

  // The download page + APK zip must always come fresh from the network:
  // a cached zip would hand buyers a stale APK after an update.
  if (url.pathname.indexOf('/dl/') !== -1) return;

  // v4.1: studio-voice clips for the daily picks' narration. The manifest is
  // network-first (fresh key map), clips cache-first (same filename per day,
  // so the cache stays small and replay works offline).
  if (url.origin === self.location.origin && url.pathname.indexOf('/audio/') !== -1) {
    if (url.pathname.indexOf('voice.json') !== -1) {
      e.respondWith(
        fetch(req).then((res) => {
          if (res && res.ok) { const copy = res.clone(); caches.open(DATA).then((c) => c.put(req, copy)).catch(() => {}); }
          return res;
        }).catch(() => caches.match(req).then((hit) => hit || Response.error()))
      );
    } else {
      e.respondWith(
        caches.match(req).then((hit) => hit || fetch(req).then((res) => {
          if (res && res.ok) { const copy = res.clone(); caches.open(DATA).then((c) => c.put(req, copy)).catch(() => {}); }
          return res;
        }))
      );
    }
    return;
  }

  if (DATA_HOSTS.indexOf(url.host) !== -1) {
    // Data/fonts: network first, fall back to last cached copy when offline.
    e.respondWith(
      fetch(req).then((res) => {
        if (res && (res.ok || res.type === 'opaque')) {
          const copy = res.clone();
          caches.open(DATA).then((c) => c.put(req, copy)).catch(() => {});
        }
        return res;
      }).catch(() => caches.match(req).then((hit) => hit || Response.error()))
    );
    return;
  }

  if (url.origin === self.location.origin) {
    // v3.8: navigations go NETWORK-first so an installed PWA always opens the newest
    // bundle when online (cache-first used to show the old shell for one extra load);
    // offline falls back to the cached shell.
    if (req.mode === 'navigate') {
      e.respondWith(
        fetch(new Request(req.url, { cache: 'reload' })).then((res) => {
          if (res && res.ok) {
            const copy = res.clone();
            caches.open(SHELL).then((c) => c.put('index.html', copy)).catch(() => {});
          }
          return res;
        }).catch(() => caches.match('index.html').then((hit) => hit || Response.error()))
      );
      return;
    }
    // v4.6.86: drop/snap and the other daily files were falling into the cache-first branch below (ignoreSearch hid the ?t= buster), so a phone kept an old copy. They are network first now.
    // v4.6.18: small live JSON (subscriber count, hits log) is network first, so a new number shows on the next open instead of one visit later.
    if (/\/(subs|hits|sharia|notices|offer|drop|snap|learn|flags|movers_today|patterns|version)\.json$/.test(url.pathname)) {
      e.respondWith(
        fetch(req, { cache: 'no-store' }).then((res) => {
          if (res && res.ok) { const copy = res.clone(); caches.open(SHELL).then((c) => c.put(req, copy)).catch(() => {}); }
          return res;
        }).catch(() => caches.match(req, { ignoreSearch: true }).then((hit) => hit || Response.error()))
      );
      return;
    }
    // Static subresources: cache first, refresh in background.
    e.respondWith(
      caches.match(req, { ignoreSearch: true }).then((hit) => {
        const refreshing = fetch(req.mode === 'navigate' ? new Request(req.url, { cache: 'reload' }) : req).then((res) => {
          if (res && res.ok) {
            const copy = res.clone();
            caches.open(SHELL).then((c) => c.put(req, copy)).catch(() => {});
          }
          return res;
        }).catch(() => hit || (req.mode === 'navigate' ? caches.match('index.html') : Response.error()));
        return hit || refreshing;
      })
    );
  }
});
