# SA over day legs with fixed tail (last NT legs) using fast decoder.
# usage: sa.py seed.txt pool.txt minutes rngseed out.txt [NT=2] [PEN=900] [fixpre=0]
import sys, random, math, time
sys.path.insert(0, "/Users/arakelian/Desktop/garden/subway/swarm/percepta")
import dl
seedf, poolf, mins, rs, outf = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
NT = int(sys.argv[6]) if len(sys.argv) > 6 else 2
PEN = float(sys.argv[7]) if len(sys.argv) > 7 else 900
FP = int(sys.argv[8]) if len(sys.argv) > 8 else 0
import os
FIXT = os.environ.get('FIXT','0')=='1'
LATEW = float(os.environ.get('LATEW','0')); ENDT = int(os.environ.get('ENDT', str(86400+275)))
random.seed(rs)
t0, legs = dl.parse_lines(open(seedf).read().splitlines())
PRE = legs[:FP]; TAIL = legs[len(legs)-NT:]; legs = legs[FP:len(legs)-NT]
pool = []
for l in open(poolf).read().splitlines():
    l = l.split("#")[0].strip()
    if "|" in l: pool.append(tuple(x.strip() for x in l.split("|")))
pool = [p for p in pool if dl.res(p[0], p[1]) and dl.res(p[0], p[2])]
d = dl.Dec()
cache = {}
def ev(t0, L):
    k = (t0, tuple(L))
    if k in cache: return cache[k]
    r = d.ev(t0, PRE + list(L) + TAIL)
    if not r: cache[k] = (1e12, 99, 0); return cache[k]
    el = r["end"] - r["first"]
    sc = el + PEN * len(r["miss"]) + LATEW * max(0, r["end"] - ENDT)
    cache[k] = (sc, len(r["miss"]), el); return cache[k]
def hm(s): return f"{int(s)//3600}:{int(s)//60%60:02d}:{int(s)%60:02d}"
def save(fn, t0, L):
    open(fn, "w").write(f"T0 {t0//3600:02d}:{t0//60%60:02d}\n" + "\n".join(" | ".join(x) for x in PRE + list(L) + TAIL) + "\n")
cur = ev(t0, legs); best = cur; bl = (t0, list(legs))
print("start", cur[1], hm(cur[2]), flush=True)
end = time.time() + mins * 60; it = 0; T = float(sys.argv[9]) if len(sys.argv) > 9 else 300.0
while time.time() < end:
    it += 1
    L = list(legs); nt0 = t0; n = len(L); mv = random.random()
    if mv < 0.10 and n > 3: del L[random.randrange(0, n)]
    elif mv < 0.25: L.insert(random.randrange(0, n + 1), random.choice(pool))
    elif mv < 0.45:
        i = random.randrange(0, n); x = L.pop(i); j = max(0, min(n - 1, i + random.randint(-6, 6))); L.insert(j, x)
    elif mv < 0.55:
        i = random.randrange(0, n); j = max(0, min(n - 1, i + random.randint(-3, 3))); L[i], L[j] = L[j], L[i]
    elif mv < 0.62:
        i = random.randrange(0, n); j = min(n, i + random.randint(2, 6)); L[i:j] = L[i:j][::-1]
    elif mv < 0.75: L[random.randrange(0, n)] = random.choice(pool)
    elif mv < 0.92:
        i = random.randrange(0, n); c = [p for p in pool if p[0] == L[i][0]]
        if c:
            p = random.choice(c)
            L[i] = (L[i][0], p[1], L[i][2]) if random.random() < .5 else (L[i][0], L[i][1], p[2])
    elif not FIXT:
        nt0 = t0 + random.choice([-1200, -600, -300, 300, 600, 1200])
    r = ev(nt0, L)
    if r[0] <= cur[0] or random.random() < math.exp(-(r[0] - cur[0]) / T):
        legs, t0, cur = L, nt0, r
        if r[0] < best[0]:
            best = r; bl = (nt0, list(L))
            print(f"it {it} best miss {r[1]} {hm(r[2])} score {r[0]:.0f}", flush=True)
            save(outf, nt0, L)
    if it % 400 == 0 and cur[0] > best[0] + 2000:
        t0, legs = bl[0], list(bl[1]); cur = best
print("DONE", it, best[1], hm(best[2]))
