#!/bin/zsh
# Makes Steam's own Play button start Balatro with the score bar (Mac, no Terminal window).
# Run this once, and again after changing bar.lua or mod/. It installs into ~/.balatro-bar
# and prints the line to paste into Steam. Your Steam install is never changed.
set -e
HERE="${0:a:h}"; DEST="${BAR_DEST:-$HOME/.balatro-bar}"
mkdir -p "$DEST/mod"
cp "$HERE/bar.lua" "$DEST/"; cp "$HERE"/mod/*.lua "$DEST/mod/"

cat > "$DEST/build.sh" <<'B'
#!/bin/zsh
# Builds the copy of Balatro that has the score bar in it.
set -e
DEST="${0:a:h}"; NAME=BalatroBarDev      # NAME is also the save folder
SRC="$HOME/Library/Application Support/Steam/steamapps/common/Balatro/Balatro.app"
SAVES="$HOME/Library/Application Support"; TMP="$DEST/game.new"; APP="$TMP/Balatro Bar.app"
rm -rf "$TMP"; mkdir -p "$TMP/src/balatro_bar"
cp -R "$SRC" "$APP"
unzip -qo "$APP/Contents/Resources/Balatro.love" -d "$TMP/src"
cp "$DEST"/mod/*.lua "$DEST/bar.lua" "$TMP/src/balatro_bar/"
printf '\nlove.filesystem.load("balatro_bar/bridge.lua")("balatro_bar/")\n' >> "$TMP/src/main.lua"
rm "$APP/Contents/Resources/Balatro.love"
(cd "$TMP/src" && zip -qr0 "$APP/Contents/Resources/$NAME.love" .); rm -rf "$TMP/src"
codesign --force --deep -s - "$APP" 2>/dev/null
[[ ! -d "$SAVES/$NAME" && -d "$SAVES/Balatro" ]] && cp -R "$SAVES/Balatro" "$SAVES/$NAME"
stat -f '%z %m' "$SRC/Contents/Resources/Balatro.love" > "$TMP/built-from"
rm -rf "$DEST/game"; mv "$TMP" "$DEST/game"
B

cat > "$DEST/launch.sh" <<'L'
#!/bin/zsh
# Steam runs this in place of Balatro. If anything is wrong it starts the normal game.
DEST="${0:a:h}"
exec 2>>"$DEST/launch.log" >&2; echo "--- $(date) $*"
LOVE="$HOME/Library/Application Support/Steam/steamapps/common/Balatro/Balatro.app/Contents/Resources/Balatro.love"
# rebuild when Steam has updated the game
if [[ "$(stat -f '%z %m' "$LOVE")" != "$(cat "$DEST/game/built-from" 2>/dev/null)" ]]; then "$DEST/build.sh"; fi
GAME="$DEST/game/Balatro Bar.app/Contents/MacOS"
if [[ ! -x "$GAME/love" ]]; then echo "no bar copy, starting the normal game"; exec "$@"; fi
cd "$GAME" && exec ./love
L
chmod +x "$DEST"/*.sh; "$DEST/build.sh"
echo "Paste this into Steam > Balatro > Properties > General > Launch Options:"
echo "\"$DEST/launch.sh\" %command%"
