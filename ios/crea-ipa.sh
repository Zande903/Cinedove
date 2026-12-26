#!/bin/sh
# Crea Cinedove.ipa non firmato: lo firma chi lo installa, per esempio con AltStore o Sideloadly.
set -e
cd "$(dirname "$0")"
T=$(mktemp -d)
xcodebuild -project Cinedove.xcodeproj -scheme Cinedove -configuration Release -sdk iphoneos \
  -derivedDataPath "$T/d" CODE_SIGNING_ALLOWED=NO GCC_GENERATE_DEBUGGING_SYMBOLS=NO -quiet   # senza percorsi del Mac nel file
mkdir "$T/Payload"
cp -R "$T/d/Build/Products/Release-iphoneos/Cinedove.app" "$T/Payload/"
rm -f ../Cinedove.ipa
(cd "$T" && zip -qry c.ipa Payload)
mv "$T/c.ipa" ../Cinedove.ipa
rm -rf "$T"
ls -lh ../Cinedove.ipa
