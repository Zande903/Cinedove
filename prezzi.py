"""Prezzi "a partire da" e sconti studenti, calcolati per il giorno dello spettacolo.

Gli importi si rileggono una volta al giorno dalle pagine dei cinema; se una pagina cambia
forma restano quelli scritti qui sotto (verificati il 22/12/2026). Le regole su quali giorni
valgono sono invece scritte in `prezzo()`: se un cinema le cambia vanno aggiornate a mano.
"""

import re
from datetime import date, datetime, timedelta

import cinema

_N = r"(\d{1,2}(?:,\d\d)?)"
# cinema -> (pagina, {voce: (cosa cercare nel testo, importo noto)})
LISTINI = {
    "portoastra": ("https://portoastra.it/info-e-costi/", {
        "intero": (_N + r" € INTERO(?! VEN| MENO)", 9), "weekend": (_N + r" € INTERO VEN", 9.5),
        "studenti": (_N + r" € RIDOTTO STUDENTI \(", 5), "marmer": (_N + r" € MARTED", 6.5),
        "domsera": (_N + r" € DOMENICA ULTIMO", 6.5),
        "intero3d": (r"film in digitale 3D.*?(?<!\d)" + _N + r" € INTERO", 10), "studenti3d": (_N + r" € RIDOTTO STUDENTI UNIV", 8)}),
    "multiastra": ("https://multiastra.it/info-e-costi/", {
        "intero": (r"Biglietto intero Sempre " + _N, 7.5), "studenti": (r"Ridotto studenti Dal Lun[^€]*? " + _N + " €", 4.5),
        "martedi": (r"I marted\S+ al MultiAstra a " + _N, 4)}),
    "lux": ("https://www.movieconnection.it/lux-info/", {
        "intero": (r"intero € ?" + _N, 7), "studenti": (r"e studenti € ?" + _N, 6),
        "martedi": (r"speciale marted\S+ € ?" + _N, 4)}),
    "rex": ("https://www.cinemarex.it/prezzi", {
        "intero": (r"Ordinario Intero " + _N, 6.5), "studenti": (r"Ordinario.*?student\* e under 14 " + _N, 5.5),
        "studentivos": (r"Solo student\* " + _N, 4.5), "martedi": (r"Biglietto unico " + _N, 4),
        "cineforum": (r"Biglietto singolo " + _N, 7.5)}),
}
# Quando vale lo sconto studenti e cosa serve. Vuoto = il cinema non ne dichiara uno.
STUDENTI = {
    "portoastra": ("lun–ven", "Dal lunedì al venerdì, esclusi festivi e prefestivi (film in 3D: fino al giovedì). Serve Carta Giovani, badge o libretto universitario."),
    "multiastra": ("lun–gio", "Dal lunedì al giovedì, esclusi festivi e prefestivi."),
    "lux": ("", ""), "rex": ("", "Esclusi gli eventi speciali."),
}
# Eccezioni che dal calendario non si possono capire.
NOTE = {
    "portoastra": "Martedì e mercoledì il prezzo ridotto non vale per eventi, anteprime e film al primo giorno. Online 0,50 € in più.",
    "lux": "Le rassegne infrasettimanali possono costare meno.",
    "rex": "Eventi speciali esclusi. Online si aggiunge la prevendita.",
}
_FISSE = {(1, 1), (6, 1), (25, 4), (1, 5), (2, 6), (13, 6), (15, 8), (4, 10), (1, 11), (8, 12), (25, 12), (26, 12)}


def _pasqua(a):
    g, c = a % 19, a // 100
    h = (c - c // 4 - (8 * c + 13) // 25 + 19 * g + 15) % 30
    i = h - h // 28 * (1 - 29 // (h + 1) * ((21 - g) // 11))
    j = (a + a // 4 + i + 2 - c + c // 4) % 7
    n = i - j
    m = 3 + (n + 40) // 44
    return date(a, m, n + 28 - 31 * (m // 4))


def festivo(d):
    return d.weekday() == 6 or (d.day, d.month) in _FISSE or d == _pasqua(d.year) + timedelta(days=1)


def feriale(d):
    """Né festivo né prefestivo: quasi tutti gli sconti valgono solo in questi giorni."""
    return not festivo(d) and not festivo(d + timedelta(days=1))


def _numero(s):
    return float(s.replace(",", "."))


def testo_listino(p):
    # Al Porto Astra le cifre sono contatori animati: il valore vero sta nell'attributo "to".
    p = re.sub(r'(?s)data-x-element-counter="\{&quot;to&quot;:&quot;(\d+)&quot;.*?class="number">0<', r'><b>\1<', p)
    return re.sub(r"(\d) (,\d\d)", r"\1\2", cinema._testo(re.sub(r"(?s)<(script|style).*?</\1>|<!--.*?-->", " ", p)))


def _rileggi(nome):
    url, voci = LISTINI[nome]
    t = testo_listino(cinema._apri(url))
    out, perse = {}, []
    for voce, (regola, noto) in voci.items():
        m = re.search(regola, t)
        n = _numero(m.group(1)) if m else None
        if n and 2 <= n <= 30:
            out[voce] = n
        else:
            perse.append(voce)
    if perse:
        print(f"prezzi {nome}: non trovo {', '.join(perse)}, uso gli importi noti", flush=True)
    return out


def leggi_listini():
    for nome in LISTINI:
        cinema._dettagli("listino:" + nome, 1, lambda: _rileggi(nome))


def listino(nome):
    noti = {v: n for v, (_, n) in LISTINI[nome][1].items()}
    return {**noti, **(cinema.DETTAGLI.get("listino:" + nome) or [0, {}])[1]}


def _martedi(nome):
    """La promozione del martedì vale finché il cinema la pubblica: se dalla pagina sparisce, niente sconto."""
    letto = (cinema.DETTAGLI.get("listino:" + nome) or [0, {}])[1]
    return not letto or "martedi" in letto


def prezzo(s):
    """(prezzo da, prezzo studenti) per lo spettacolo; None dove il cinema non lo dice."""
    if s["cinema"] not in LISTINI:
        return s.get("prezzo"), None
    L, d = listino(s["cinema"]), datetime.strptime(s["giorno"], "%Y-%m-%d").date()
    g, fer, tred = d.weekday(), feriale(d), "3D" in s["etichette"]
    if s["cinema"] == "portoastra":
        if tred:
            return L["intero3d"], L["studenti3d"] if fer and g < 4 else None
        base = L["marmer"] if fer and g in (1, 2) else L["domsera"] if g == 6 and s["ora"] >= "21:00" \
            else L["intero"] if fer and g < 4 else L["weekend"]
        return base, L["studenti"] if fer and g < 5 else None
    if s["cinema"] == "multiastra":
        if g == 1 and fer and _martedi("multiastra"):
            return L["martedi"], None      # prezzo unico, già sotto la tariffa studenti
        return L["intero"], L["studenti"] if fer and g < 4 else None
    if s["cinema"] == "lux":
        return (L["martedi"], None) if g == 1 and _martedi("lux") else (L["intero"], L["studenti"])
    if "Cineforum" in s["etichette"]:
        return L["cineforum"], None
    if g == 1 and _martedi("rex"):
        return L["martedi"], None
    return L["intero"], L["studentivos"] if g == 0 and s["vos"] else L["studenti"]
