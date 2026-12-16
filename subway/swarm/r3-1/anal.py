import sys, re
from lib2 import *
from lib import legs_from_file
t0, legs = legs_from_file(sys.argv[1])
while legs and (legs[-1][0] in ("W", "F")): legs = legs[:-1]
d = Dec2(); WF = wf_set()
r = d.ev(t0, legs + [("N", "[R09]", "[R01]")], pre=WF, log=True)
def ts(s):
    p = 0
    if s.startswith("+1 "): p = 86400; s = s[3:]
    h, m, x = map(int, s.split(":")); return p + h*3600 + m*60 + x
prev = None; ride0 = ride = walk = wait = 0; n = 0
for l in r["log"]:
    m = re.match(r"(\+1 )?(\d\d:\d\d:\d\d)-(\+1 )?(\d\d:\d\d:\d\d) (\w+)\s+(\S*)\s+.*\+(\d+)", l)
    a = ts((m.group(1) or "") + m.group(2)); b = ts((m.group(3) or "") + m.group(4)); kind = m.group(5); new = int(m.group(7))
    if prev is not None and a > prev: wait += a - prev
    if kind == "walk": walk += b - a
    else:
        ride += b - a
        if new == 0: ride0 += b - a
    prev = b
f = lambda s: f"{s//3600}:{s//60%60:02d}"
print("ride", f(ride), "of which 0-new", f(ride0), "walk", f(walk), "wait", f(wait), "end", fmt(r["end"]), "miss", len(r["miss"]))
