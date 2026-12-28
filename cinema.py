"""Lettori dei siti dei cinema di Padova.

Ogni funzione `leggi_*` restituisce una lista di spettacoli con la stessa forma
(vedi `spettacolo`). Le funzioni `posti_*` rileggono i posti di uno spettacolo.

Regole seguite:
- si leggono solo pagine e dati pubblici, senza login e senza toccare carrelli;
- Cinema Rex: la biglietteria (Cinebot) vieta la lettura automatica dei posti,
  quindi qui si leggono solo gli orari dal sito del cinema;
- Esperia: i posti compaiono solo dopo l'accesso e un controllo anti-bot, quindi si
  leggono solo gli orari dal sito del cinema;
- trame e locandine dei cinema non si conservano e non si mostrano: arrivano da TMDB (vedi tmdb.py).
"""

import html
import http.cookiejar
import json
import os
import re
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from zoneinfo import ZoneInfo

ROMA = ZoneInfo("Europe/Rome")
UA = "Mozilla/5.0 (compatible; Cinedove/1.6.1)"
PUBBLICITA_MIN = 15   # minuti aggiunti alla fine quando il cinema non la dichiara

CINEMA = {
    "portoastra": {
        "nome": "Porto Astra", "zona": "Padova",
        "sito": "https://portoastra.it/", "nota": "",
    },
    "multiastra": {
        "nome": "MultiAstra", "zona": "Padova",
        "sito": "https://multiastra.it/", "nota": "",
    },
    "lux": {
        "nome": "Lux", "zona": "Padova",
        "sito": "https://www.movieconnection.it/lux/",
        "nota": "I posti sono quelli della vendita online: possono non contare i biglietti venduti in cassa.",
    },
    "rex": {
        "nome": "Rex", "zona": "Padova",
        "sito": "https://www.cinemarex.it/programmazione",
        "nota": "La biglietteria del Rex non permette la lettura automatica dei posti: si vedono solo aprendo la pagina d'acquisto.",
    },
    "esperia": {
        "nome": "Esperia", "zona": "Chiesanuova",
        "sito": "https://www.esperiapadova.it/Blog?category=1",
        "nota": "La biglietteria dell'Esperia mostra i posti solo dopo l'accesso: qui si vedono orari e prezzi.",
    },
}


# ---------------------------------------------------------------- rete

def _contesto_ssl():
    ctx = ssl.create_default_context()
    # Il Python di python.org su macOS può non avere certificati: usa quelli di sistema.
    if not ctx.cert_store_stats().get("x509_ca") and os.path.exists("/etc/ssl/cert.pem"):
        ctx.load_verify_locations("/etc/ssl/cert.pem")
    return ctx


_SSL = _contesto_ssl()


# Secondi minimi tra due richieste allo stesso sito (18tickets limita chi va troppo veloce).
_PAUSA = {"18tickets": 1.2, "www.wikidata.org": 3, "api.themoviedb.org": .06}
_PAUSA_BASE = 0.15
_prossima = {}
_fermo_fino = {}      # sito -> fino a quando ha chiesto di non fare richieste
_turno = threading.Lock()
_modo = threading.local()


class subito:
    """Dentro `with subito():` la richiesta salta la coda del giro orario (qualcuno sta aspettando)."""
    def __enter__(self):
        _modo.subito = True

    def __exit__(self, *a):
        _modo.subito = False


def _sito(url):
    host = urllib.parse.urlparse(url).netloc
    return "18tickets" if "18tickets" in host else host


def _aspetta_turno(url):
    sito = _sito(url)
    if getattr(_modo, "subito", False):
        if _fermo_fino.get(sito, 0) > time.time():
            raise RuntimeError(f"{sito} ha chiesto di aspettare")
        return
    while True:
        with _turno:
            quando = max(time.time(), _prossima.get(sito, 0), _fermo_fino.get(sito, 0))
            _prossima[sito] = quando + _PAUSA.get(sito, _PAUSA_BASE)
        time.sleep(max(0, quando - time.time()))
        if _fermo_fino.get(sito, 0) <= time.time():
            return


