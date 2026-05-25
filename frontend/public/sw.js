/**
 * Service Worker — RAG Document Q&A Chatbot PWA
 *
 * Strategy:
 *   - App Shell (HTML, JS, CSS): Cache-First with network fallback
 *   - API requests: Network-First with short-lived cache for read endpoints
 *   - Font/icon assets: Cache-First (immutable, long TTL)
 *   - Offline fallback: Returns cached shell or a custom offline page
 */

const CACHE_VERSION = 'v1';
const SHELL_CACHE   = `rag-shell-${CACHE_VERSION}`;
const API_CACHE     = `rag-api-${CACHE_VERSION}`;
const ASSET_CACHE   = `rag-assets-${CACHE_VERSION}`;

// Resources to pre-cache on install (the "app shell")
const SHELL_URLS = [
  '/',
  '/index.html',
  '/manifest.json',
];

// ─── Install ────────────────────────────────────────────────────────────────
self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(SHELL_CACHE)
      .then((cache) => cache.addAll(SHELL_URLS))
      .then(() => self.skipWaiting())
  );
});

// ─── Activate ───────────────────────────────────────────────────────────────
self.addEventListener('activate', (event) => {
  const validCaches = [SHELL_CACHE, API_CACHE, ASSET_CACHE];
  event.waitUntil(
    caches.keys()
      .then((keys) =>
        Promise.all(
          keys
            .filter((key) => !validCaches.includes(key))
            .map((key) => caches.delete(key))
        )
      )
      .then(() => self.clients.claim())
  );
});

// ─── Fetch ──────────────────────────────────────────────────────────────────
self.addEventListener('fetch', (event) => {
  const { request } = event;
  const url = new URL(request.url);

  // Skip non-GET, browser extensions, and chrome-extension schemes
  if (request.method !== 'GET' || !url.protocol.startsWith('http')) return;

  // ── API requests: Network-First ──────────────────────────────────────────
  if (url.pathname.startsWith('/api/')) {
    event.respondWith(networkFirst(request, API_CACHE, 10_000));
    return;
  }

  // ── Font / CDN assets: Cache-First ───────────────────────────────────────
  if (
    url.hostname.includes('fonts.googleapis.com') ||
    url.hostname.includes('fonts.gstatic.com')
  ) {
    event.respondWith(cacheFirst(request, ASSET_CACHE));
    return;
  }

  // ── Hashed JS/CSS bundles: Cache-First (immutable) ───────────────────────
  if (/\.(js|css|woff2?|png|svg|ico)(\?.*)?$/.test(url.pathname)) {
    event.respondWith(cacheFirst(request, SHELL_CACHE));
    return;
  }

  // ── App Shell (HTML routes): Stale-While-Revalidate ─────────────────────
  event.respondWith(staleWhileRevalidate(request, SHELL_CACHE));
});

// ─── Caching strategies ──────────────────────────────────────────────────────

async function cacheFirst(request, cacheName) {
  const cached = await caches.match(request);
  if (cached) return cached;
  try {
    const networkResp = await fetch(request);
    if (networkResp.ok) {
      const cache = await caches.open(cacheName);
      cache.put(request, networkResp.clone());
    }
    return networkResp;
  } catch {
    return offlineFallback(request);
  }
}

async function networkFirst(request, cacheName, timeoutMs) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const networkResp = await fetch(request, { signal: controller.signal });
    clearTimeout(timeout);
    if (networkResp.ok) {
      const cache = await caches.open(cacheName);
      cache.put(request, networkResp.clone());
    }
    return networkResp;
  } catch {
    clearTimeout(timeout);
    const cached = await caches.match(request);
    return cached || offlineFallback(request);
  }
}

async function staleWhileRevalidate(request, cacheName) {
  const cache   = await caches.open(cacheName);
  const cached  = await cache.match(request);
  const fetchPromise = fetch(request).then((resp) => {
    if (resp.ok) cache.put(request, resp.clone());
    return resp;
  }).catch(() => null);
  return cached || (await fetchPromise) || offlineFallback(request);
}

function offlineFallback(request) {
  const url = new URL(request.url);
  // For navigation requests return cached index.html (SPA offline mode)
  if (request.mode === 'navigate') {
    return caches.match('/index.html');
  }
  // For API requests return a JSON offline error
  if (url.pathname.startsWith('/api/')) {
    return new Response(
      JSON.stringify({ detail: 'You are offline. Please check your connection.' }),
      { status: 503, headers: { 'Content-Type': 'application/json' } }
    );
  }
  return new Response('Offline', { status: 503 });
}

// ─── Push Notifications ──────────────────────────────────────────────────────
self.addEventListener('push', (event) => {
  if (!event.data) return;
  const data = event.data.json();
  event.waitUntil(
    self.registration.showNotification(data.title || 'DocuChat', {
      body: data.body || '',
      icon: '/icons/icon-192x192.png',
      badge: '/icons/icon-72x72.png',
      data: { url: data.url || '/' },
    })
  );
});

self.addEventListener('notificationclick', (event) => {
  event.notification.close();
  event.waitUntil(
    clients.openWindow(event.notification.data?.url || '/')
  );
});
