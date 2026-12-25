#!/bin/zsh
# Runs a COPY of Balatro with the score bar attached. Your Steam install and
# your normal save are never changed: the copy keeps its own save folder.
# Needs Steam running. Start ./preview.sh first to see the bar.
set -e
HERE="${0:a:h}"; NAME="${BAR_NAME:-BalatroBarDev}"
SRC="$HOME/Library/Application Support/Steam/steamapps/common/Balatro/Balatro.app"
OUT="$HOME/Library/Caches/balatro-bar/$NAME"; APP="$OUT/Balatro Bar.app"; SAVES="$HOME/Library/Application Support"
rm -rf "$OUT"; mkdir -p "$OUT/src"
cp -R "$SRC" "$APP"
unzip -qo "$APP/Contents/Resources/Balatro.love" -d "$OUT/src"
mkdir -p "$OUT/src/balatro_bar"; cp "$HERE"/mod/*.lua "$HERE/bar.lua" "$OUT/src/balatro_bar/"
printf '\nlove.filesystem.load("balatro_bar/bridge.lua")("balatro_bar/")\n' >> "$OUT/src/main.lua"
if [[ -n "$BAR_TEST" ]]; then cp "$BAR_TEST" "$OUT/src/balatro_bar/autotest.lua"; printf 'require "balatro_bar/autotest"\n' >> "$OUT/src/main.lua"; fi
rm "$APP/Contents/Resources/Balatro.love"
(cd "$OUT/src" && zip -qr0 "$APP/Contents/Resources/$NAME.love" .); rm -rf "$OUT/src"
codesign --force --deep -s - "$APP" 2>/dev/null || true
# first time only: start from a copy of your real progress
[[ -z "$BAR_TEST" && ! -d "$SAVES/$NAME" && -d "$SAVES/Balatro" ]] && cp -R "$SAVES/Balatro" "$SAVES/$NAME"
cd "$APP/Contents/MacOS" && exec ./love