def _apri(url, opener=None, tentativi=3, timeout=30, codifica="utf-8", intestazioni=None):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "it-IT,it", **(intestazioni or {})})
    if getattr(_modo, "subito", False):
        tentativi, timeout = 1, 12
    n = soste = 0
    while True:
        _aspetta_turno(url)
        try:
            if opener:
                r = opener.open(req, timeout=timeout)
            else:
                r = urllib.request.urlopen(req, timeout=timeout, context=_SSL)
            with r:
                return r.read().decode(codifica, "replace")
        except Exception as e:
            codice = getattr(e, "code", None)
            if codice == 429:   # il sito chiede di rallentare: ci si ferma tutti quanto dice
                attesa = e.headers.get("Retry-After") or ""
                secondi = min(int(attesa), 300) if attesa.isdigit() else 30
                _fermo_fino[_sito(url)] = time.time() + secondi
                print(f"[{time.strftime('%H:%M:%S')}] {_sito(url)} chiede di aspettare {secondi}s", flush=True)
                soste += 1
                if tentativi > 1 and soste <= 5:
                    continue      # non è un guasto: si aspetta e si riprende da qui
            n += 1
            if n >= tentativi or codice in (401, 403, 404, 410):
                raise
            time.sleep(1.5)


def _sessione():
    """Una visita normale: tiene i cookie tra una richiesta e l'altra."""
    return urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=_SSL),
        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))


def _scarica(url):
    _aspetta_turno(url)
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=20, context=_SSL) as r:
        return r.read(8_000_000)


def _json(url, **k):
    return json.loads(_apri(url, **k))


def _in_parallelo(fn, elementi, quanti=4):
    with ThreadPoolExecutor(quanti) as p:
        return list(p.map(fn, elementi))


# ---------------------------------------------------------------- utilità

