# Balatro score bar

A real-life score bar for [Balatro](https://www.playbalatro.com/) on an Ulanzi TC002 pixel clock (52 x 16 LEDs).
It shows the hand you're building, tallies chips and mult as they score, and catches fire on big hands.
There are little animations for discards, booster packs, about 40 jokers, and game over.

It only reads the game. It never changes scores, cards or saves.

- **See it without a clock:** `./preview.sh` opens a browser preview with a pretend game.
- **Mac:** `./play-mac.sh` runs a separate copy of your Steam game with the bar attached. Your real game and save aren't touched.
- **Windows:** unzip `BalatroBar-windows.zip` and follow `INSTALL.txt`. It needs [Lovely](https://github.com/ethangreen-dev/lovely-injector).

Status: works in the real game on a Mac against the browser preview. Not tested yet on Windows or on a real clock.

| File | What it does |
|---|---|
| `bar.lua` | draws every frame; the same file runs in the browser and in the game |
| `mod/` | watches the game and sends frames to the clock |
| `windows/`, `build-windows.sh` | the Windows package |
| `index.html`, `serve.py` | the preview page and a stand-in clock |

Fan project, not affiliated with LocalThunk or Playstack. No game files are included.
`fengari-web.js` is [Fengari](https://fengari.io/) (MIT license, see `fengari-LICENSE.txt`), which runs Lua in the browser.
