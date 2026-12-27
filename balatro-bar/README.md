# Balatro score bar

A real-life score bar for [Balatro](https://www.playbalatro.com/) on an Ulanzi TC002 pixel clock (52 x 16 LEDs).
It shows the hand you're building, tallies chips and mult as they score, and catches fire on big hands.
There are little animations for discards, booster packs, about 40 jokers, and game over.

It only reads the game. It never changes scores or cards.

## Windows

1. Download [`BalatroBar-windows.zip`](BalatroBar-windows.zip) and unzip it.
2. Follow `INSTALL.txt` inside ([also here](code/windows/INSTALL.txt)). It needs [Lovely](https://github.com/ethangreen-dev/lovely-injector), a free mod loader.
3. Play from Steam or your usual shortcut.

## Mac

1. In Terminal, run `./setup-mac.sh` from this folder.
2. It prints one line. In Steam, right-click Balatro > Properties > General, and paste the line into Launch Options.
3. Play from Steam or your usual shortcut.

Steam then opens a separate copy of the game with its own save. Your original game and save aren't touched.
To undo it, clear the Launch Options.

To see the bar without a clock, open **Balatro Preview** (setup puts it in the Applications folder inside your home folder).
It works with the game or with a pretend one, and shuts itself off after you close the page.

## Status

Works in the real game on a Mac with the browser preview. Not tested yet on Windows or on a real clock.

## What's in `code/`

You only need this to change something. Afterwards run `./setup-mac.sh` for the Mac, or `code/build-windows.sh` for the zip.

| File | What it does |
|---|---|
| `bar.lua` | draws every frame; the same file runs in the browser and in the game |
| `mod/` | watches the game and sends frames to the clock; the Mac's clock address is in `settings.lua` |
| `windows/`, `build-windows.sh` | the Windows package |
| `index.html`, `serve.py` | the preview page and a stand-in clock |
| `steam-mac.sh`, `preview-app-mac.sh` | the two halves of `setup-mac.sh` |
| `play-mac.sh`, `preview.sh` | the same things run from Terminal, for testing |

Fan project, not affiliated with LocalThunk or Playstack. No game files are included.
`fengari-web.js` is [Fengari](https://fengari.io/) (MIT license, see `code/fengari-LICENSE.txt`), which runs Lua in the browser.
