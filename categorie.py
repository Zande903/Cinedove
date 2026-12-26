"""Mette ogni film in uno o più gruppi: tipo (grande produzione, indipendente, tranquillo, classico), provenienza e genere.

Da dove viene la scelta, in ordine:
1. MANUALI, RITOCCHI e ORIGINI: film guardati uno per uno;
2. per gli altri: genere dichiarato dai cinema, genere e trama di TMDB, e Wikidata (dati liberi, CC0),
   che dà anche paese, anno e distributore;
3. è una grande produzione se Wikidata o TMDB nominano una grande casa, altrimenti è indipendente.
"""

import json
import re
import time
import unicodedata
import urllib.parse

import cinema

TIPI = {"grande": "Grandi produzioni", "indipendente": "Indipendenti", "tranquillo": "Tranquilli",
        "classico": "Grandi classici che tornano"}
PROVENIENZE = {"italiano": "Film italiani", "mondo": "Internazionali oltre Hollywood"}
GENERI = {"animazione": "Animazione", "avventura": "Avventura", "azione": "Azione", "comico": "Comico",
          "documentario": "Documentario", "fantascienza": "Fantascienza", "fantasy": "Fantasy", "giallo": "Giallo",
          "grottesco": "Grottesco", "guerra": "Guerra", "horror": "Horror", "misterioso": "Misterioso",
          "musical": "Musical", "noir": "Noir", "famiglia": "Per famiglie", "poliziesco": "Poliziesco",
          "psichedelico": "Psichedelico", "sentimentale": "Sentimentale", "storico": "Storico",
          "supereroi": "Supereroi", "thriller": "Thriller", "western": "Western"}
GEMMA = ""             # titolo normalizzato di un film da spingere per forza, per esempio "fjord"; vuoto = decide la critica
ANNI_CLASSICO = 15     # un film uscito da almeno 15 anni che torna in sala

# Come cinema e Wikidata chiamano ogni genere.
_NOMI_GENERI = {
    "animazione": {"animazione", "animation"}, "avventura": {"avventura"}, "azione": {"azione"},
    "comico": {"commedia", "comico"}, "documentario": {"documentario"}, "fantascienza": {"fantascienza", "sci-fi"},
    "fantasy": {"fantasy", "fantastico"}, "giallo": {"giallo"}, "grottesco": {"grottesco"}, "guerra": {"guerra"},
    "horror": {"horror"}, "misterioso": {"mistero", "mystery"}, "musical": {"musical", "musicale"}, "noir": {"noir"},
    "poliziesco": {"poliziesco", "crime"}, "sentimentale": {"sentimentale", "romance", "romantico"},
    "storico": {"storico", "storia"}, "supereroi": {"supereroi"}, "thriller": {"thriller"}, "western": {"western"}}
# Generi che le fonti non dichiarano quasi mai: si cercano nella trama.
_PAROLE_GENERI = {g: re.compile(p, re.I) for g, p in {
    "supereroi": r"superero|marvel|avengers|batman|superman|spider-?man|x-men", "grottesco": r"grottesc",
    "psichedelico": r"psichedelic|lisergic|allucinogen|allucinat", "noir": r"\bnoir\b", "western": r"\bwestern\b|cowboy",
    "sentimentale": r"stori[ae] d.amore|commedia romantica"}.items()}

# Chi distribuisce i film delle grandi case, internazionali e italiane.
_GRANDI = re.compile(r"disney|20th century|warner|universal|sony|paramount|eagle pictures|01 distribution|medusa"
                     r"|vision distribution|piperfilm|amazon|netflix", re.I)
# Dove Wikidata prende le medie della critica, e come le scrive.
_CRITICA = {"Rotten Tomatoes": ("Q105584", r"(\d{1,3})%"), "Metacritic": ("Q150248", r"(\d{1,3})/100")}
_PREMI = re.compile(r"palma d|leone d|orso d|oscar|golden globe|c[ée]sar|goya|bafta|gran premio|grand prix|giuria|david di donatello"
                    r"|european film|efa ", re.I)
