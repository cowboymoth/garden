# Simulated annealing over plan legs with the private decoder (1 ms/eval).
# usage: python3 ls2.py plan.txt out.txt iters seed [penalty]
import json, random, sys, math, collections, time
import dl
D = "/Users/arakelian/Desktop/garden/subway/"
plan, outf, iters, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
PEN = int(sys.argv[5]) if len(sys.argv) > 5 else 1500
random.seed(seed)
pool = json.load(open(D + "swarm/percepta/pool.json"))
by_st = collections.defaultdict(list)
by_rt_from = collections.defaultdict(list)
for rt, a, b, cov in pool:
    w = (rt, a, b)
    for s in cov: by_st[s].append((w, len(cov)))
    by_rt_from[(rt, a)].append(b); by_rt_from[(rt, b, 'to')].append(a)
lines = open(plan).read().splitlines()
i0 = lines.index("#BODY"); i1 = lines.index("#END")
def ids(legs): return [(r, dl.res(r, a), dl.res(r, b)) for r, a, b in legs]
t0, pre = dl.parse_lines(lines[:i0]); _, body = dl.parse_lines(lines[i0+1:i1]); _, suf = dl.parse_lines(lines[i1+1:])
pre, body, suf = ids(pre), ids(body), ids(suf)
assert all(x[1] and x[2] for x in pre + body + suf), "unresolved leg"
dec = dl.Dec()
def br(L): return [(r, "[%s]" % a, "[%s]" % b) for r, a, b in L]
import re
def arr(line):
    m = re.match(r"(\+1 )?\d\d:\d\d:\d\d-(\+1 )?(\d\d):(\d\d):(\d\d)", line)
    return (86400 if m.group(2) else 0) + int(m.group(3))*3600 + int(m.group(4))*60 + int(m.group(5))
def evaluate(b):
    r = dec.ev(t0, br(pre + b + suf), log=True)
    if r is None: return None
    dit = [l for l in r["log"] if "-> Astoria-Ditmars Blvd" in l]
    key = arr(dit[-1]) if dit else r["end"]
    return key + 0.2 * r["end"] + PEN * len(r["miss"]), r
cur = body[:]; cs, cr = evaluate(cur); best = (cs, cur[:], cr)
print("start", dl.fmt(cr["end"]), "miss", len(cr["miss"]), flush=True)
Tmax = float(sys.argv[6]) if len(sys.argv) > 6 else 1200.0; Tmin = 15.0
last = time.time()
for it in range(iters):
    T = Tmax * (Tmin / Tmax) ** (it / iters)
    nb = cur[:]; n = len(nb); mv = random.random()
    if mv < 0.15 and n > 1:
        i, j = random.sample(range(n), 2); nb[i], nb[j] = nb[j], nb[i]
    elif mv < 0.35 and n > 1:
        i = random.randrange(n); x = nb.pop(i); j = max(0, min(n - 1, i + random.randint(-4, 4))); nb.insert(j, x)
    elif mv < 0.45 and n > 1:
        i = random.randrange(n); x = nb.pop(i); nb.insert(random.randrange(n), x)
    elif mv < 0.55 and n > 2:
        nb.pop(random.randrange(n))
    elif mv < 0.75:
        miss = [m for m in cr["miss"]] or [None]
        m = random.choice(miss)
        if m is None or m not in by_st: continue
        cands = by_st[m]
        w, L = random.choice(cands)
        if L > 30 and random.random() < 0.7:
            w, L = random.choice(cands)
        nb.insert(random.randrange(n + 1), w)
    elif mv < 0.9 and n > 0:
        i = random.randrange(n); rt, a, b = nb[i]
        if random.random() < 0.5:
            c = by_rt_from.get((rt, a));
            if not c: continue
            nb[i] = (rt, a, random.choice(c))
        else:
            c = by_rt_from.get((rt, b, 'to'))
            if not c: continue
            nb[i] = (rt, random.choice(c), b)
    elif n > 3:
        i = random.randrange(n - 1); j = min(n, i + random.randint(2, 4)); nb[i:j] = nb[i:j][::-1]
    else:
        continue
    e = evaluate(nb)
    if e is None: continue
    s, r = e
    if s <= cs or random.random() < math.exp(-(s - cs) / T):
        cur, cs, cr = nb, s, r
        if s < best[0]:
            best = (s, nb[:], r)
            if time.time() - last > 2:
                print(f"it {it} T {T:.0f} best {dl.fmt(r['end'])} miss {len(r['miss'])} legs {len(nb)}", flush=True); last = time.time()
    if it % 20000 == 0 and cs > best[0] + 1800:
        cur, cs, cr = best[1][:], best[0], best[2]
s, b, r = best
print("BEST", dl.fmt(r["end"]), "elapsed", dl.fmt(r["end"] - r["first"]), "miss", len(r["miss"]), [dl.NAME[m] for m in r["miss"]])
with open(outf, "w") as f:
    f.write("\n".join(lines[:i0 + 1]))
    f.write("\n" + "\n".join(f"{rt} | [{a}] | [{c}]   # {dl.NAME[a]} -> {dl.NAME[c]}" for rt, a, c in b) + "\n")
    f.write("\n".join(lines[i1:]) + "\n")
