#!/bin/zsh
# Opens durak in your browser. If it isn't already being served, starts it (Ctrl-C to stop).
cd "${0:a:h}"
URL=http://127.0.0.1:8000/
if curl -s "$URL" | grep -q '<title>durak'; then open "$URL"; exit; fi
(sleep 1; open "$URL") &
exec python3 -m http.server 8000 --bind 127.0.0.1
