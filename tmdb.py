"""Trame, locandine e generi da The Movie Database (TMDB).

This product uses the TMDB API but is not endorsed or certified by TMDB.

Serve una chiave gratuita, personale: va scritta nel file `chiave-tmdb.txt` accanto a questo
(che non finisce su GitHub) oppure nella variabile TMDB_CHIAVE. Senza chiave l'app funziona lo
stesso, ma senza trame e locandine. L'uso gratuito vale solo per progetti non commerciali.
TMDB non possiede le immagini: i diritti restano di chi ha prodotto o distribuisce i film.
"""

import json
import os
import re
import threading
import time
import unicodedata
import urllib.parse

import cinema

API = "https://api.themoviedb.org/3"
FOTO = "https://image.tmdb.org/t/p/w500"
PAGINA = "https://www.themoviedb.org/movie/"
GIORNI = 14           # poi la scheda si rilegge (le condizioni di TMDB permettono di conservarla al massimo 6 mesi)
QUANTE = 6            # locandine per film
_QUI = os.path.dirname(os.path.abspath(__file__))
_al_lavoro = threading.Lock()
_PAESI = {"IT": "Italia", "US": "USA", "GB": "Regno Unito", "FR": "Francia", "DE": "Germania", "ES": "Spagna",
          "JP": "Giappone", "KR": "Corea del Sud", "CN": "Cina", "IE": "Irlanda", "BE": "Belgio", "CH": "Svizzera",
          "AT": "Austria", "NL": "Paesi Bassi", "DK": "Danimarca", "SE": "Svezia", "NO": "Norvegia", "FI": "Finlandia",
          "PL": "Polonia", "PT": "Portogallo", "GR": "Grecia", "RO": "Romania", "CZ": "Repubblica Ceca", "HU": "Ungheria",
          "CA": "Canada", "MX": "Messico", "BR": "Brasile", "AR": "Argentina", "CL": "Cile", "IN": "India", "IR": "Iran",
          "TR": "Turchia", "AU": "Australia", "NZ": "Nuova Zelanda"}


def chiave():
    try:
        with open(os.path.join(_QUI, "chiave-tmdb.txt"), encoding="utf-8") as f:
            scritta = f.read()
    except OSError:
        scritta = ""
    return os.environ.get("TMDB_CHIAVE", "").strip() or scritta.strip()


def _chiedi(percorso, **parametri):
    """TMDB dà due chiavi: quella lunga (token di lettura) va nell'intestazione, quella corta nell'indirizzo."""
    k = chiave()
    lunga = len(k) > 40
    if not lunga:
        parametri["api_key"] = k
    return json.loads(cinema._apri(f"{API}{percorso}?{urllib.parse.urlencode(parametri)}", tentativi=2, timeout=15,
                                   intestazioni={"Authorization": "Bearer " + k} if lunga else None))


def _parole(t):
    t = "".join(c for c in unicodedata.normalize("NFKD", (t or "").lower()) if not unicodedata.combining(c))
    return re.findall(r"[a-z0-9]+", re.sub(r"['’`´′]", " ", t))


def _cognomi(regie):
    """L'ultima parola di ogni nome: basta per riconoscere il regista anche se un sito scrive "K. Jones"."""
    return {p[-1] for r in regie for nome in re.split(r",|\se\s", r or "") if (p := _parole(nome))}


def _ricerche(titoli):
    """I titoli dei cinema e, se sono composti, anche solo la prima parte ("HEXE. Il regno…" -> "HEXE")."""
    corti = [re.split(r"\s[–-]\s|[:.]\s", t)[0] for t in titoli]
    visti = {}
    for t in [*titoli, *corti]:
        if len("".join(_parole(t))) > 1:
            visti.setdefault(" ".join(_parole(t)), t)
    return list(visti.values())[:5]


