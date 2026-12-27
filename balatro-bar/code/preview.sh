#!/bin/zsh
# Opens the score bar preview in your browser. Ctrl-C to stop.
cd "${0:a:h}"
(sleep 1; open http://localhost:8652) &
python3 serve.py "$@"   # add --lan to accept a game running on another computer
