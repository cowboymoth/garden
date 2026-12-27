#!/bin/zsh
# Makes "Balatro Preview" in your Applications folder: click it to see the score bar, no Terminal.
# Run again after changing bar.lua or index.html.
set -e
cd "${0:a:h}"; APP="$HOME/Applications/Balatro Preview.app"; R="$APP/Contents/Resources"
mkdir -p "$APP/Contents/MacOS" "$R"
cp bar.lua index.html fengari-web.js serve.py "$R/"
cat > "$APP/Contents/MacOS/run.sh" <<'R'
#!/bin/zsh
# Starts the preview server if it isn't running, then opens the page.
R="${0:a:h:h}/Resources"; URL=http://localhost:8652
PATH="/opt/homebrew/bin:/usr/local/bin:/Library/Frameworks/Python.framework/Versions/Current/bin:$PATH"
if ! curl -s -o /dev/null -m 2 $URL; then
  nohup python3 "$R/serve.py" --auto-quit >"$HOME/Library/Logs/balatro-preview.log" 2>&1 </dev/null &!
  for i in {1..25}; do curl -s -o /dev/null -m 1 $URL && break; sleep 0.2; done
fi
[[ "$1" == --no-page ]] || open $URL
R
chmod +x "$APP/Contents/MacOS/run.sh"
cat > "$APP/Contents/Info.plist" <<'P'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleExecutable</key><string>run.sh</string>
<key>CFBundleIdentifier</key><string>local.balatro-bar.preview</string>
<key>CFBundleName</key><string>Balatro Preview</string>
<key>CFBundleIconFile</key><string>icon.icns</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleVersion</key><string>1.0</string>
<key>LSUIElement</key><true/>
</dict></plist>
P
# icon: a little pixel flame (skipped if Python's image library isn't there)
python3 - "$R/icon.icns" <<'I' || echo "(no icon)"
import sys
from PIL import Image, ImageDraw
art="""................
................
.......r........
.......rr.......
......rrr.......
......rrrr..r...
...r.rrorr..r...
...rrrroorrrr...
...rrroooorrr...
...rroooooorr...
...rrooyyoorr...
...rrooyyoorr...
....rroyyorr....
.....rrrrrr.....
................
................""".split()
C={"r":(254,75,60),"o":(255,150,20),"y":(255,230,120)}
im=Image.new("RGBA",(1024,1024),(0,0,0,0)); d=ImageDraw.Draw(im)
d.rounded_rectangle((64,64,960,960),190,fill=(24,28,30))
for y,row in enumerate(art):
    for x,c in enumerate(row):
        if c in C: d.rounded_rectangle((x*56+68,y*56+68,x*56+116,y*56+116),8,fill=C[c])
im.save(sys.argv[1])
I
touch "$APP"; echo "Made $APP"
