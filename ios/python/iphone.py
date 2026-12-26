"""La parte solo iPhone: miniature con le librerie di iOS (modulo _iphone, in main.m) e server riaperto al ritorno."""

import _iphone
import immagini
import motore


def _riduci(dati):
    grigi, w, h = _iphone.riduci(dati, immagini.LATO)
    return list(grigi), w, h


def avvia(cartella, versione):
    return motore.avvia(cartella, versione, ".ipa", _riduci)


def primo_piano(si):
    if si:
        motore.riapri()
        motore.primo_piano(True)
    else:
        motore.primo_piano(False)
        motore.chiudi()
    return motore.porta()
