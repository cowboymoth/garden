# SA over leg list using fast decoder. usage: sa.py seed.txt pool.txt minutes rngseed out.txt [fixT0]
import sys, random, math, time, re, glob
sys.path.insert(0, "/Users/arakelian/Desktop/garden/subway/swarm/percepta")
import dl
seedf, poolf, mins, rs, outf = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
random.seed(rs)
t0, legs = dl.parse_lines(open(seedf).read().splitlines())
pool = []
for l in open(poolf).read().splitlines():
    l = l.split("#")[0].strip()
    if "|" in l: pool.append(tuple(x.strip() for x in l.split("|")))
d = dl.Dec()
PEN = 1800
pool = [p for p in pool if dl.res(p[0], p[1]) and dl.res(p[0], p[2])]
def tm(s):
    m = re.match(r"(?:\+1 )?(\d\d):(\d\d):(\d\d)-(\+1 )?(\d\d):(\d\d):(\d\d)", s)
    return (86400 if m.group(4) else 0) + int(m.group(5))*3600 + int(m.group(6))*60 + int(m.group(7))
cache = {}
def ev(t0, legs):
    k = (t0, tuple(legs))
    if k in cache: return cache[k]
    r = d.ev(t0, legs, log=True)
    if not r: cache[k] = (1e12, 0, 0); return cache[k]
    # smooth tiebreak: mean time at which each new station was reached
    tot = 0; n = 0
    for l in r["log"]:
        m = re.search(r"\+(\d+)\s+(\d+)$", l.strip())
        if m and int(m.group(1)) > 0:
            tot += int(m.group(1)) * (tm(l) - r["first"]); n += int(m.group(1))
    el = r["end"] - r["first"]
    sc = el + PEN * len(r["miss"]) + 0.08 * (tot / max(n, 1))
    cache[k] = (sc, len(r["miss"]), el); return cache[k]
def hm(s): return f"{int(s)//3600}:{int(s)//60%60:02d}:{int(s)%60:02d}"
def save(fn, t0, L):
    open(fn, "w").write(f"T0 {t0//3600:02d}:{t0//60%60:02d}\n" + "\n".join(" | ".join(x) for x in L) + "\n")
cur = ev(t0, legs); best = cur; bl = (t0, list(legs))
print("start", cur, hm(cur[2]), flush=True)
end = time.time() + mins * 60; it = 0; T = 200.0
fix = len(sys.argv) > 6
while time.time() < end:
    it += 1
    L = list(legs); nt0 = t0; n = len(L); mv = random.random()
    if mv < 0.12 and n > 3: del L[random.randrange(0, n)]
    elif mv < 0.30: L.insert(random.randrange(0, n + 1), random.choice(pool))
    elif mv < 0.50:
        i = random.randrange(0, n); x = L.pop(i); j = max(0, min(n - 1, i + random.randint(-5, 5))); L.insert(j, x)
    elif mv < 0.62:
        i = random.randrange(0, n); j = max(0, min(n - 1, i + random.randint(-3, 3))); L[i], L[j] = L[j], L[i]
    elif mv < 0.80: L[random.randrange(0, n)] = random.choice(pool)
    elif mv < 0.92:
        # replace endpoint of a leg by endpoint of a pool leg with same route
        i = random.randrange(0, n); c = [p for p in pool if p[0] == L[i][0]]
        if c:
            p = random.choice(c)
            L[i] = (L[i][0], p[1], L[i][2]) if random.random() < .5 else (L[i][0], L[i][1], p[2])
    elif not fix:
        nt0 = t0 + random.choice([-1200, -600, -300, 300, 600, 1200])
    r = ev(nt0, L)
    if r[0] <= cur[0] or random.random() < math.exp(-(r[0] - cur[0]) / T):
        legs, t0, cur = L, nt0, r
        if r[0] < best[0]:
            best = r; bl = (nt0, list(L))
            print(f"it {it} best miss {r[1]} {hm(r[2])} score {r[0]:.0f}", flush=True)
            save(outf, nt0, L)
    if it % 300 == 0 and cur[0] > best[0] + 1500:
        t0, legs = bl[0], list(bl[1]); cur = best
print("DONE", it, best[1], hm(best[2]))
