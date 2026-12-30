#!/usr/bin/env python3
"""Cinedove: server locale che rilegge i siti dei cinema ogni ora.

Uso:  python3 app.py            poi apri http://localhost:8765
      python3 app.py --apri     apre anche il browser
"""

import json
import os
import re
import statistics
import sys
import threading
import time
import unicodedata
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import categorie
import cinema
import immagini
import prezzi
import tmdb

QUI = os.path.dirname(os.path.abspath(__file__))
DATI = os.environ.get("CINEMA_DATI") or os.path.join(QUI, "dati")   # su Android decide l'app
ARCHIVIO = os.path.join(DATI, "programma.json")
LOGO_TMDB = os.path.join(QUI, "tmdb.svg")
PORTA = int(os.environ.get("PORT", 8765))
SCENA = ("casa.jpg", "buia.jpg", "chiara.jpg", "insegna.png", "ritratti.png")   # le immagini del teatro, nella cartella `scena`

OGNI = 3600               # secondi tra due letture complete
RIPROVA = 300             # se un sito non risponde si riprova dopo 5 minuti, solo quello
MANUALE_MIN = 120         # attesa minima tra due "Aggiorna ora"
POSTI_ENTRO = 48 * 3600   # ogni ora si leggono i posti degli spettacoli delle prossime 48 ore
POSTI_FRESCHI = 60        # un controllo singolo non si ripete prima di un minuto

blocco = threading.Lock()         # protegge `stato`
lettura_in_corso = threading.Lock()
contorno_in_corso = threading.Lock()
un_salvataggio = threading.Lock()
versione_nuova = lambda: None      # su Android: avviso se è uscita una versione più recente dell'app
versione = ""                        # nelle app per telefono: quella installata, scritta in fondo alla pagina
in_pausa = threading.Event()      # su Android: app non in primo piano, niente letture
stato = {"cinema": {}, "tentativo": 0}   # cinema -> {"letto", "errore", "spettacoli"}
provato = {}                      # cinema -> ultimo tentativo, solo in memoria: alla riapertura si riprova subito
sveglia = threading.Event()       # su Android: l'app è tornata in primo piano


# ---------------------------------------------------------------- lettura dei siti

def _leggi_cinema(nome):
    lettore = cinema.LETTORI[nome]
    vecchio = stato["cinema"].get(nome, {})
    try:
        nuovi = lettore()
        if not nuovi:
            raise RuntimeError("il sito non ha restituito spettacoli")
    except Exception as e:
        print(f"[{time.strftime('%H:%M')}] {nome}: {type(e).__name__}: {e}", flush=True)
        # Meglio dati vecchi e dichiarati tali che nessun dato.
        with blocco:
            stato["cinema"][nome] = {**vecchio, "errore": True}
        return

    prima = {s["id"]: s for s in vecchio.get("spettacoli", [])}
    for s in nuovi:
        v = prima.get(s["id"])
        if v and v.get("posti_ora"):
            for k in ("posti", "totale", "stato", "posti_ora"):
                s[k] = v[k]

    adesso = time.time()
    # Gli orari si vedono subito; i posti arrivano man mano.
    with blocco:
        stato["cinema"][nome] = {"letto": int(adesso), "errore": False, "spettacoli": nuovi}
    threading.Thread(target=_leggi_tmdb, daemon=True).start()      # senza aspettare i cinema più lenti


# Pausa in secondi tra una lettura dei posti e l'altra: 18tickets ferma chi va più veloce.
GRUPPI_POSTI = [(("portoastra",), 0.3), (("lux",), 1), (("multiastra",), 4)]
giro_posti = 0
giorno_chiesto = ("", 0)      # giorno di cui qualcuno sta guardando i posti, e quando l'ha chiesto


