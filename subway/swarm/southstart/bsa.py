# bsa.py: block-level annealing. A blocks file has sections:
#   T0 01:10
#   ## name            (normal block)
#   ## name opt        (optional block: search may switch it on/off)
#   ## name fixed      (stays in place at the front, in file order)
#   ROUTE | From | To  (legs, same syntax as plan.py)
# The search reorders blocks, reverses them, toggles optional ones, shifts T0.
# usage: python3 bsa.py blocks.txt out.txt seconds [seed]
import json, math, random, sys, time
sys.argv, _args = sys.argv[:1], sys.argv[1:]
import sa  # reuses decoder pipe, name resolution
sys.argv = [sys.argv[0]] + _args


def read_blocks(fn):
    t0, blocks, cur = 6000, [], None
    for ln in open(fn):
        raw = ln.strip()
        if raw.startswith("##"):
            parts = raw[2:].split()
            cur = {"name": parts[0], "opt": "opt" in parts[1:], "fixed": "fixed" in parts[1:], "last": "last" in parts[1:], "on": "off" not in parts[1:], "norev": "norev" in parts[1:], "legs": []}
            blocks.append(cur)
            continue
        ln = ln.split("#")[0].strip()
        if not ln:
            continue
        if ln.startswith("T0"):
            h, m = ln.split()[1].split(":")
            t0 = int(h) * 3600 + int(m) * 60
            continue
        rt, a, b = [x.strip() for x in ln.split("|")]
        cur["legs"].append((rt, a, b))
    # resolve names
    for bl in blocks:
        out = []
        for rt, a, b in bl["legs"]:
            def res(n):
                if n.startswith("["):
                    return n[1:-1]
                c = [s for s in sa.served.get(rt, []) if sa.name.get(s) == n]
                if len(c) != 1:
                    raise SystemExit(f"unresolved {rt} {n} {c}")
                return c[0]
            out.append((rt, res(a), res(b)))
        bl["legs"] = out
    return t0, blocks


def flat(blocks):
    L = []
    for b in blocks:
        if b["on"]:
            L += b["legs"]
    return L


def rev(b):
    nb = dict(b)
    nb["legs"] = [(r, y, x) for r, x, y in reversed(b["legs"])]
    nb["rev"] = not b.get("rev", False)
    return nb


def evaluate(t0, blocks):
    r = sa.decode(t0, flat(blocks))
    return sa.score(r)[0], r


def mutate(t0, blocks, rng, nfix):
    B = [dict(b) for b in blocks]
    nlast = sum(1 for b in B if b.get("last"))
    n = len(B) - nlast
    k = rng.random()
    movable = list(range(nfix, n))
    if k < 0.40 and len(movable) > 1:
        i = rng.choice(movable)
        b = B.pop(i)
        j = rng.randrange(nfix, n)
        B.insert(j, b)
    elif k < 0.60 and len(movable) > 1:
        i, j = rng.choice(movable), rng.choice(movable)
        B[i], B[j] = B[j], B[i]
    elif k < 0.70:
        i = rng.choice(movable)
        if not B[i].get("norev"):
            B[i] = rev(B[i])
    elif k < 0.85:
        opts = [i for i in movable if B[i]["opt"]]
        if opts:
            i = rng.choice(opts)
            B[i]["on"] = not B[i]["on"]
    elif k < 0.93 and len(movable) > 2:  # move a run of 2-4 consecutive blocks
        m = 2 + rng.randrange(3)
        i = rng.randrange(nfix, max(nfix + 1, n - m + 1))
        if i + m > n:
            return t0, B
        seg = B[i:i + m]
        del B[i:i + m]
        j = rng.randrange(nfix, n - m + 1)
        B[j:j] = seg
    else:
        t0 = max(0, t0 + rng.choice([-1, 1]) * rng.choice([60, 300, 600]))
    return t0, B


def anneal(t0, blocks, secs, seed, T_hi=600, T_lo=10):
    rng = random.Random(seed)
    nfix = sum(1 for b in blocks if b["fixed"])
    sc, r = evaluate(t0, blocks)
    cur = (sc, t0, blocks)
    best = cur
    start = time.time()
    it = 0
    while time.time() - start < secs:
        it += 1
        if it % 4000 == 0 and cur[0] > best[0] + 1800:
            cur = best
        frac = (time.time() - start) / secs
        T = T_hi * (T_lo / T_hi) ** frac
        nt0, nb = mutate(cur[1], cur[2], rng, nfix)
        sc, r = evaluate(nt0, nb)
        if sc <= cur[0] or rng.random() < math.exp(-(sc - cur[0]) / T):
            cur = (sc, nt0, nb)
            if sc < best[0]:
                best = cur
                print(f"[{time.time()-start:5.0f}s it {it}] best {sc//3600}:{sc//60%60:02d}:{sc%60:02d} miss {len(r['miss'])}", flush=True)
    return best, it


def write_blocks(fn, t0, blocks, comment=""):
    with open(fn, "w") as f:
        if comment:
            f.write("# " + comment + "\n")
        f.write(f"T0 {t0//3600:02d}:{t0//60%60:02d}\n")
        for b in blocks:
            flags = (" fixed" if b["fixed"] else "") + (" last" if b.get("last") else "") + (" opt" if b["opt"] else "") + ("" if b["on"] else " off") + (" norev" if b.get("norev") else "")
            f.write(f"## {b['name']}{flags}\n")
            for r, x, y in b["legs"]:
                f.write(f"{r} | [{x}] | [{y}]   # {sa.name[x]} -> {sa.name[y]}\n")


if __name__ == "__main__":
    fn, outf, secs = sys.argv[1], sys.argv[2], float(sys.argv[3])
    seed = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    t0, blocks = read_blocks(fn)
    sc, r = evaluate(t0, blocks)
    print("start", sc // 3600, sc // 60 % 60, "miss", len(r["miss"]), r["miss"][:20])
    best, it = anneal(t0, blocks, secs, seed)
    print("iterations", it)
    write_blocks(outf, best[1], best[2], f"bsa score {best[0]}")
    sa.write_plan(outf.replace(".txt", "_plan.txt"), best[1], flat(best[2]))
    print("wrote", outf)
