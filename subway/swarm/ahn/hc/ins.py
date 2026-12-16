"""Greedy insertion: try each candidate group at every position, apply best; repeat.
usage: ins.py base.txt cands.txt outprefix   (cands: groups separated by blank lines; group line 'REPLACE <exact leg>' optional first)
"""
import subprocess, sys, re
from concurrent.futures import ThreadPoolExecutor
PLAN = "/Users/arakelian/Desktop/garden/subway/plan.py"
base, candf, outp = sys.argv[1:4]
lines = [l.strip() for l in open(base) if l.strip()]
t0, legs = lines[0], lines[1:]
groups = [g.strip().split("\n") for g in open(candf).read().split("\n\n") if g.strip()]
PEN = 1500
def ev(legs, tag):
    fn = f"{outp}.{tag}.txt"
    open(fn, "w").write(t0 + "\n" + "\n".join(legs) + "\n")
    out = subprocess.run(["python3", PLAN, fn], capture_output=True, text=True).stdout
    m = re.search(r"covered (\d+)/475.*elapsed (\d+):(\d+):(\d+)", out)
    if not m: return (10**9, 0, 0)
    cov = int(m.group(1)); el = int(m.group(2))*3600+int(m.group(3))*60+int(m.group(4))
    return (el + PEN*(475-cov), cov, el)
def hm(s): return f"{s//3600}:{s//60%60:02d}:{s%60:02d}"
cur = ev(legs, "base"); print("base", cur[1], hm(cur[2]), flush=True)
while groups:
    trials = []
    for gi, g in enumerate(groups):
        rep = None; gl = g
        if g[0].startswith("REPLACE "): rep = g[0][8:]; gl = g[1:]
        base_legs = [l for l in legs if l != rep] if rep else legs
        for p in range(6, len(base_legs)+1):
            trials.append((gi, p, base_legs[:p] + gl + base_legs[p:]))
    with ThreadPoolExecutor(4) as ex:
        res = list(ex.map(lambda a: ev(a[1][2], f"t{a[0]%4}_{a[0]}"), enumerate(trials)))
    k = min(range(len(trials)), key=lambda i: res[i][0])
    if res[k][0] >= cur[0]:
        print("no improving insertion; best was", res[k][1], hm(res[k][2])); break
    gi, p, nl = trials[k]; legs = nl; cur = res[k]
    print(f"insert group {gi} at {p}: cov {cur[1]} el {hm(cur[2])}", flush=True)
    groups.pop(gi)
    open(f"{outp}.best.txt", "w").write(t0 + "\n" + "\n".join(legs) + "\n")
print("DONE", cur[1], hm(cur[2]))
