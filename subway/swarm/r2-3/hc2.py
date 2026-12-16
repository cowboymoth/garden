# leg-level stochastic local search on a plan, using the private decoder (dl.Dec)
# usage: python3 hc.py in.txt out.txt iters seed [temp_s]
import sys, random, math, csv, json
sys.path.insert(0, '/Users/arakelian/Desktop/garden/subway/swarm/r2-3')
import dl
inf, outf, iters, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
TEMP = float(sys.argv[5]) if len(sys.argv) > 5 else 0.0
random.seed(seed)
G = "/Users/arakelian/Desktop/garden/subway/gtfs/stops.txt"
XY = {}
for r in csv.DictReader(open(G, encoding="utf-8-sig")):
    if r["location_type"] == "1": XY[r["stop_id"]] = (float(r["stop_lat"]), float(r["stop_lon"]))
def km(a, b):
    (la, lo), (lb, lob) = XY[a], XY[b]
    return math.hypot((lob - lo) * 84.0, (lb - la) * 110.6)
SERVED = dl.SERVED
ROUTES = [r for r in SERVED if r not in ("SI",)]
lines = open(inf).read().splitlines()
t0, legs = dl.parse_lines(lines)
# store legs as (route, fromID, toID)
def rid(rt, n):
    x = dl.res(rt, n); return x
L = []
for rt, a, b in legs:
    L.append((rt, rid(rt, a), rid(rt, b)))
dec = dl.Dec()
import re
def arr(line):
    m = re.match(r"(\+1 )?\d\d:\d\d:\d\d-(\+1 )?(\d\d):(\d\d):(\d\d)", line)
    return (86400 if m.group(2) else 0) + int(m.group(3))*3600 + int(m.group(4))*60 + int(m.group(5))
def score(L):
    r = dec.ev(t0, [(rt, "[" + a + "]", "[" + b + "]") for rt, a, b in L], log=True)
    if r is None: return 1e12, None
    # smooth term: time at which cumulative count first reaches each multiple of 25
    tot = 0.0; nxt = 25
    for l in r["log"]:
        if "ride" not in l: continue
        try: c = int(l.split()[-1])
        except: continue
        while c >= nxt and nxt <= 450:
            tot += arr(l); nxt += 25
    while nxt <= 450: tot += r["end"]; nxt += 25
    return r["end"] + 3600 * len(r["miss"]) + 0.03 * tot + 2 * len(L), r
cs, cr = score(L); best = (cs, L[:])
print("start", dl.fmt(cr["end"]), len(cr["miss"]), flush=True)
def near(st, rt, k=2.5):
    c = [s for s in SERVED[rt] if s in XY and km(s, st) < k]
    return c
for it in range(iters):
    nb = L[:]; n = len(nb); m = random.random()
    try:
        if m < 0.12:
            i = random.randrange(n); nb.pop(i)
        elif m < 0.40:
            i = random.randrange(n); rt, a, b = nb[i]
            if random.random() < 0.5:
                c = near(a, rt, 3.0); a = random.choice(c)
            else:
                c = near(b, rt, 4.0); b = random.choice(c)
            if a == b: continue
            nb[i] = (rt, a, b)
        elif m < 0.50:
            i = random.randrange(n); rt, a, b = nb[i]
            alt = [r for r in ROUTES if a in SERVED[r] and b in SERVED[r] and r != rt]
            if not alt: continue
            nb[i] = (random.choice(alt), a, b)
        elif m < 0.62:
            i = random.randrange(n); j = random.randrange(n)
            x = nb.pop(i); nb.insert(j, x)
        elif m < 0.72:
            i = random.randrange(n - 1); nb[i], nb[i + 1] = nb[i + 1], nb[i]
        elif m < 0.82:
            # split a leg at an intermediate station of same route near the line
            i = random.randrange(n); rt, a, b = nb[i]
            d = km(a, b)
            c = [s for s in SERVED[rt] if s in XY and km(s, a) < d and km(s, b) < d and s not in (a, b)]
            if not c: continue
            s = random.choice(c); nb[i:i + 1] = [(rt, a, s), (rt, s, b)]
        else:
            # insert a new leg after position i starting near previous leg's end
            i = random.randrange(n); prev = nb[i][2]
            rt = random.choice(ROUTES)
            c = near(prev, rt, 2.0)
            if not c: continue
            a = random.choice(c); b = random.choice([s for s in SERVED[rt] if s in XY])
            if a == b: continue
            nb.insert(i + 1, (rt, a, b))
    except (IndexError, ValueError):
        continue
    s, r = score(nb)
    if r is None: continue
    if s <= cs or (TEMP > 0 and random.random() < math.exp(-(s - cs) / TEMP)):
        L, cs, cr = nb, s, r
        if s < best[0]:
            best = (s, nb[:])
            print(f"it {it} best end {dl.fmt(r['end'])} miss {len(r['miss'])} legs {len(nb)}", flush=True)
s, L = best
with open(outf, "w") as f:
    f.write(f"T0 {t0//3600:02d}:{t0//60%60:02d}\n")
    for rt, a, b in L: f.write(f"{rt} | [{a}] | [{b}]\n")
print("BEST", s)