_AGITATI = {"azione", "horror", "thriller", "guerra", "fantascienza", "crime", "giallo", "poliziesco", "noir", "avventura"}
_CALMI = {"commedia", "dramma", "drammatico", "sentimentale", "romance", "romantico", "documentario", "animazione",
          "biografico", "biografia", "musicale", "musical", "family", "famiglia", "fantastico"}
_PESANTI = re.compile(r"uccid|uccis|omicid|femminicid|assassin|sangu|stupr|violen|terror|incubo|mostr[oi]\b|guerra"
                      r"|suicid|strage|vendetta|rapit|scompar|killer|criminal", re.I)
_PER_TUTTI = re.compile(r"bambin|per tutta la famiglia|famiglie|cucciol", re.I)

# titolo normalizzato -> (tipi, generi)
MANUALI = {
    "avengers doomsday": ("grande", "azione avventura"),
    "dune parte tre": ("grande", "azione avventura"),
    "fjord": ("indipendente", ""),
    "salute": ("grande tranquillo", ""),
    "nella gioia e nel dolore": ("grande tranquillo", ""),
    "succedera questa notte": ("grande tranquillo", ""),
    "un talento per il crimine": ("indipendente", ""),
    "scrooge e gli spiriti del natale": ("grande", "avventura"),
    "se domani non torno": ("indipendente", ""),
    "la notte delle fragole": ("grande tranquillo", ""),
    "hexe il regno delle streghe": ("grande", "famiglia avventura"),
    "il corsetto": ("indipendente tranquillo", "famiglia"),
    "il re dei re la piu grande storia mai raccontata": ("indipendente tranquillo", "famiglia"),
    "bentornati al sud": ("grande tranquillo", ""),
    "jumanji open world": ("grande", "azione avventura famiglia"),
    "oceania": ("grande", "avventura famiglia"),
    "club kid": ("indipendente", ""),
    "storie parallele": ("indipendente", ""),
    "l essere amato": ("indipendente", ""),
    "coyote vs acme": ("", "famiglia"),
    "il caso marie claire": ("indipendente", ""),
    "mary anning cacciatrice di fossili": ("indipendente tranquillo", "famiglia avventura"),
    "wild horse nine": ("grande", ""),
    "il gatto col cappello": ("grande", "famiglia avventura"),
    "minions monsters": ("grande", "famiglia avventura"),
    "kiki consegne a domicilio": ("indipendente tranquillo", "famiglia avventura"),
    "jumpers un salto tra gli animali": ("grande", "famiglia avventura"),
    "i swear e piu forte di me": ("indipendente", ""),
    "coward": ("indipendente", ""),
    "shaun vita da pecora operazione z u c c a": ("indipendente", "famiglia avventura"),
    "in bruges la coscienza dell assassino": ("indipendente", ""),
    "aspettando il krampus": ("indipendente tranquillo", ""),
    "exit 8": ("indipendente", "horror"),
    "il canto della foresta": ("indipendente tranquillo", "famiglia"),
    "il divo": ("indipendente", ""),
    "il rumore delle cose nuove": ("grande", ""),
    "it ends": ("indipendente", "horror"),
    "l innocenza": ("indipendente", ""),
    "la gabbianella e il gatto": ("indipendente tranquillo", "famiglia avventura"),
    "la parola ai giurati": ("indipendente", ""),
    "look back": ("indipendente tranquillo", ""),
    "mad god": ("indipendente", "horror"),
    "un tranquillo funerale di famiglia": ("grande tranquillo", ""),
    "ti presento i fotter": ("grande tranquillo", ""),
    "werwulf": ("grande", "horror"),
    "rocky sono io": ("grande tranquillo", ""),
    "angry birds 3 terremoto in famiglia": ("grande", "famiglia avventura"),
    "vietato ai minorati": ("grande tranquillo", ""),
    "il fuoco che ti porti dentro": ("", ""),
    "bts world tour arirang in jakarta live viewing": ("evento", ""),
    "cambiare l acqua ai fiori": ("indipendente tranquillo", ""),
    "the debut la grande occasione": ("indipendente tranquillo", ""),
    "la venere elettrica": ("indipendente tranquillo", ""),
    "la bola negra": ("indipendente", ""),
    "dio ride": ("grande tranquillo", ""),
    "radio praga le onde della liberta": ("indipendente tranquillo", ""),
}


