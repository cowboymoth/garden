# sa.py: simulated annealing over a leg list, scored by a private copy of the
# solver's own PLAN-mode decoder (dec/dec, SERVE mode).  Final answers are
# always re-checked with the shared plan.py + verify.py.
# usage: python3 sa.py seed.txt out.txt seconds [seed]
import json, math, os, pickle, random, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
name, wk, trips = pickle.load(open("/Users/arakelian/Desktop/garden/subway/.svc.pkl", "rb"))
C = json.load(open("/Users/arakelian/Desktop/garden/subway/.served.json"))
served = {k: set(v) for k, v in C["served"].items()}
byname = {}
for k, v in name.items():
    byname.setdefault(v, []).append(k)

env = dict(os.environ, SERVE="1", GOMAXPROCS="1")
P = subprocess.Popen([HERE + "/dec/dec"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=env, bufsize=1)
P.stdout.readline()  # "loaded ..."


def decode(t0, legs, out=""):
    P.stdin.write(json.dumps({"T0": t0, "Legs": [{"Route": r, "From": a, "To": b} for r, a, b in legs], "Out": out}) + "\n")
    P.stdin.flush()
    r = json.loads(P.stdout.readline())
    r["miss"] = r["miss"] or []
    return r


def score(res):
    miss = len(res["miss"])
    end = res["finish"] if miss == 0 and res["finish"] else res["now"]
    return end - res["first"] + 3000 * miss + 20000 * res["bad"], miss


def read_plan(fn):
    t0, legs = 6000, []
    for ln in open(fn):
        ln = ln.split("#")[0].strip()
        if not ln:
            continue
        if ln.startswith("T0"):
            h, m = ln.split()[1].split(":")
            t0 = int(h) * 3600 + int(m) * 60
            continue
        rt, a, b = [x.strip() for x in ln.split("|")]

        def res(n):
            if n.startswith("["):
                return n[1:-1]
            c = [s for s in served.get(rt, []) if name.get(s) == n]
            if len(c) != 1:
                raise SystemExit(f"unresolved {rt} {n} {c}")
            return c[0]
        legs.append((rt, res(a), res(b)))
    return t0, legs


def write_plan(fn, t0, legs, comment=""):
    with open(fn, "w") as f:
        if comment:
            f.write("# " + comment + "\n")
        f.write(f"T0 {t0//3600:02d}:{t0//60%60:02d}\n")
        for r, a, b in legs:
            f.write(f"{r} | [{a}] | [{b}]   # {name[a]} -> {name[b]}\n")


# ---- pool of candidate legs: segments of each route pattern between key stations
cnt = {}
for r, ss in served.items():
    if r == "SI":
        continue
    for s in ss:
        cnt[s] = cnt.get(s, 0) + 1
pats = {}
for tid, v in trips.items():
    r = wk[tid][0]
    if r == "SI":
        continue
    seq = tuple(s for _, s, _ in v)
    pats.setdefault((r, seq), 0)
    pats[(r, seq)] += 1
pool = {}
for (r, seq), n in pats.items():
    if n < 3:
        continue
    key = [i for i, s in enumerate(seq) if i == 0 or i == len(seq) - 1 or cnt.get(s, 0) >= 2]
    for x in range(len(key)):
        for y in range(x + 1, min(len(key), x + 7)):
            i, j = key[x], key[y]
            leg = (r, seq[i], seq[j])
            cov = frozenset(seq[i:j + 1])
            if leg not in pool or len(cov) < len(pool[leg]):
                pool[leg] = cov
    leg = (r, seq[0], seq[-1])
    pool.setdefault(leg, frozenset(seq))
bystation = {}
for leg, cov in pool.items():
    for s in cov:
        bystation.setdefault(s, []).append(leg)


def mutate(t0, legs, miss, rng):
    L = list(legs)
    n = len(L)
    k = rng.random()
    if k < 0.28 and n > 2:  # move block
        b = 1 + rng.randrange(min(6, n))
        i = rng.randrange(n - b + 1)
        blk = L[i:i + b]
        del L[i:i + b]
        j = rng.randrange(len(L) + 1)
        L[j:j] = blk
    elif k < 0.40 and n > 2:  # swap
        i, j = rng.randrange(n), rng.randrange(n)
        L[i], L[j] = L[j], L[i]
    elif k < 0.45:  # flip
        i = rng.randrange(n)
        r, a, b = L[i]
        L[i] = (r, b, a)
    elif k < 0.55 and n > 3:  # delete
        del L[rng.randrange(n)]
    elif k < 0.80:  # insert a leg covering a missing station (or random)
        if miss and rng.random() < 0.8:
            s = rng.choice(miss)
            cands = bystation.get(s)
            if not cands:
                return t0, L
            leg = rng.choice(cands)
        else:
            leg = rng.choice(list(pool))
        L.insert(rng.randrange(n + 1), leg)
    elif k < 0.90:  # replace a leg with a pool leg sharing its route and an endpoint
        i = rng.randrange(n)
        r, a, b = L[i]
        cands = [lg for lg in bystation.get(a, []) + bystation.get(b, []) if lg[0] == r or rng.random() < 0.1]
        if cands:
            L[i] = rng.choice(cands)
    else:
        t0 = max(0, t0 + rng.choice([-1, 1]) * rng.choice([60, 300, 600, 1200]))
    return t0, L


def anneal(t0, legs, secs, seed, T_hi=300, T_lo=5, log=None):
    rng = random.Random(seed)
    res = decode(t0, legs)
    cur = (t0, legs, *score(res), res["miss"])
    best = cur
    start = time.time()
    it = 0
    while time.time() - start < secs:
        it += 1
        if it % 3000 == 0 and cur[2] > best[2] + 1200:
            cur = best
        frac = (time.time() - start) / secs
        T = T_hi * (T_lo / T_hi) ** frac
        nt0, nl = mutate(cur[0], cur[1], cur[4], rng)
        if not nl:
            continue
        r = decode(nt0, nl)
        sc, miss = score(r)
        if sc <= cur[2] or rng.random() < math.exp(-(sc - cur[2]) / T):
            cur = (nt0, nl, sc, miss, r["miss"])
            if sc < best[2]:
                best = cur
                if log:
                    print(f"[{time.time()-start:5.0f}s it {it}] best {sc//3600}:{sc//60%60:02d}:{sc%60:02d} miss {miss} legs {len(nl)}", flush=True)
    return best, it


if __name__ == "__main__":
    seedf, outf, secs = sys.argv[1], sys.argv[2], float(sys.argv[3])
    sd = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    t0, legs = read_plan(seedf)
    best, it = anneal(t0, legs, secs, sd, log=True)
    print("iterations", it)
    write_plan(outf, best[0], best[1], f"sa from {seedf} score {best[2]} miss {best[3]}")
    print("wrote", outf)
