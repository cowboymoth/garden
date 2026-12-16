# hill-climb/anneal: minimize (missing*PEN + end*W + checkpoint time) ; checkpoint = arrival time at a marker station substring
import sys, random, math, time, re
sys.path.insert(0, "/Users/arakelian/Desktop/garden/subway/swarm/percepta")
import dl
seedf, poolf, mins, rs, outf, marker = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), sys.argv[5], sys.argv[6]
random.seed(rs)
t0, legs = dl.parse_lines(open(seedf).read().splitlines())
K = [i for i,l in enumerate(legs) if l[0]=="1" and "South Ferry" in l[1]][0]
TAIL = legs[K:]; legs = legs[:K]
pool = []
for l in open(poolf).read().splitlines():
    l = l.split("#")[0].strip()
    if "|" in l: pool.append(tuple(x.strip() for x in l.split("|")))
pool = [p for p in pool if dl.res(p[0], p[1]) and dl.res(p[0], p[2]) and p not in TAIL and p[0] not in ("1",) and "Inwood" not in p[1]+p[2]]
d = dl.Dec()
def tm(s):
    m = re.match(r"(\+1 )?(\d\d):(\d\d):(\d\d)-(\+1 )?(\d\d):(\d\d):(\d\d)", s)
    return (86400 if m.group(5) else 0) + int(m.group(6))*3600 + int(m.group(7))*60 + int(m.group(8))
cache = {}
def ev(t0, legs):
    k = (t0, tuple(legs))
    if k in cache: return cache[k]
    r = d.ev(t0, list(legs) + TAIL, log=True)
    if not r: cache[k] = (1e12, 99, 0, 0); return cache[k]
    cp = 10**6
    for l in r["log"]:
        if marker in l: cp = tm(l) - 60*0  # last match wins
    
    el = r["end"] - r["first"]
    sc = 3000 * len(r["miss"]) + el + 1.0 * (cp - r["first"])
    cache[k] = (sc, len(r["miss"]), el, cp); return cache[k]
def hm(s): return f"{int(s)//3600}:{int(s)//60%60:02d}:{int(s)%60:02d}"
def save(fn, t0, L):
    open(fn, "w").write(f"T0 {t0//3600:02d}:{t0//60%60:02d}\n" + "\n".join(" | ".join(x) for x in list(L) + TAIL) + "\n")
cur = ev(t0, legs); best = cur; bl = (t0, list(legs))
print("start", cur[1], hm(cur[2]), hm(cur[3]), flush=True)
end = time.time() + mins * 60; it = 0; T = float(sys.argv[7]) if len(sys.argv) > 7 else 60.0
while time.time() < end:
    it += 1
    L = list(legs); n = len(L); mv = random.random()
    if mv < 0.15 and n > 3: del L[random.randrange(0, n)]
    elif mv < 0.30: L.insert(random.randrange(0, n + 1), random.choice(pool))
    elif mv < 0.50:
        i = random.randrange(0, n); x = L.pop(i); j = max(0, min(n - 1, i + random.randint(-4, 4))); L.insert(j, x)
    elif mv < 0.65:
        i = random.randrange(0, n - 1); L[i], L[i + 1] = L[i + 1], L[i]
    elif mv < 0.80: L[random.randrange(0, n)] = random.choice(pool)
    else:
        i = random.randrange(0, n); c = [p for p in pool if p[0] == L[i][0]]
        if c:
            p = random.choice(c)
            L[i] = (L[i][0], p[1], L[i][2]) if random.random() < .5 else (L[i][0], L[i][1], p[2])
    r = ev(t0, L)
    if r[0] <= cur[0] or random.random() < math.exp(-(r[0] - cur[0]) / T):
        legs, cur = L, r
        if r[0] < best[0]:
            best = r; bl = (t0, list(L))
            print(f"it {it} miss {r[1]} {hm(r[2])} cp {hm(r[3])}", flush=True)
            save(outf, t0, L)
    if it % 200 == 0 and cur[0] > best[0] + 600:
        legs = list(bl[1]); cur = best
    if len(cache) > 20000: cache.clear()
print("DONE", it, best[1], hm(best[2]), hm(best[3]))