# Correzioni ai generi, film per film: "x" aggiunge, "-x" toglie.
RITOCCHI = {
    "avengers doomsday": "supereroi",
    "nella gioia e nel dolore": "sentimentale",
    "un talento per il crimine": "giallo thriller -poliziesco",
    "scrooge e gli spiriti del natale": "-comico",
    "il re dei re la piu grande storia mai raccontata": "storico animazione",
    "oceania": "musical fantasy -animazione -comico",
    "bts world tour arirang in jakarta live viewing": "-musical",
    "storie parallele": "misterioso",
    "il caso marie claire": "storico",
    "mary anning cacciatrice di fossili": "storico",
    "wild horse nine": "storico",
    "il gatto col cappello": "comico fantasy animazione",
    "minions monsters": "comico animazione",
    "kiki consegne a domicilio": "animazione fantasy",
    "coward": "storico sentimentale",
    "shaun vita da pecora operazione z u c c a": "animazione comico",
    "in bruges la coscienza dell assassino": "comico noir thriller grottesco",
    "il divo": "grottesco storico",
    "il rumore delle cose nuove": "-comico",
    "it ends": "misterioso -fantasy",
    "l innocenza": "misterioso",
    "la gabbianella e il gatto": "animazione",
    "la parola ai giurati": "giallo",
    "mad god": "animazione fantasy grottesco psichedelico",
    "la venere elettrica": "sentimentale comico",
    "the debut la grande occasione": "musical",
    "la bola negra": "storico sentimentale guerra",
    "angry birds 3 terremoto in famiglia": "animazione comico -fantascienza",
    "hexe il regno delle streghe": "animazione comico fantasy",
    "jumpers un salto tra gli animali": "animazione comico -fantascienza",
    "jumanji open world": "comico fantasy",
    "coyote vs acme": "animazione comico",
    "salute": "comico",
    "vietato ai minorati": "comico",
    "dio ride": "comico",
    "un tranquillo funerale di famiglia": "comico grottesco",
    "exit 8": "thriller",
}

# Paese e anno dei film che Wikidata non trova con il titolo usato dai cinema.
ORIGINI = {
    "l essere amato": (["Spagna"], 2026),
    "in bruges la coscienza dell assassino": (["Regno Unito", "USA"], 2008),
    "l innocenza": (["Giappone"], 2023),
    "werwulf": (["USA"], 2026),
    "nella gioia e nel dolore": (["Italia"], 2026),
    "salute": (["Italia"], 2026),
    "oceania": (["USA"], 2026),
    "cambiare l acqua ai fiori": (["Francia"], 2026),
    "shaun vita da pecora operazione z u c c a": (["Regno Unito"], 2026),
    "exit 8": (["Giappone"], 2025),
    "il rumore delle cose nuove": (["Italia"], 2026),
    "un tranquillo funerale di famiglia": (["Italia"], 2026),
    "i swear e piu forte di me": (["Regno Unito"], 2025),
    "un talento per il crimine": (["Regno Unito"], 2026),
    "la venere elettrica": (["Francia"], 2026),
    "la bola negra": (["Spagna"], 2026),
    "vietato ai minorati": (["Italia"], 2026),
    "dio ride": (["Italia"], 2026),
    "radio praga le onde della liberta": (["Repubblica Ceca"], 2026),
    "look back": (["Giappone"], 2026),
}


def _semplice(t):
    t = "".join(c for c in unicodedata.normalize("NFKD", t.lower()) if not unicodedata.combining(c))
    return re.findall(r"[a-z]+", t)


