"""Locandine e trailer.

Le locandine arrivano da TMDB (tmdb.py), che spesso ne ha più copie quasi uguali: qui si riconoscono, per mostrarne una sola.

Ogni immagine si scarica una volta, si riduce a una miniatura 16x16 in grigio e si conserva solo quella.
La riduzione usa `sips`, già presente su ogni Mac; dove manca si tengono tutte le immagini.
"""

import os
import shutil
import subprocess
import tempfile
import urllib.parse
import urllib.request

import cinema

LATO = 16
SOGLIA = 0.80     # somiglianza (correlazione) oltre la quale due immagini sono la stessa


def _riduci_mac(dati):
    """(256 valori di grigio, larghezza, altezza) dell'immagine."""
    with tempfile.TemporaryDirectory() as d:
        a, b = os.path.join(d, "a"), os.path.join(d, "b.bmp")
        with open(a, "wb") as f:
            f.write(dati)
        misure = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", a], capture_output=True, text=True, timeout=20).stdout
        w, h = (int(r.split(":")[1]) for r in misure.splitlines() if "pixel" in r)
        subprocess.run(["sips", "-s", "format", "bmp", "-z", str(LATO), str(LATO), a, "--out", b],
                       capture_output=True, check=True, timeout=20)
        with open(b, "rb") as f:
            bmp = f.read()
    inizio, passo = int.from_bytes(bmp[10:14], "little"), int.from_bytes(bmp[28:30], "little") // 8
    sottosopra = int.from_bytes(bmp[22:26], "little", signed=True) > 0
    riga = (LATO * passo + 3) // 4 * 4
    grigi = []
    for y in range(LATO):
        r = inizio + (LATO - 1 - y if sottosopra else y) * riga
        grigi += [sum(bmp[r + x * passo:r + x * passo + 3]) // 3 for x in range(LATO)]
    return grigi, w, h


# Su Android telefono.py mette qui la sua versione. None = confronto non disponibile.
riduci = _riduci_mac if shutil.which("sips") else None
IN_ANTICIPO = True     # sul telefono no: si scaricano solo le immagini dei film aperti


def _miniatura(url):
    grigi, w, h = riduci(cinema._scarica(urllib.parse.quote(url, safe=":/?&=%#+,;@")))
    return {"grigi": grigi, "forma": round(w / h, 2), "largo": w}


def originale(url):
    """(dati, tipo) della locandina com'è su TMDB: la pagina ne ricava anche i colori della sala."""
    req = urllib.request.Request(urllib.parse.quote(url, safe=":/?&=%#+,;@"), headers={"User-Agent": cinema.UA})
    with urllib.request.urlopen(req, timeout=12, context=cinema._SSL) as r:
        tipo, dati = r.headers.get_content_type(), r.read(12_000_000)
    return (dati, tipo) if tipo in ("image/jpeg", "image/png", "image/webp", "image/avif", "image/gif") else None


def leggi(urls):
    if riduci:
        cinema._in_parallelo(lambda u: cinema._dettagli("img:" + u, 30, lambda: _miniatura(u)), urls)


def _uguali(a, b):
    if (a["forma"] > 1) != (b["forma"] > 1):
        return False
    x, y = a["grigi"], b["grigi"]
    mx, my = sum(x) / len(x), sum(y) / len(y)
    sopra = sum((p - mx) * (q - my) for p, q in zip(x, y))
    sotto = (sum((p - mx) ** 2 for p in x) * sum((q - my) ** 2 for q in y)) ** .5
    return sotto > 0 and sopra / sotto > SOGLIA


def diverse(urls):
    """Toglie i doppioni; di due copie uguali tiene quella più grande, al posto della prima."""
    out = []
    for u in dict.fromkeys(u for u in urls if u):
        m = (cinema.DETTAGLI.get("img:" + u) or [0, None])[1]
        gemella = next((i for i, (_, n) in enumerate(out) if m and n and _uguali(m, n)), None)
        if gemella is None:
            out.append((u, m))
        elif m["largo"] > out[gemella][1]["largo"]:
            out[gemella] = (u, m)
    return [u for u, _ in out]


# ---------------------------------------------------------------- trailer

def leggi_titoli_video(urls):
    """Titolo dei video indicati dai cinema, dal servizio pubblico oEmbed di YouTube."""
    for u in urls:
        cinema._dettagli("yt:" + u, 30, lambda: cinema._json(
            "https://www.youtube.com/oembed?format=json&url=" + urllib.parse.quote(u, safe=""), tentativi=1)["title"])


def trailer_giusto(urls, titoli, chiave):
    """Il primo video il cui titolo parla davvero di questo film: a volte un cinema collega quello sbagliato."""
    for u in urls:
        video = set(chiave((cinema.DETTAGLI.get("yt:" + u) or [0, ""])[1] or "").split())
        for t in titoli:
            parole = [w for w in chiave(t).split() if len(w) > 2] or chiave(t).split()
            if video and parole and sum(w in video for w in parole) / len(parole) >= 0.6:
                return u
    return ""