def _leggi_tutti_i_posti(freschi=None):
    """Dopo gli orari, rilegge con calma i posti: prima il giorno richiesto, poi gli spettacoli più vicini."""
    global giro_posti
    freschi = POSTI_FRESCHI if freschi is None else freschi
    giro_posti += 1
    questo = giro_posti

    def gruppo(voce):
        nomi, pausa = voce
        adesso = time.time()
        giorno = giorno_chiesto[0] if adesso - giorno_chiesto[1] < 900 else ""
        with blocco:
            vicini = [s for n in nomi for s in stato["cinema"].get(n, {}).get("spettacoli", [])
                      if adesso - 600 < s["inizio"] / 1000 and s["acquisto"] == "online"
                      and (s["inizio"] / 1000 < adesso + POSTI_ENTRO or s["giorno"] == giorno)]
        for s in sorted(vicini, key=lambda s: (s["giorno"] != giorno, s["inizio"])):
            while in_pausa.is_set() and questo == giro_posti:
                time.sleep(2)
            if questo != giro_posti:
                return   # è partito un giro più recente
            if not s["posti_ora"] or time.time() - s["posti_ora"] > freschi:
                _leggi_posti(s)
                time.sleep(pausa)

    with ThreadPoolExecutor(len(GRUPPI_POSTI)) as p:
        list(p.map(gruppo, GRUPPI_POSTI))
    if questo == giro_posti:
        _salva()


def leggi_giorno(giorno):
    """Qualcuno cerca N posti in un giorno lontano: si leggono i posti che mancano."""
    global giorno_chiesto
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", giorno):
        return False
    if giorno_chiesto[0] == giorno and time.time() - giorno_chiesto[1] < 600:
        return True
    giorno_chiesto = (giorno, time.time())
    threading.Thread(target=_leggi_tutti_i_posti, args=(3000,), daemon=True).start()
    return True


def _leggi_contorno():
    """Prezzi di listino, generi e distributori: una volta al giorno."""
    if not contorno_in_corso.acquire(blocking=False):
        return
    try:
        prezzi.leggi_listini()
        categorie.cerca_mancanti([
            (f["chiavi"], f["regia"]) for f in sorted(programma()["film"], key=lambda f: "indipendente" not in f["tipi"])])
        with blocco:
            video = {s["trailer"] for c in stato["cinema"].values() for s in c.get("spettacoli", []) if s.get("trailer")}
        immagini.leggi_titoli_video(video)
        _salva()
    except Exception as e:
        print("prezzi e generi:", type(e).__name__, e, flush=True)
    finally:
        contorno_in_corso.release()


def _leggi_tmdb():
    """Trame e locandine: un giro a parte, così arrivano pochi secondi dopo gli orari."""
    try:
        film = programma()["film"]
        if tmdb.leggi([(f["chiavi"], f["alias"], f["regie"]) for f in film]):
            _salva()
            if immagini.IN_ANTICIPO:
                immagini.leggi(dict.fromkeys(u for f in programma()["film"] for u in f["immagini"]))
                _salva()
    except Exception as e:
        print("trame e locandine:", type(e).__name__, e, flush=True)


def _leggi_posti(s):
    """Aggiorna i posti dello spettacolo; se il sito non risponde restano quelli di prima."""
    try:
        r = cinema.POSTI[s["cinema"]](s)
    except Exception as e:
        print(f"[{time.strftime('%H:%M')}] posti {s['id']}: {type(e).__name__}: {e}", flush=True)
        return False
    if r["stato"] == "ignoto":
        return False
    s.update(r)
    s["posti_ora"] = int(time.time())
    return True


def aggiorna(solo=None):
    global giro_posti
    if not lettura_in_corso.acquire(blocking=False):
        return
    try:
        adesso = time.time()
        giro_posti += 1      # la lettura dei posti in corso si ferma: prima gli orari
        provato.update(dict.fromkeys(solo or cinema.LETTORI, adesso))
        if not solo:
            stato["tentativo"] = adesso
        with ThreadPoolExecutor(len(cinema.LETTORI)) as p:
            list(p.map(_leggi_cinema, solo or cinema.LETTORI))
        _salva()
        n = sum(len(c.get("spettacoli", [])) for c in stato["cinema"].values())
        print(f"[{time.strftime('%H:%M')}] aggiornato: {n} spettacoli", flush=True)
    finally:
        lettura_in_corso.release()
    threading.Thread(target=_leggi_tutti_i_posti, daemon=True).start()
    threading.Thread(target=_leggi_tmdb, daemon=True).start()
    threading.Thread(target=_leggi_contorno, daemon=True).start()