def _wikidata(**parametri):
    return json.loads(cinema._apri("https://www.wikidata.org/w/api.php?" + urllib.parse.urlencode({**parametri, "format": "json"})))


def _generi_wikidata(nome):
    """"film commedia drammatica" -> i nomi di genere che contiene, scritti come li scrivono i cinema."""
    parole = set(re.findall(r"[a-zà-ù-]+", nome.lower()))
    return parole & (set().union(*_NOMI_GENERI.values()) | _AGITATI | _CALMI)


def _voti(voce):
    """Le medie della critica riportate da Wikidata: {"Rotten Tomatoes": 91, "Metacritic": 78}, da 0 a 100."""
    voti = {}
    for c in voce.get("claims", {}).get("P444", []):
        chi = {q.get("datavalue", {}).get("value", {}).get("id") for q in c.get("qualifiers", {}).get("P447", [])}
        for sito, (id_, forma) in _CRITICA.items():
            if id_ in chi and (m := re.fullmatch(forma, str(c["mainsnak"].get("datavalue", {}).get("value", "")).strip())):
                voti[sito] = int(m.group(1))
    return {s: voti[s] for s in _CRITICA if s in voti}


def gemme(film):
    """I film indipendenti recenti più apprezzati dalla critica, dal migliore: sono quelli da spingere accanto a Ciaki."""
    trovate = []
    for f in film:
        scheda = _scheda(f["chiavi"])
        voti, premio = scheda.get("voti") or {}, next((p for p in scheda.get("premi") or [] if _PREMI.search(p)), "")
        scelta = GEMMA in f["chiavi"]
        nuova = (f["anno"] or 0) >= time.localtime().tm_year - 2
        media = sum(voti.values()) / len(voti) if voti else 0
        # I film per famiglie arrivano già a tutti con le loro serie famose: qui si dà spazio agli altri.
        if scelta or ("indipendente" in f["tipi"] and "famiglia" not in f["generi"] and nuova and media >= 70):
            trovate.append(((scelta, media + (5 if premio else 0)), {"film": f["id"], "voti": voti, "premio": premio}))
    return [g for _, g in sorted(trovate, key=lambda x: x[0], reverse=True)]


def _da_wikidata(titolo, regia):
    """Paesi, anno, generi e distributori. Vale solo se coincide il cognome di un regista: i titoli si ripetono."""
    cognomi = {_semplice(r)[-1] for r in regia.split(",") if _semplice(r)}
    if not cognomi:
        return {}
    ids = [x["title"] for x in _wikidata(action="query", list="search", srsearch=titolo, srlimit=8)["query"]["search"]]
    if not ids:
        return {}
    voci = _wikidata(action="wbgetentities", ids="|".join(ids), props="claims")["entities"]

    def valori(v, p):
        return [d for c in v.get("claims", {}).get(p, []) if (d := c["mainsnak"].get("datavalue", {}).get("value"))]
    film = [v for v in (voci[i] for i in ids) if valori(v, "P57") and valori(v, "P577")]
    if not film:
        return {}
    nomi = {x["id"] for v in film for p in ("P57", "P495", "P136", "P750", "P166") for x in valori(v, p)}
    ordinati, nomi = sorted(nomi), {}
    for i in range(0, len(ordinati), 50):      # al massimo 50 voci per richiesta
        nomi.update((k, v.get("labels", {})) for k, v in _wikidata(
            action="wbgetentities", ids="|".join(ordinati[i:i + 50]), props="labels", languages="it|en|mul")["entities"].items())

    def nome(x):
        e = nomi.get(x["id"], {})
        return next((e[k]["value"] for k in ("it", "mul", "en") if k in e), "")
    for v in film:
        if any(cognomi & set(_semplice(nome(r))) for r in valori(v, "P57")):
            return {"paesi": [n for x in valori(v, "P495") if (n := nome(x))],
                    "generi": sorted({g for x in valori(v, "P136") for g in _generi_wikidata(nome(x))}),
                    "distributori": [n for x in valori(v, "P750") if (n := nome(x))],
                    "anno": min(int(d["time"][1:5]) for d in valori(v, "P577")),
                    "voti": _voti(v), "premi": [n for x in valori(v, "P166") if (n := nome(x))]}
    return {}