def _cerca(titoli, regie):
    """La scheda TMDB del film, o {} se non si è sicuri: meglio nessuna locandina che quella di un altro film."""
    cognomi, interi = _cognomi(regie), {" ".join(_parole(t)) for t in titoli}
    esatti, provati = {}, set()
    anno = time.localtime().tm_year
    # Se nessuno torna si riprova solo tra i film di quest'anno: un titolo comune ne nasconde tanti.
    for t, solo in [(t, {}) for t in _ricerche(titoli)] + [(t, {"year": anno}) for t in _ricerche(titoli)[:1] if cognomi]:
        trovati = _chiedi("/search/movie", query=t, language="it-IT", include_adult="false", **solo).get("results") or []
        def uguale(r):
            return bool({" ".join(_parole(r.get("title"))), " ".join(_parole(r.get("original_title")))} & interi)
        for r in sorted(trovati[:8], key=lambda r: not uguale(r))[:5]:
            if uguale(r):
                esatti[r["id"]] = r
            if cognomi and r["id"] not in provati:
                provati.add(r["id"])
                d = _dettagli(r["id"])
                registi = {p for c in (d.get("credits") or {}).get("crew") or [] if c.get("job") == "Director"
                           for p in _parole(c.get("name")) + _parole(c.get("original_name"))}
                if cognomi & registi:
                    return _scheda(d)
    # Un titolo lungo e identico basta, anche se il nome del regista è scritto in un altro alfabeto o male.
    lunghi = [i for i, r in esatti.items() if len(_parole(r.get("title"))) > 4]
    if len(esatti) == len(lunghi) == 1:
        return _scheda(_dettagli(lunghi[0]))
    # Nessun regista dichiarato dai cinema: vale solo un titolo identico, recente e senza omonimi.
    recenti = [r for r in esatti.values() if (r.get("release_date") or "")[:4] >= str(anno - 1)]
    return _scheda(_dettagli(recenti[0]["id"])) if not cognomi and len(recenti) == 1 else {}


def _dettagli(id_):
    return _chiedi(f"/movie/{int(id_)}", language="it-IT", append_to_response="credits,images",
                   include_image_language="it,null,en")


def _scheda(d):
    """Solo quello che serve all'app."""
    altre = sorted((d.get("images") or {}).get("posters") or [],
                   key=lambda p: (p.get("iso_639_1") != "it", -(p.get("vote_average") or 0)))
    foto = dict.fromkeys(p for p in [d.get("poster_path"), *(x.get("file_path") for x in altre)] if p)
    return {"id": d["id"], "trama": (d.get("overview") or "").strip(),
            "immagini": [FOTO + p for p in list(foto)[:QUANTE]],
            "generi": [g["name"] for g in d.get("genres") or []],
            "durata": d.get("runtime") or None, "anno": int((d.get("release_date") or "0")[:4] or 0) or None,
            "paesi": [_PAESI.get(p["iso_3166_1"], p.get("name", "")) for p in d.get("production_countries") or []],
            "case": [c["name"] for c in d.get("production_companies") or []]}


def scheda(chiavi):
    """La scheda già letta di un film, dai suoi titoli normalizzati; {} se non c'è."""
    return next((v[1] for k in chiavi if (v := cinema.DETTAGLI.get("tmdb1:" + k)) and v[1]), {})


def leggi(film):
    """film: (titoli normalizzati, titoli, registi) per ognuno. Restituisce quante schede ha letto."""
    if not chiave():
        return 0
    with _al_lavoro:      # un giro alla volta: chi arriva dopo trova già pronte le schede del giro prima
        adesso = time.time()
        for k in [k for k, v in cinema.DETTAGLI.items() if k.startswith(("tmdb", "img:")) and adesso - v[0] > 60 * 86400]:
            cinema.DETTAGLI.pop(k, None)      # film non più in programma
        rotta = threading.Event()

        def uno(voce):
            chiavi, titoli, regie = voce
            v = cinema.DETTAGLI.get("tmdb1:" + chiavi[0])
            # Un film non trovato si ricerca ogni giorno: su TMDB può arrivare dopo.
            if rotta.is_set() or v and adesso - v[0] < (GIORNI if v[1] else 1) * 86400:
                return 0
            try:
                cinema.DETTAGLI["tmdb1:" + chiavi[0]] = [time.time(), _cerca(titoli, regie)]
                return 1
            except Exception as e:            # senza rete resta la scheda di prima
                if getattr(e, "code", None) == 401 and not rotta.is_set():
                    rotta.set()
                    print("TMDB: la chiave non è valida", flush=True)
                elif not rotta.is_set():
                    print("TMDB:", type(e).__name__, flush=True)
                return 0
        return sum(cinema._in_parallelo(uno, [f for f in film if f[0]], 4))
