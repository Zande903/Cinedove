/* Senza rete si vedono gli ultimi orari letti. Con la rete vince sempre la versione più nuova. */
const CASSETTO = "cinedove-1";
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("activate", e => e.waitUntil(clients.claim()));
self.addEventListener("fetch", e => {
  if (e.request.method !== "GET" || new URL(e.request.url).origin !== location.origin) return;
  e.respondWith((async () => {
    const c = await caches.open(CASSETTO);
    try {
      const r = await fetch(e.request);
      if (r.ok) e.waitUntil(c.put(e.request, r.clone()));
      return r;
    } catch (x) {
      const r = await c.match(e.request, { ignoreSearch: true });
      if (r) return r;
      throw x;
    }
  })());
});
