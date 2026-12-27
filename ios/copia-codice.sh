#!/bin/sh
# Eseguito da Xcode: mette nell'app lo stesso codice della versione per computer, Python, certificati e fuso orario.
set -e
: "${EXPANDED_CODE_SIGN_IDENTITY:=-}"
export EXPANDED_CODE_SIGN_IDENTITY
[ -d "$PROJECT_DIR/Python.xcframework" ] || { echo "error: manca Python per iOS: esegui prima ios/prepara.sh"; exit 1; }
. "$PROJECT_DIR/Python.xcframework/build/utils.sh"
D="$CODESIGNING_FOLDER_PATH"
rm -rf "$D/app" "$D/zone"
mkdir -p "$D/app" "$D/zone/Europe"
cp "$PROJECT_DIR"/../*.py "$PROJECT_DIR/../index.html" "$PROJECT_DIR"/python/*.py "$D/app/"
cp -R "$PROJECT_DIR/../scena" "$D/app/"
for f in chiave-tmdb.txt tmdb.svg; do [ ! -f "$PROJECT_DIR/../$f" ] || install -m 644 "$PROJECT_DIR/../$f" "$D/app/"; done   # 644: su iPhone il file deve poterlo leggere l'app
cp /etc/ssl/cert.pem "$D/cert.pem"
cp /usr/share/zoneinfo/Europe/Rome "$D/zone/Europe/Rome"
install_stdlib Python.xcframework
L=$(ls -d "$D"/python/lib/python3.*)
rm -rf "$L/test" "$L/idlelib" "$L/tkinter" "$L/turtledemo" "$L/ensurepip" "$L/pydoc_data" "$L"/lib-dynload/_test* "$L"/lib-dynload/_ctypes_test* "$L"/lib-dynload/xx*
process_dylibs Python.xcframework "python/lib/$(basename "$L")/lib-dynload"
