#!/bin/zsh
# Makes BalatroBar-windows.zip, ready to send. Run again after any change.
set -e
cd "${0:a:h}"; OUT="${PWD:h}/BalatroBar-windows.zip"; T=$(mktemp -d); mkdir "$T/BalatroBar"
cp bar.lua mod/bridge.lua mod/worker.lua windows/{lovely.toml,loader.lua,settings.lua} "$T/BalatroBar/"
sed 's/$/\r/' windows/INSTALL.txt > "$T/INSTALL.txt"     # Windows-style line endings
rm -f "$OUT"; (cd "$T" && zip -qrX "$OUT" .); rm -rf "$T"
unzip -l "$OUT"
