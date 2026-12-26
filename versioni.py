"""Avvisa quando su GitHub c'è una versione dell'app più nuova di quella installata."""

import json
import re
import time

REPO = "Zande903/Cinedove"           # deve essere pubblico, altrimenti nessun avviso
OGNI = 3600                          # al massimo un controllo all'ora

installata = ""
FILE = ".apk"                        # su iPhone ".ipa"
_ultimo = 0
_nuova = None
_in_corso = False


def numeri(v):
    """"v1.10" -> (1, 10); None se non è un numero di versione."""
    m = re.fullmatch(r"\s*v?\s*(\d+(?:\.\d+)*)\s*", v or "", re.I)
    if not m:
        return None
    n = [int(x) for x in m.group(1).split(".")]
    while n and n[-1] == 0:
        n.pop()                      # 1.0 e 1 sono la stessa versione
    return tuple(n)


def scegli(rilascio, attuale):
    """{"versione", "link"} se il rilascio è più nuovo e contiene un file per questo telefono, preso da questo repository."""
    nuova, ora = numeri(rilascio.get("tag_name")), numeri(attuale)
    if nuova is None or ora is None or nuova <= ora:
        return None
    for f in rilascio.get("assets") or []:
        link = f.get("browser_download_url") or ""
        if link.lower().endswith(FILE) and link.lower().startswith(f"https://github.com/{REPO}/releases/download/".lower()):
            return {"versione": rilascio["tag_name"].strip().lstrip("vV").strip(), "link": link, "iphone": FILE == ".ipa"}
    return None


def controlla():
    global _ultimo, _nuova, _in_corso
    if time.time() - _ultimo < OGNI:
        return
    precedente, _ultimo = _ultimo, time.time()
    _in_corso = True
    import cinema
    try:
        _nuova = scegli(json.loads(cinema._apri(f"https://api.github.com/repos/{REPO}/releases/latest", tentativi=1)), installata)
    except Exception as e:           # senza rete, o nessuna versione pubblicata: si riprova alla prossima apertura
        _ultimo = precedente
        print("aggiornamenti:", type(e).__name__, e, flush=True)
    finally:
        _in_corso = False


def nuova():
    """L'avviso da mostrare; {"attesa": True} mentre il controllo è in corso."""
    return _nuova or ({"attesa": True} if _in_corso else None)