def _salva():
    os.makedirs(DATI, exist_ok=True)
    with un_salvataggio:
        with blocco:
            testo = json.dumps({**stato, "dettagli": dict(cinema.DETTAGLI)}, ensure_ascii=False)
        with open(ARCHIVIO + ".tmp", "w", encoding="utf-8") as f:
            f.write(testo)
        os.replace(ARCHIVIO + ".tmp", ARCHIVIO)


def _carica():
    try:
        with open(ARCHIVIO, encoding="utf-8") as f:
            dati = json.load(f)
        cinema.DETTAGLI.update(dati.pop("dettagli", {}))
        stato.update(dati)
    except (OSError, ValueError):
        pass


def ciclo():
    if not da_leggere():   # riaperta da poco: gli orari vanno bene, i posti si completano
        threading.Thread(target=_leggi_tutti_i_posti, args=(3000,), daemon=True).start()
    # Controlla l'orologio ogni 20 secondi: così recupera subito dopo lo stop del Mac.
    while True:
        try:
            passo()
        except Exception as e:
            print("errore nell'aggiornamento:", e, flush=True)
        sveglia.wait(20)
        sveglia.clear()


def vecchio(nome, margine=0):
    """Conta quando il cinema è stato letto davvero, non quando si è cominciato: un giro può restare a metà."""
    return time.time() - (stato["cinema"].get(nome, {}).get("letto") or 0) >= OGNI - margine


def da_leggere():
    adesso = time.time()
    def serve(n, margine=0):
        return ((vecchio(n, margine) or stato["cinema"].get(n, {}).get("errore", True))
                and adesso - provato.get(n, 0) >= RIPROVA)
    if not any(serve(n) for n in cinema.LETTORI):
        return []
    return [n for n in cinema.LETTORI if serve(n, 600)]   # chi scade tra poco si legge insieme agli altri


def passo():
    if in_pausa.is_set():
        return
    nomi = da_leggere()
    if nomi:
        aggiorna(None if len(nomi) == len(cinema.LETTORI) else nomi)


def riprendi():
    """L'app torna sullo schermo: le letture interrotte si rifanno subito."""
    provato.clear()
    in_pausa.clear()
    sveglia.set()


# ---------------------------------------------------------------- stesso film in cinema diversi

