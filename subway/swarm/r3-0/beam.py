# beam.py PREFIX.txt [width] [branch] [rate] -> beam search completion using leg pool
import sys, pickle, json, random, time
import dl
name, wk, trips = pickle.load(open("/Users/arakelian/Desktop/garden/subway/.svc.pkl", "rb"))
pref = sys.argv[1]; W = int(sys.argv[2]) if len(sys.argv) > 2 else 10
B = int(sys.argv[3]) if len(sys.argv) > 3 else 40; RATE = float(sys.argv[4]) if len(sys.argv) > 4 else 22.0
t0, base = dl.parse_lines(open(pref).read().splitlines())
# route -> list of stop sequences (unique patterns)
pat = {}
for tid, v in trips.items():
    pat.setdefault(wk[tid][0], set()).add(tuple(s for _, s, _ in v))
def legst(rt, a, b):
    out = set()
    for p in pat.get(rt, ()):
        if a in p and b in p:
            i, j = p.index(a), p.index(b)
            if i < j: out |= set(p[i:j+1])
    return out
pool = []
seen = set()
for ln in open("allpool.txt"):
    rt, a, b = [x.strip() for x in ln.split("|")]
    fa, fb = dl.res(rt, a), dl.res(rt, b)
    if not fa or not fb or (rt, fa, fb) in seen: continue
    S = legst(rt, fa, fb)
    if not S: continue
    seen.add((rt, fa, fb)); pool.append(((rt, "[%s]" % fa, "[%s]" % fb), S))
print("pool", len(pool), flush=True)
D = dl.Dec()
def ev(legs):
    r = D.ev(t0, legs)
    return r
def score(r):
    el = (r["end"] - r["first"]) / 3600.0
    return r["nvis"] - RATE * el
r0 = ev(base); beam = [(score(r0), base, r0)]
best = None; step = 0
while beam and step < 60:
    step += 1; cand = {}
    for sc, legs, r in beam:
        miss = set(r["miss"])
        if not miss: continue
        opts = sorted(pool, key=lambda x: -len(x[1] & miss))
        opts = [o for o in opts if len(o[1] & miss) >= 1][:B]
        for leg, S in opts:
            nl = legs + [leg]
            rr = ev(nl)
            if rr is None or rr["nvis"] <= r["nvis"]: continue
            k = tuple(sorted(rr["miss"]))
            s = score(rr)
            if k not in cand or cand[k][0] < s: cand[k] = (s, nl, rr)
    allc = sorted(cand.values(), key=lambda x: -x[0])
    beam = allc[:W]
    for s, nl, rr in allc:
        if rr["nvis"] == 475 and (best is None or rr["end"] - rr["first"] < best[0]):
            best = (rr["end"] - rr["first"], nl)
            print("FULL", dl.fmt(best[0]), flush=True)
            with open(pref.replace(".txt", "_beam.txt"), "w") as f:
                f.write("T0 %02d:%02d\n" % (t0 // 3600, t0 // 60 % 60))
                for l in nl: f.write(" | ".join(l) + "\n")
    beam = [b for b in beam if b[2]["nvis"] < 475]
    if beam: print(step, "top", beam[0][2]["nvis"], dl.fmt(beam[0][2]["end"]), "best", dl.fmt(best[0]) if best else None, flush=True)
