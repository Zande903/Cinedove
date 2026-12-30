"""Crea la versione web di Cinedove: una cartella di file fermi, da pubblicare su GitHub Pages.

Uso:  python3 web/crea.py [cartella]        (di solito `sito`)

Nell'app è il telefono a leggere i cinema. Qui lo fa questo programma, circa ogni ora, e la pagina legge
il risultato da `programma.json`. La pagina è la stessa `index.html`: cambiano solo i punti scritti qui sotto.
"""

import json
import os
import re
import shutil
import sys
import time

WEB = os.path.dirname(os.path.abspath(__file__))
QUI = os.path.dirname(WEB)
os.environ.setdefault("CINEMA_DATI", os.path.join(WEB, "dati"))
sys.path.insert(0, QUI)
import app  # noqa: E402
import cinema  # noqa: E402
import immagini  # noqa: E402
import tmdb  # noqa: E402

# Per togliere un cinema dalla versione web basta cancellarlo da qui.
CINEMA_WEB = ["portoastra", "multiastra", "lux", "rex", "esperia"]

LOCANDINA = re.compile(r'"/api/locandina\?film=" \+ encodeURIComponent\(([\w\[\]]+(?:\.f)?)\.id\)')
CAMBI = [   # (testo in index.html, quante volte c'è, testo nella versione web)
    ('<img src="/api/locandina?film=${encodeURIComponent(f.id)}" alt="">', 1, '<img src="${esc(f.locandina)}" crossorigin="anonymous" referrerpolicy="no-referrer" alt="">'),
    ('im.referrerPolicy = "no-referrer";', 2, 'im.referrerPolicy = "no-referrer"; im.crossOrigin = "anonymous";'),
    ('<div id="tre" aria-hidden="true"><img alt=""><img alt=""><img alt=""></div>', 1,
     '<div id="tre" aria-hidden="true">' + '<img alt="" crossorigin="anonymous" referrerpolicy="no-referrer">' * 3 + "</div>"),
    ('<div class="mini"><img alt=""></div>', 1, '<div class="mini"><img alt="" crossorigin="anonymous" referrerpolicy="no-referrer"></div>'),
    ('`<img src="${u}" alt="${i ?', 1, '`<img crossorigin="anonymous" src="${u}" alt="${i ?'),
    ('"/tmdb.svg"', 1, '"tmdb.svg"'),
    # i posti si leggono insieme agli orari: il controllo al momento lo può fare solo la biglietteria
    ('const serve = dati.cinema', 1, 'const serve = false && dati.cinema'),
    ('`Controllato alle ${ora(s.posti_ora * 1000)}.`', 1, '`Posti letti alle ${ora(s.posti_ora * 1000)}: per il numero di adesso apri la biglietteria.`'),
    ('"Posti non verificabili ora"', 1, '"Posti da vedere sul sito"'),
    ("leggo i posti…", 2, "vedi sito"),
    ('"controlla posti"', 2, '"vedi sito"'),
    (". Leggo i posti che mancano…", 1, ". Per gli altri i posti si vedono sul sito"),
    ("L'app non risponde: riavvia Cinedove.", 1, "Non riesco a leggere gli orari: controlla la connessione."),
]

TESTA = """<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="icona-180.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Cinedove">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<meta name="robots" content="noindex">
<meta name="description" content="Che film ci sono a Padova, dove e quando: Porto Astra, MultiAstra, Lux, Rex ed Esperia.">
<style>@media (pointer: coarse) { #pila:focus-visible, #esito:focus-visible, #chiudi:focus-visible { outline: none !important; } }
@media (display-mode: standalone) { .passo.passo { height: 100lvh; } }</style>
"""


def pagina():
    with open(os.path.join(QUI, "index.html"), encoding="utf-8") as f:
        p = f.read()
    for prima, volte, dopo in CAMBI:
        if p.count(prima) != volte:
            raise SystemExit(f"index.html è cambiato: {p.count(prima)} volte invece di {volte}: {prima[:70]}")
        p = p.replace(prima, dopo)
    p, n = LOCANDINA.subn(r"\1.locandina", p)
    if n != 3 or "/api/locandina" in p:
        raise SystemExit("index.html è cambiato: controllare le locandine")
    p = p.replace("<title>", TESTA + "<title>", 1)
    inizio = '<script>\nconst $ = id =>'
    if p.count(inizio) != 1 or p.count("requestAnimationFrame(quadro);\ncarica();\n</script>") != 1:
        raise SystemExit("index.html è cambiato: controllare gli script")
    p = p.replace(inizio, '<script src="ponte.js"></script>\n' + inizio)
    return p.replace("requestAnimationFrame(quadro);\ncarica();\n</script>",
                     'requestAnimationFrame(quadro);\n</script>\n<script src="casa.js"></script>\n<script>carica();</script>')


def leggi():
    for d in (cinema.LETTORI, cinema.POSTI, cinema.CINEMA):
        for n in [n for n in d if n not in CINEMA_WEB]:
            del d[n]
    for n in [n for n in app.stato["cinema"] if n not in CINEMA_WEB]:
        del app.stato["cinema"][n]
    cinema._in_parallelo(app._leggi_cinema, list(cinema.LETTORI))
    app._salva()
    app._leggi_tmdb()
    app._leggi_contorno()
    app._leggi_tutti_i_posti()
    app._salva()


def riduci(dati):
    """Miniatura per scartare le locandine quasi uguali, dove non c'è `sips`."""
    import io
    from PIL import Image
    im = Image.open(io.BytesIO(dati))
    return list(im.convert("L").resize((immagini.LATO, immagini.LATO)).tobytes()), im.width, im.height


def main():
    sito = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(QUI, "sito"))
    html = pagina()              # prima la pagina: se non torna, inutile disturbare i cinema
    if not immagini.riduci:
        try:
            import PIL  # noqa: F401
            immagini.riduci = riduci
        except ImportError:
            pass
    app._carica()
    if "--senza-leggere" not in sys.argv:
        leggi()
    p = app.programma()
    if not p["spettacoli"]:
        raise SystemExit("Nessuno spettacolo letto: il sito resta com'è.")
    p.update(in_corso=False, tmdb_in_corso=False, app_nuova=None, versione="web")
    os.makedirs(sito, exist_ok=True)
    for f in ("ponte.js", "casa.js", "sw.js", "manifest.webmanifest", "icona-180.png", "icona-512.png"):
        shutil.copy(os.path.join(WEB, f), sito)
    shutil.copy(app.LOGO_TMDB, sito)
    if os.path.isdir(os.path.join(QUI, "scena")):   # le immagini del teatro
        shutil.copytree(os.path.join(QUI, "scena"), os.path.join(sito, "scena"), dirs_exist_ok=True)
    with open(os.path.join(sito, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    testo = json.dumps(p, ensure_ascii=False, separators=(",", ":"))
    chiave = tmdb.chiave()
    if chiave and (chiave in testo or chiave in html):
        raise SystemExit("La chiave TMDB non deve finire nel sito.")
    with open(os.path.join(sito, "programma.json"), "w", encoding="utf-8") as f:
        f.write(testo)
    for n, c in p["cinema"].items():
        quanti = sum(s["cinema"] == n for s in p["spettacoli"])
        print(f"{c['nome']}: {quanti} spettacoli" + (" (il sito non ha risposto)" if c["errore"] else ""))
    print(f"Creato {sito}, {len(testo) // 1024} KB di orari, {time.strftime('%H:%M')}")


if __name__ == "__main__":
    main()
