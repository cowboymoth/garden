#!/bin/zsh
# Mac setup. Run once, and again after changing anything in code/.
#   1. "Balatro Preview" app: shows the score bar in your browser
#   2. a copy of Balatro with the score bar, started by Steam's Play button
set -e
cd "${0:a:h}/code"
if pgrep -x love >/dev/null; then echo "Balatro is open. Quit it, then run this again."; exit 1; fi
./preview-app-mac.sh
./steam-mac.sh
