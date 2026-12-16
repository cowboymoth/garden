# an.py plan.json [cut HH:MM] : time budget breakdown + which N-late stations covered before cut
import json, sys
d = json.load(open(sys.argv[1]))
NSET = "R01 R03 R04 R05 R06 R08 R09 R11 R13 R14 R15 R16 R17 R18 R19 R20 R21 R22 R23 R24 R25 R26 R27 R28 R29 R30 R31 R32 R33 R34 R35 R36 R39 R40 R41 N02 N03 N04 N05 N06 N07 N08 N09 N10 D43".split()
# the late N stop ids are parent ids of the train; map R14 etc. Count unique stations via 'Stops'
acts = d["actions"]; prev = None; ride = walk = wait = 0
seen = set(); cut = None
if len(sys.argv) > 2:
    h, m = map(int, sys.argv[2].split(":")); cut = h*3600+m*60
for a in acts:
    t0 = a["T0s"]; t1 = a["T1s"]
    if t1 < t0: t1 += 86400
    if prev is not None and t0 > prev: wait += t0 - prev
    if a["Kind"] == "ride":
        ride += t1 - t0
        if cut is None or t1 <= cut: seen.update(a["Stops"])
    else: walk += t1 - t0
    prev = t1
f = lambda s: "%d:%02d" % (s//3600, s//60 % 60)
print("ride", f(ride), "walk", f(walk), "wait", f(wait))
if cut: print("covered by cut:", len(seen), " of which late-N stations:", len(seen & set(NSET)), " non-N:", len(seen - set(NSET)))