def _testo(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def _nome_regia(s):
    s = re.sub(r"\s*\([IVX]+\)|\s+Cast$|\.$", "", _testo(s))
    return s if re.search(r"\w", s) else ""


def _adesso():
    return datetime.now(ROMA)


def _da_ms(ms):
    return datetime.fromtimestamp(int(ms) / 1000, ROMA)


def _da_iso(s):
    d = datetime.fromisoformat(s)
    return d.replace(tzinfo=ROMA) if d.tzinfo is None else d.astimezone(ROMA)


def _intero(v):
    m = re.search(r"\d+", str(v or ""))
    n = int(m.group()) if m else 0
    return n if 20 <= n <= 600 else None


def _youtube(t):
    """Il primo video di YouTube citato nel testo, come indirizzo pulito."""
    m = re.search(r"(?:youtu\.be/|youtube(?:-nocookie)?\.com/(?:embed/|v/|watch\?(?:[^\s\"'<>]*?&(?:amp;)?)?v=))([\w-]{11})", t or "")
    return f"https://www.youtube.com/watch?v={m.group(1)}" if m else ""


def _euro(v):
    m = re.search(r"\d+(?:[.,]\d\d?)?", str(v or ""))
    return float(m.group().replace(",", ".")) if m else None


_VOS = re.compile(r"\bv\.?\s?o\.?\s?s?\.?(?=\W|$)|versione originale|vers\. originale|lingua originale", re.I)


def titolo_pulito(t):
    """Toglie dal titolo le etichette di versione e le parentesi."""
    t = _testo(t)
    t = re.sub(r"\*\s*vos?\s*\*", " ", t, flags=re.I)
    t = re.sub(r"^\s*vos\b[\s:\-–]*", "", t, flags=re.I)
    t = re.sub(r"[\s\-–(]+V\.?\s?O\.?\s?S?\.?\)?\s*([Ss][Oo][Tt][Tt].*)?$", "", t)
    t = re.sub(r"\s*[-–]\s*(versione|vers\.|lingua) originale.*$", "", t, flags=re.I)
    t = re.sub(r"\s*\([^)]*\)\s*$", "", t)
    return t.strip(" -–.:")


def spettacolo(cinema, id_, titolo, inizio, *, durata=None, fine=None, sala="", vos=False,
               etichette=(), link="", posti=None, totale=None, stato="ignoto", acquisto="online",
               regia="", originale="", rif=None, generi=(), prezzo=None, ridotto=None, trailer=""):
    """stato: libero | esaurito | ignoto     acquisto: online | cassa"""
    return {
        "id": f"{cinema}:{id_}", "cinema": cinema,
        "titolo": titolo_pulito(titolo), "originale": titolo_pulito(originale),
        "inizio": int(inizio.timestamp() * 1000), "giorno": inizio.strftime("%Y-%m-%d"),
        "ora": inizio.strftime("%H:%M"),
        "fine": int(fine.timestamp() * 1000) if fine else None, "fine_stimata": fine is None,
        "durata": durata, "sala": sala, "vos": bool(vos), "etichette": list(etichette),
        "link": link, "posti": posti, "totale": totale, "stato": stato, "acquisto": acquisto,
        "posti_ora": None, "regia": _nome_regia(regia),
        "rif": rif or {}, "generi": [g.strip() for g in generi if g.strip()],
        "prezzo": prezzo, "ridotto": ridotto, "trailer": _youtube(trailer),
    }


# ---------------------------------------------------------------- Porto Astra (Webtic)

_WEBTIC = "https://secure.webtic.it/api/wtjsonservices.ashx?localid=5082&trackid=41&wtid="


def leggi_portoastra():
    dati = _json(_WEBTIC + "getFullScheduling")
    if not dati["userdata"]["StatusOk"]:
        raise RuntimeError(dati["userdata"].get("Message") or "Webtic non risponde")
    out = []
    for e in dati["DS"]["Scheduling"]["Events"]:
        vos = "O.V." in (e.get("Properties") or []) or bool(re.match(r"\s*vos\b", e["Title"], re.I))
        for g in e["Days"]:
            for p in g["Performances"]:
                out.append(spettacolo(
                    "portoastra", p["PerformanceId"], e["Title"], _da_iso(p["StartTime"]),
                    durata=_intero(int(p.get("Duration") or 0)), sala=(p.get("Screen") or "").title(),
                    vos=vos, etichette=["3D"] if e.get("Is3D") else [],
                    link="https://www.webtic.it/app/shop?trackid=41&action=loadPerformance&localId=5082"
                         f"&eventId={e['EventId']}&performanceId={p['PerformanceId']}",
                    regia=e.get("Director"),
                    originale=e.get("OriginalTitle") or "",
                    generi=(e.get("Category") or "").split(","), trailer=e.get("MovieId"),
                    rif={"evento": e["EventId"], "perf": p["PerformanceId"]}))
    return out


def posti_portoastra(s):
    r = s["rif"]
    dati = _json(f"{_WEBTIC}getPerformanceInfo&eventid={r['evento']}&performanceid={r['perf']}")
    p = (dati.get("DS") or {}).get("Performance") or {}
    n = p.get("AvailableSeats")
    if not dati["userdata"]["StatusOk"] or not p.get("StatusOk") or n is None:
        return {"stato": "ignoto"}
    return {"posti": n, "stato": "libero" if n > 0 else "esaurito"}


# ---------------------------------------------------------------- MultiAstra (18tickets)

_18T = "https://astra.multiastra.18tickets.it"


def _attributo(tag, nome):
    m = re.search(nome + r"='([^']*)'", tag)
    return html.unescape(m.group(1)) if m else ""


def _info_18tickets(p):
    titolo = re.search(r"<title>(.*?)</title>", p, re.S)
    testo = _testo(re.sub(r"(?s)<(script|style).*?</\1>", " ", p))
    durata = re.search(r"Durata:\s*(\d+)\s*min", testo)
    regia = re.search(r"Regia:\s*(.*?)\s*Anno:", testo)
    generi = re.search(r"Genere:\s*(.*?)\s*(?:Lingua|Regia|Anno):", testo)
    return {"titolo": _testo(titolo and titolo.group(1)), "durata": _intero(durata and durata.group(1)),
            "regia": regia.group(1) if regia and len(regia.group(1)) < 120 else "",
            "generi": generi.group(1).split(",") if generi and len(generi.group(1)) < 90 else [],
            "trailer": _youtube(p)}


def leggi_multiastra():
    base = _18T
    casa = _apri(base + "/")
    film = sorted(set(re.findall(r"/film/(\d+)", casa)))
    # La biglietteria a volte non elenca un film che è in vendita: il sito del cinema
    # ha il link diretto, quindi si leggono anche quelli.
    sito = _apri(CINEMA["multiastra"]["sito"])
    # Di solito sono gli stessi film con un altro indirizzo: una volta scoperto il numero non si rileggono.
    for nome in sorted(set(re.findall(re.escape(base) + r"/film/([^/'\"#?]+)", sito))):
        noto = DETTAGLI.get("multiastra:" + nome)
        nome = noto[1] if noto and time.time() - noto[0] < 30 * 86400 else nome
        if nome not in film:
            film.append(nome)
    if not film:
        raise RuntimeError("nessun film trovato nella pagina")

    def pagina(nome):
        # ref_date vuoto = tutte le date in una sola pagina
        return _apri(f"{base}/film/{nome}?ref_date=")

    out, visti = [], set()
    for nome, p in zip(film, _in_parallelo(pagina, film, 3)):
        fid = re.search(r"id='film-id-show' type='hidden' value='(\d+)'", p)
        if not fid:
            continue
        fid = fid.group(1)
        if nome != fid:
            DETTAGLI["multiastra:" + nome] = [time.time(), fid]
        if fid in visti:
            continue
        visti.add(fid)
        d = _info_18tickets(p)
        for tag in re.findall(r"<a class='film-projection[^>]*>", p):
            q = re.search(r"(\d\d)/(\d\d)/(\d{4}) ore (\d\d):(\d\d)", _attributo(tag, "data-date-extended"))
            sid = _attributo(tag, "data-id")
            if not q or not sid:
                continue
            g, m, a, h, mi = map(int, q.groups())
            grezzo = _attributo(tag, "data-title") or d["titolo"]
            out.append(spettacolo(
                "multiastra", sid, grezzo, datetime(a, m, g, h, mi, tzinfo=ROMA),
                durata=d["durata"], sala=_attributo(tag, "data-theater-name"),
                vos=bool(_VOS.search(grezzo)), etichette=["3D"] if re.search(r"\b3D\b", grezzo) else [],
                link=f"{base}/film/{fid}/{sid}#theater-init",
                regia=d["regia"], generi=d["generi"], trailer=d["trailer"], rif={"sid": sid}))
    return out


# Dettagli dei film che cambiano di rado: "cinema:film" -> [quando, dati]. app.py li salva su disco.
DETTAGLI = {}


def _dettagli(chiave, giorni, leggi):
    v = DETTAGLI.get(chiave)
    if not v or time.time() - v[0] > giorni * 86400:
        try:
            v = DETTAGLI[chiave] = [time.time(), leggi()]
        except Exception:
            if not v:
                return {}   # senza durata lo spettacolo si vede lo stesso
    return v[1]


def posti_18tickets(s):
    d = _json(f"{_18T}/seats/{s['rif']['sid']}?caller_id=0&invite_code=")
    n = d.get("available")
    if n is None:
        return {"stato": "ignoto"}
    return {"posti": n, "totale": d.get("total"), "stato": "libero" if n > 0 else "esaurito"}


# ---------------------------------------------------------------- Lux (sito + LiveTicket)

_LT = "https://www.liveticket.it"
_MESI = {m: i + 1 for i, m in enumerate(
    "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre".split())}


def _biglietti_lux():
    """Spettacoli del Lux in vendita online: {(giorno, ora): id evento}."""
    pagina = _apri(_LT + "/cinemaluxpadova")
    out = {}
    for m in re.finditer(r'href="/evento\.aspx\?Id=(\d+)[^"]*"(.*?)</a>', pagina, re.S):
        t = _testo(m.group(2)).lower()
        q = re.search(r"(\d{1,2}) ([a-z]+) (\d{4}) dalle (\d\d:\d\d)", t)
        if q and q.group(2) in _MESI:
            out[(f"{q.group(3)}-{_MESI[q.group(2)]:02d}-{int(q.group(1)):02d}", q.group(4))] = m.group(1)
    return out


def leggi_lux():
    oggi = _adesso().strftime("%Y-%m-%d")
    dati = _json("https://www.movieconnection.it/wp-json/tribe/events/v1/events"
                 f"?per_page=50&start_date={oggi}")
    try:
        online = _biglietti_lux()
    except Exception:
        online = None
    out = []
    for e in dati["events"]:
        grezzo = _testo(e["title"])
        inizio = _da_iso(e["start_date"])
        durata = re.search(r"\((\d{2,3})\s*[′'’]", grezzo)
        # "TITOLO – Regia # Paese anno (durata) *VOS*"
        testa = re.split(r"\s*#\s*", grezzo)[0]
        pezzi = re.split(r"\s+[–-]\s+", testa)
        if len(pezzi) > 2 and re.search(r"\b(19|20)\d\d\b", pezzi[-1]):
            pezzi.pop()   # a volte manca il "#" e il paese finisce tra i pezzi
        regia = pezzi[-1] if len(pezzi) > 1 else ""
        titolo = " – ".join(pezzi[:-1]) if len(pezzi) > 1 else testa
        idlt = (online or {}).get((inizio.strftime("%Y-%m-%d"), inizio.strftime("%H:%M")))
        out.append(spettacolo(
            "lux", e["id"], titolo, inizio, durata=_intero(durata and durata.group(1)),
            vos=bool(re.search(r"\*\s*v", grezzo, re.I)),
            link=f"{_LT}/evento.aspx?Id={idlt}" if idlt else (e.get("url") or CINEMA["lux"]["sito"]),
            acquisto="online" if idlt else "ignoto" if online is None else "cassa",
            regia=regia, trailer=e.get("description"),
            rif={"lt": idlt} if idlt else {}))
    return out


def posti_lux(s):
    idlt = s["rif"].get("lt")
    if not idlt:
        return {"stato": "ignoto"}
    # La pianta risponde solo dopo aver aperto la pagina dell'evento (stessa sessione).
    sessione = _sessione()
    p = _apri(f"{_LT}/evento.aspx?Id={idlt}&InstantBuy=1", opener=sessione)
    m = re.search(r'locationId = "(\d+)", eventId = "(\d+)"', p)
    if not m:
        return {"stato": "ignoto"}
    pianta = _apri(f"{_LT}/eventi/PostiWeb.aspx?IdArea=001&IdLocale={m.group(1)}&IdEvento={m.group(2)}"
                   "&Prefissi=PL%2CGA%2CPA%2CLO", opener=sessione)
    stati = [int(x) for x in re.findall(r"(?:PL|GA|PA|LO)_\w+?v=(\d+)", pianta)]
    if not stati:
        return {"stato": "ignoto"}
    # 1 = libero, 13 = in vendita su LiveTicket
    n = sum(x in (1, 13) for x in stati)
    return {"posti": n, "stato": "libero" if n else "esaurito"}


# ---------------------------------------------------------------- Rex (solo orari)

_REX = "https://www.cinemarex.it/api/"


def leggi_rex():
    eventi = [e for e in _json(_REX + "getAllEvents.php") if e.get("categoria_film")]
    titoli = [e["titolo"] for e in eventi]
    cineforum = {e["titolo"] for e in eventi if e.get("categoria_cineforum")}

    def leggi_info(t):
        d = _json(_REX + "getEventInfo.php?" + urllib.parse.urlencode({"titolo": t}))
        d = d[0] if isinstance(d, list) else d
        return {"durata": _intero(d.get("durata")), "regia": d.get("autore") or ""}

    def film(t):
        q = urllib.parse.urlencode({"titolo": t})
        return t, _dettagli("rex2:" + t, 3, lambda: leggi_info(t)), _json(_REX + "getEventDayHour.php?" + q)

    out = []
    for t, info, orari in _in_parallelo(film, titoli, 3):
        for o in orari or []:
            out.append(spettacolo(
                "rex", o["id_orario_evento"], t, _da_ms(o["timestamp"]), durata=info.get("durata"),
                vos=o.get("categoria_vos"), etichette=["Cineforum"] if t in cineforum else [],
                link=o.get("link_esterno") or f"https://ticket.cinebot.it/rex/evento/{o['id_orario_evento']}/acquista",
                regia=info.get("regia")))
    return out


# ---------------------------------------------------------------- Esperia (solo orari)

_ESPERIA = "https://www.esperiapadova.it/"
_MESE = "|".join(_MESI)


def date_esperia(t, oggi):
    """'VENERDÌ 18 dicembre, ore 21.00 - MARTEDÌ 22 dicembre, ore 21.00' -> due date."""
    out, da = [], 0
    for m in re.finditer(rf"\b({_MESE})\b[^\d]*?\bore\s*((?:\d{{1,2}}(?:[.:]\d\d)?)(?:\s*(?:e|,|/)\s*(?:ore\s*)?\d{{1,2}}[.:]\d\d)*)",
                         t, re.I):
        giorni = re.findall(r"\b(\d{1,2})\b(?![.:]\d)", t[da:m.start()])
        da = m.end()
        for g in giorni:
            for ora, minuti in re.findall(r"(\d{1,2})(?:[.:](\d\d))?", m.group(2)):
                for anno in (oggi.year, oggi.year + 1, oggi.year - 1):
                    try:
                        d = datetime(anno, _MESI[m.group(1).lower()], int(g), int(ora), int(minuti or 0), tzinfo=ROMA)
                    except ValueError:
                        break
                    if abs((d - oggi).days) < 180:
                        out.append(d)
                        break
    return out


def leggi_esperia():
    oggi = _adesso()

    def info(pid):
        p = _apri(f"{_ESPERIA}Post?postid={pid}", codifica="cp1252")
        testo = _testo(html.unescape((re.search(r'<meta name="description" content="([^"]*)"', p) or [0, ""])[1]))
        corpo = re.search(r'(?s)<div class="Btext">(.*?)</div>', p)
        intero = _testo(corpo.group(1)) if corpo else ""
        testo = re.sub(r"^ACQUISTA.*?ONLINE\s*|\s*TRAILER\s*$", "", intero if len(intero) > len(testo) else testo)
        regia = re.search(r"(?i:\bdi|diretto da|regia di)\s+([A-ZÀ-Ý][^,.]{3,60}?)(?=\s+con\b|[,.])", testo)
        genere = re.search(r"Genere\s+(\w+)", testo)
        durata = re.search(r"[Dd]urata:?\s*(\d{2,3})", testo)
        acquisto = re.search(r"href=[\"']?(https?://www\.2tickets\.it/[^\s\"'>]+)", p)
        return {"regia": regia.group(1) if regia else "", "generi": [genere.group(1)] if genere else [],
                "durata": _intero(durata and durata.group(1)), "trailer": _youtube(p),
                "acquisto": acquisto.group(1).replace("http://", "https://") if acquisto else ""}

    out = []
    for blocco in _apri(CINEMA["esperia"]["sito"], codifica="cp1252").split('<div class="blog_post">')[1:]:
        pid = re.search(r"postid=(\d+)", blocco)
        titolo = re.search(r'(?s)class="Btitle">(.*?)</div>', blocco)
        sotto = re.search(r'(?s)class="Bsubtitle">(.*?)</div>', blocco)
        if not (pid and titolo and sotto):
            continue
        t = _testo(sotto.group(1))
        date = date_esperia(t, oggi)
        if not date:
            continue
        d = _dettagli("esperia3:" + pid.group(1), 1, lambda: info(pid.group(1)))
        intero = re.search(r"inter[oi]\s*:?\s*(\d+(?:[.,]\d+)?)\s*(?:euro|€)", t, re.I)
        ridotto = re.search(r"ridott[oi]\s*:?\s*(\d+(?:[.,]\d+)?)\s*(?:euro|€)", t, re.I)
        for q in date:
            out.append(spettacolo(
                "esperia", f"{pid.group(1)}-{q:%Y%m%d%H%M}", _testo(titolo.group(1)).capitalize(), q, durata=d.get("durata"),
                link=d.get("acquisto") or f"{_ESPERIA}Post?postid={pid.group(1)}",
                regia=d.get("regia", ""),
                generi=d.get("generi", []), trailer=d.get("trailer"), prezzo=_euro(intero and intero.group(1)), ridotto=_euro(ridotto and ridotto.group(1))))
    return out


LETTORI = {
    "portoastra": leggi_portoastra, "multiastra": leggi_multiastra, "lux": leggi_lux, "rex": leggi_rex,
    "esperia": leggi_esperia,
}
# Rex ed Esperia assenti di proposito: vedi nota in cima al file.
POSTI = {"portoastra": posti_portoastra, "multiastra": posti_18tickets, "lux": posti_lux}