def _scheda(chiavi):
    return next((v[1] for k in chiavi if (v := cinema.DETTAGLI.get("wd3:" + k)) and v[1]), {})


def cerca_mancanti(film):
    """film: liste (titoli normalizzati, regia), una per film. Ogni ricerca si ripete al massimo ogni 10 giorni."""
    for vecchia in [k for k in cinema.DETTAGLI if k.startswith(("mymovies", "mm:", "mm2:", "wd:", "wd2:"))]:
        del cinema.DETTAGLI[vecchia]      # formati e fonti di prima
    for chiavi, regia in film:
        if chiavi:
            cinema._dettagli("wd3:" + chiavi[0], 10, lambda: _da_wikidata(chiavi[0], regia))


def classifica(chiavi, generi, tmdb):
    """`tmdb` è la scheda di tmdb.py, anche vuota. Restituisce tipi, provenienza, generi, paesi, anno, evento."""
    scheda, trama = _scheda(chiavi), tmdb.get("trama", "")
    distributori = [*scheda.get("distributori", []), *tmdb.get("case", [])]
    paesi, anno = next((ORIGINI[k] for k in chiavi if k in ORIGINI), None) or (
        scheda.get("paesi") or tmdb.get("paesi") or [], scheda.get("anno") or tmdb.get("anno"))
    paesi = ["USA" if p.lower().startswith("stati uniti") else p for p in paesi]
    manuale = next((MANUALI[k] for k in chiavi if k in MANUALI), None)
    tutti = {g.strip().lower() for g in [*generi, *scheda.get("generi", []), *tmdb.get("generi", [])] if g.strip()}

    # Generi dichiarati dalle fonti, poi quelli che si capiscono dalla trama.
    gen = {g for g, nomi in _NOMI_GENERI.items() if tutti & nomi}
    gen |= {g for g, parole in _PAROLE_GENERI.items() if parole.search(trama)}
    if manuale:
        tipi = set(manuale[0].split())
        gen = gen - {"azione", "famiglia", "horror", "avventura"} | set(manuale[1].split())
    else:
        if tutti & {"family", "famiglia", "per famiglie", "animazione"} and "horror" not in tutti \
                or _PER_TUTTI.search(trama) and tutti & {"fantasy", "commedia", "avventura"}:
            gen.add("famiglia")
        tipi = set()
        if tutti & _CALMI and not tutti & _AGITATI and not _PESANTI.search(trama):
            tipi.add("tranquillo")
    for voce in next((RITOCCHI[k] for k in chiavi if k in RITOCCHI), "").split():
        gen.discard(voce[1:]) if voce[0] == "-" else gen.add(voce)

    # Wikidata elenca i distributori di tutto il mondo: vale solo per riconoscere una grande casa.
    if manuale is None and any(_GRANDI.search(d) for d in distributori):
        tipi.add("grande")
    elif not tipi & {"grande", "indipendente", "evento"}:
        tipi.add("indipendente")
    if anno and time.localtime().tm_year - anno >= ANNI_CLASSICO and "evento" not in tipi:
        tipi.add("classico")

    # Conta il primo paese, quello principale. Un film fatto con gli USA da una grande casa resta Hollywood.
    provenienza = []
    if paesi and paesi[0] == "Italia":
        provenienza = ["italiano"]
    elif paesi and paesi[0] != "USA" and not ("USA" in paesi and "grande" in tipi):
        provenienza = ["mondo"]
    return {"tipi": [t for t in TIPI if t in tipi], "provenienza": provenienza, "generi": [g for g in GENERI if g in gen],
            "paesi": paesi, "anno": anno, "evento": "evento" in tipi}