def chiave(t):
    t = unicodedata.normalize("NFKD", t.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return " ".join(re.findall(r"[a-z0-9]+", re.sub(r"['’`´]", " ", t)))


def programma():
    """Unisce gli spettacoli di tutti i cinema e raggruppa quelli dello stesso film."""
    with blocco:
        fonti = {n: dict(c) for n, c in stato["cinema"].items()}
    soglia = (time.time() - 3 * 3600) * 1000
    spettacoli = [dict(s) for c in fonti.values() for s in c.get("spettacoli", []) if s["inizio"] > soglia]

    padre = {}

    def radice(k):
        padre.setdefault(k, k)
        while padre[k] != k:
            k = padre[k]
        return k

    for s in spettacoli:
        k = radice(chiave(s["titolo"]))
        if s["originale"]:
            padre[radice(chiave(s["originale"]))] = k

    gruppi = {}
    for s in spettacoli:
        gruppi.setdefault(radice(chiave(s["titolo"])), []).append(s)

    film = []
    for k, g in gruppi.items():
        # Le durate cambiano da sito a sito e qualcuna è sbagliata: si usa quella
        # centrale con almeno tre cinema, altrimenti la più lunga.
        per_cinema = {s["cinema"]: s["durata"] for s in g if s["durata"]}
        durate = list(per_cinema.values())
        durata = (round(statistics.median(durate)) if len(durate) > 2 else max(durate)) if durate else None
        italiani = [s for s in g if not (s["originale"] and s["vos"])] or g
        titoli = sorted({s["titolo"] for s in italiani},
                        key=lambda t: (t.rstrip().endswith("'") or "A' " in t.upper(), ":" not in t, len(t)))
        alias = sorted({s["titolo"] for s in g} | {s["originale"] for s in g if s["originale"]})
        chiavi = list(dict.fromkeys([k, chiave(titoli[0]), *map(chiave, alias)]))
        scheda = tmdb.scheda(chiavi)
        durata = durata or scheda.get("durata")
        gruppi_film = categorie.classifica(chiavi, {x for s in g for x in s.get("generi", [])}, scheda)
        evento = gruppi_film.pop("evento")      # concerti ed eventi costano di più: il listino non vale
        foto = immagini.diverse(scheda.get("immagini", []))
        regie = list(dict.fromkeys(s["regia"] for s in g if s["regia"]))
        film.append({
            "id": k, "titolo": titoli[0], "durata": durata,
            "alias": alias, "chiavi": chiavi, **gruppi_film,
            "regia": regie[0] if regie else "", "regie": regie,
            "trama": scheda.get("trama", ""), "tmdb": tmdb.PAGINA + str(scheda["id"]) if scheda else "",
            "trailer": immagini.trailer_giusto(
                dict.fromkeys(s["trailer"] for s in sorted(g, key=lambda s: s["vos"]) if s.get("trailer")), alias, chiave),
            "immagini": foto, "locandina": foto[0] if foto else "",
        })
        for s in g:
            s["film"] = k
            if s["fine_stimata"]:
                s["fine"] = s["inizio"] + (durata + cinema.PUBBLICITA_MIN) * 60000 if durata else None
            s["prezzo"], s["studenti"] = (None, None) if evento else prezzi.prezzo(s)
            for via in ("trailer", "generi", "titolo", "originale", "regia", "durata", "rif"):
                s.pop(via, None)

    spettacoli.sort(key=lambda s: s["inizio"])
    return {
        "adesso": int(time.time()), "in_corso": lettura_in_corso.locked(),
        "prossimo": int(stato["tentativo"] + OGNI),
        "cinema": {n: {**info, "letto": fonti.get(n, {}).get("letto"),
                       "errore": fonti.get(n, {}).get("errore", False), "vecchio": vecchio(n, -900),
                       "legge_posti": n in cinema.POSTI, "nota_prezzo": prezzi.NOTE.get(n, ""),
                       "conta_posti": n in cinema.POSTI,
                       "studenti": {"quando": prezzi.STUDENTI[n][0], "nota": prezzi.STUDENTI[n][1],
                                    "prezzo": prezzi.listino(n)["studenti"]} if n in prezzi.STUDENTI else None} for n, info in cinema.CINEMA.items()},
        "app_nuova": versione_nuova(),
        "versione": versione, "tmdb": bool(tmdb.chiave()), "tmdb_in_corso": tmdb._al_lavoro.locked(), "logo_tmdb": os.path.exists(LOGO_TMDB),
        "tipi": categorie.TIPI, "provenienze": categorie.PROVENIENZE, "generi": categorie.GENERI,
        "gemme": categorie.gemme(film), "film": film, "spettacoli": spettacoli,
    }


def locandine(id_):
    """Le immagini di un film senza doppioni: qui si confrontano quelle non ancora viste."""
    f = next((f for f in programma()["film"] if f["id"] == id_), None)
    if not f:
        return None
    immagini.leggi(f["immagini"])
    return {"immagini": immagini.diverse(f["immagini"])}


def locandina(id_):
    """Solo locandine di film in programma: non è un passaggio per indirizzi qualsiasi."""
    url = next((f["locandina"] for f in programma()["film"] if f["id"] == id_), None)
    try:
        return immagini.originale(url) if (url or "").startswith(tmdb.FOTO) else None
    except Exception as e:
        print("locandina:", type(e).__name__, flush=True)
        return None


def controlla_posti(id_):
    nome = id_.split(":", 1)[0]
    with blocco:
        s = next((x for x in stato["cinema"].get(nome, {}).get("spettacoli", []) if x["id"] == id_), None)
    if not s:
        return None
    ok = None
    if nome in cinema.POSTI and s["inizio"] / 1000 > time.time() - 600:
        with cinema.subito():
            ok = bool(s["posti_ora"] and time.time() - s["posti_ora"] < POSTI_FRESCHI) or _leggi_posti(s)
    return {**{k: s[k] for k in ("id", "posti", "totale", "stato", "posti_ora")}, "verificato": ok}


# ---------------------------------------------------------------- server web

class Gestore(BaseHTTPRequestHandler):
    def _manda(self, corpo, tipo="application/json; charset=utf-8", codice=200, conserva="no-store"):
        if not isinstance(corpo, bytes):
            corpo = json.dumps(corpo, ensure_ascii=False).encode()
        self.send_response(codice)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", conserva)
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/":
            with open(os.path.join(QUI, "index.html"), "rb") as f:
                return self._manda(f.read(), "text/html; charset=utf-8")
        if u.path == "/api/programma":
            return self._manda(programma())
        if u.path == "/api/posti":
            r = controlla_posti(parse_qs(u.query).get("id", [""])[0])
            return self._manda(r or {"errore": "spettacolo non trovato"}, codice=200 if r else 404)
        if u.path == "/api/immagini":
            r = locandine(parse_qs(u.query).get("film", [""])[0])
            return self._manda(r or {"errore": "film non trovato"}, codice=200 if r else 404)
        if u.path == "/api/locandina":
            r = locandina(parse_qs(u.query).get("film", [""])[0])
            return self._manda(*r, conserva="private, max-age=86400") if r else self._manda({"errore": "non trovata"}, codice=404)
        if u.path == "/tmdb.svg" and os.path.exists(LOGO_TMDB):
            with open(LOGO_TMDB, "rb") as f:
                return self._manda(f.read(), "image/svg+xml", conserva="private, max-age=86400")
        nome = u.path.removeprefix("/scena/")
        if nome in SCENA:   # solo i file elencati: dal percorso non si arriva a nient'altro
            with open(os.path.join(QUI, "scena", nome), "rb") as f:
                return self._manda(f.read(), "image/png" if nome.endswith(".png") else "image/jpeg", conserva="no-cache")
        self._manda({"errore": "non trovato"}, codice=404)

    def do_POST(self):
        u = urlparse(self.path)
        if u.path == "/api/leggi-posti":
            return self._manda({"avviato": leggi_giorno(parse_qs(u.query).get("giorno", [""])[0])})
        if self.path != "/api/aggiorna":
            return self._manda({"errore": "non trovato"}, codice=404)
        attesa = MANUALE_MIN - (time.time() - stato["tentativo"])
        if attesa > 0 and not lettura_in_corso.locked():
            return self._manda({"avviato": False, "attesa": int(attesa) + 1})
        threading.Thread(target=aggiorna, daemon=True).start()
        self._manda({"avviato": True})

    def log_message(self, *a):
        pass


def main():
    _carica()
    try:
        server = ThreadingHTTPServer(("127.0.0.1", PORTA), Gestore)
    except OSError:
        print(f"La porta {PORTA} è già in uso: forse l'app è già aperta su http://localhost:{PORTA}")
        if "--apri" in sys.argv:
            webbrowser.open(f"http://localhost:{PORTA}")
        return
    threading.Thread(target=ciclo, daemon=True).start()
    threading.Thread(target=_leggi_tmdb, daemon=True).start()
    threading.Thread(target=_leggi_contorno, daemon=True).start()
    print(f"Cinedove è su http://localhost:{PORTA}  (chiudi questa finestra per fermarla)", flush=True)
    if "--apri" in sys.argv:
        webbrowser.open(f"http://localhost:{PORTA}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
