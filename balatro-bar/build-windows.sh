#!/bin/zsh
# Makes BalatroBar-windows.zip, ready to send. Run again after any change.
set -e
cd "${0:a:h}"; T=$(mktemp -d); mkdir "$T/BalatroBar"
cp bar.lua mod/bridge.lua mod/worker.lua windows/{lovely.toml,loader.lua,settings.lua} "$T/BalatroBar/"
sed 's/$/\r/' windows/INSTALL.txt > "$T/INSTALL.txt"     # Windows-style line endings
rm -f BalatroBar-windows.zip; (cd "$T" && zip -qrX "$OLDPWD/BalatroBar-windows.zip" .); rm -rf "$T"
unzip -l BalatroBar-windows.zip
