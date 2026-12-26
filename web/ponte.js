/* Versione web: non c'è un server, quindi le richieste dell'app trovano risposta in programma.json */
(() => {
  const vera = window.fetch.bind(window), pronta = o => new Response(JSON.stringify(o), { headers: { "Content-Type": "application/json" } });
  const VECCHIO = 3 * 3600;   // GitHub può saltare un giro: si avvisa solo dopo tre ore
  window.fetch = async (u, o) => {
    if (typeof u !== "string" || !u.startsWith("/api/")) return vera(u, o);
    if (u === "/api/programma") {
      const r = await vera("programma.json", { cache: "no-cache" });
      if (!r.ok) throw new Error("programma.json " + r.status);
      const d = await r.json();
      for (const c of Object.values(d.cinema)) c.vecchio = !c.letto || Date.now() / 1000 - c.letto > VECCHIO;
      return pronta(d);
    }
    return pronta(u === "/api/aggiorna" ? { avviato: true } : {});
  };
  if ("serviceWorker" in navigator && isSecureContext) navigator.serviceWorker.register("sw.js").catch(() => {});
})();
