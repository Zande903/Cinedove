"""Avvia Cinedove dentro un telefono, Android o iPhone: stesso codice del computer, dati nella memoria dell'app."""

import os
import threading
from http.server import ThreadingHTTPServer

_server = None


def _apri_server(voluta):
    """La porta resta la stessa, così la pagina ritrova le preferenze; se è occupata ne va bene un'altra."""
    global _server
    import app
    try:
        _server = ThreadingHTTPServer(("127.0.0.1", voluta), app.Gestore)
    except OSError:
        _server = ThreadingHTTPServer(("127.0.0.1", 0), app.Gestore)
    threading.Thread(target=_server.serve_forever, daemon=True).start()


def porta():
    return _server.server_address[1]


def chiudi():
    """iPhone toglie le connessioni alle app sospese: meglio chiudere prima e riaprire al ritorno."""
    _server.shutdown()
    _server.server_close()


def riapri():
    if _server.socket.fileno() == -1:
        _apri_server(porta())


def avvia(cartella, versione, file, riduci=None):
    """`file` è il tipo di file da cercare tra le versioni pubblicate; `riduci` fa le miniature delle locandine."""
    if _server:
        return porta()
    os.environ["CINEMA_DATI"] = os.path.join(cartella, "dati")
    import app
    import immagini
    import versioni
    immagini.riduci, immagini.IN_ANTICIPO = riduci, False
    versioni.installata, versioni.FILE, app.versione_nuova, app.versione = versione, file, versioni.nuova, versione
    app._carica()
    _apri_server(8765)
    for lavoro in (app.ciclo, app._leggi_tmdb, app._leggi_contorno, versioni.controlla):
        threading.Thread(target=lavoro, daemon=True).start()
    return porta()


def primo_piano(si):
    import app
    if si:
        app.riprendi()
        import versioni
        versioni.controlla()
    else:
        app.in_pausa.set()
        app._salva()   # il telefono può chiudere l'app in qualsiasi momento
