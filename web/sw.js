/* Senza rete si vedono gli ultimi orari letti. Con la rete vince sempre la versione più nuova. */
const CASSETTO = "cinedove-1";
const SUBITO = ["./", "ponte.js", "casa.js", "programma.json", "tmdb.svg", "scena/casa.jpg", "scena/chiara.jpg", "scena/buia.jpg", "scena/insegna.png", "scena/ritratti.png"];
self.addEventListener("install", e => {   // già alla prima visita, così la seconda può essere senza rete
  self.skipWaiting();
  e.waitUntil(caches.open(CASSETTO).then(c => Promise.allSettled(SUBITO.map(f => c.add(f)))));
});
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
