#!/bin/sh
# Scarica Python per iOS (progetto BeeWare, 37 MB) e controlla che sia il file giusto. Basta una volta.
set -e
cd "$(dirname "$0")"
V=3.14-b16
T=$(mktemp -d)
curl -fL -o "$T/p.tgz" "https://github.com/beeware/Python-Apple-support/releases/download/$V/Python-3.14-iOS-support.b16.tar.gz"
echo "6325ff19b7ec06d0d90b882903d24000ff6935f1e8936674a100c6115cca26f2  $T/p.tgz" | shasum -a 256 -c
rm -rf Python.xcframework
tar xzf "$T/p.tgz" Python.xcframework
rm -rf "$T"
