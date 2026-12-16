# lsa.py SEED.txt K SECONDS RNG [T0var] : SA over first K legs (rest fixed); pool = allpool.txt
import sys, random, math, time, re
import dl
seedf, K1, K2, secs, rs = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5])
random.seed(rs)
t0, legs = dl.parse_lines(open(seedf).read().splitlines())
pool = []
for ln in open("allpool.txt"):
    p = tuple(x.strip() for x in ln.split("|"))
    if dl.res(p[0], p[1]) and dl.res(p[0], p[2]): pool.append(p)
D = dl.Dec(); cache = {}
def cost(t0, L):
    k = (t0, tuple(L))
    if k in cache: return cache[k]
    r = D.ev(t0, L, log=True)
    if r is None: c = 1e9
    else:
        tot = 0; n = 0
        for l in r["log"]:
            m = re.search(r"^(\+1 )?(\d\d):(\d\d):(\d\d)-(\+1 )?(\d\d):(\d\d):(\d\d).*\+(\d+)\s+(\d+)$", l.strip())
            if m and int(m.group(9)) > 0:
                t = (86400 if m.group(5) else 0) + int(m.group(6))*3600 + int(m.group(7))*60 + int(m.group(8))
                tot += int(m.group(9)) * t; n += int(m.group(9))
        c = (r["end"] - r["first"]) + 1500 * len(r["miss"]) + 0.02 * (tot / max(n, 1) - r["first"])
    cache[k] = c; return c
pre, head, tail = legs[:K1], legs[K1:K2], legs[K2:]
TAIL = tail
cur = (t0, head); cc = cost(t0, pre + head + tail); best = (cc, t0, head[:])
print("start", dl.fmt(int(cc)), flush=True)
st = time.time(); it = 0
while time.time() - st < secs:
    it += 1
    T, h = cur[0], cur[1][:]
    m = random.random()
    if m < 0.25 and len(h) > 1:
        i, j = random.sample(range(len(h)), 2); h[i], h[j] = h[j], h[i]
    elif m < 0.45:
        i = random.randrange(len(h)); x = h.pop(i); h.insert(random.randrange(len(h) + 1), x)
    elif m < 0.6 and len(h) > 1:
        h.pop(random.randrange(len(h)))
    elif m < 0.8:
        # replace a leg with a pool leg of same route or sharing an endpoint
        i = random.randrange(len(h)); r, a, b = h[i]
        cands = [p for p in pool if p[0] == r or p[1] == a or p[2] == b]
        if not cands: continue
        h[i] = random.choice(cands)
    elif m < 0.95:
        h.insert(random.randrange(len(h) + 1), random.choice(pool))
    else:
        T = T + random.choice([-600, -300, 300, 600])
    c = cost(T, pre + h + tail)
    frac = (time.time() - st) / secs; temp = 600 * (1 - frac) + 20
    if c <= cc or random.random() < math.exp((cc - c) / temp):
        cur, cc = (T, h), c
        if c < best[0]:
            best = (c, T, h[:]); print("%5.0fs it%d best %s" % (time.time() - st, it, dl.fmt(int(c))), flush=True)
c, T, h = best
out = seedf.replace(".txt", "_w%d_%d_%d.txt" % (K1, K2, rs))
with open(out, "w") as f:
    f.write("T0 %02d:%02d\n" % (T // 3600, T // 60 % 60))
    for l in pre + h + tail: f.write(" | ".join(l) + "\n")
print("wrote", out, dl.fmt(int(c)), "iters", it)
