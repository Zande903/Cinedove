"""La parte solo Android: miniature con le librerie del telefono. Il resto è in motore.py."""

from motore import avvia as _avvia, primo_piano  # noqa: F401 (primo_piano lo chiama MainActivity)


def _riduci(dati):
    """Come `sips` sul Mac: miniatura 16x16 in grigio, fatta con le librerie di Android."""
    from android.graphics import Bitmap, BitmapFactory
    from java import jarray, jbyte, jint
    import immagini

    lato = immagini.LATO
    byte = jarray(jbyte)(dati)
    misure = BitmapFactory.Options()
    misure.inJustDecodeBounds = True
    BitmapFactory.decodeByteArray(byte, 0, len(dati), misure)
    w, h = misure.outWidth, misure.outHeight
    if w <= 0 or h <= 0:
        raise ValueError("immagine non leggibile")
    scelta = BitmapFactory.Options()
    scelta.inSampleSize = max(1, min(w, h) // 128)
    img = BitmapFactory.decodeByteArray(byte, 0, len(dati), scelta)
    while min(img.getWidth(), img.getHeight()) > lato * 2:   # a passi, per una media corretta
        img = Bitmap.createScaledBitmap(img, max(lato, img.getWidth() // 2), max(lato, img.getHeight() // 2), True)
    img = Bitmap.createScaledBitmap(img, lato, lato, True)
    punti = jarray(jint)(lato * lato)
    img.getPixels(punti, 0, lato, 0, 0, lato, lato)
    return [((p >> 16 & 255) + (p >> 8 & 255) + (p & 255)) // 3 for p in punti], w, h


def avvia(cartella, versione):
    return _avvia(cartella, versione, ".apk", _riduci)
