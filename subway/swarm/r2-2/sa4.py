# SA over ORDER/VARIANT of macro-blocks (each block = list of legs); morning prefix + ending suffix fixed.
# usage: python3 ls3.py blocks.txt iters seed pen Tmax out.txt
# blocks.txt: "PREFIX" section, then "== name" blocks, variants separated by a line "--", "SUFFIX" section at end.
import sys, random, math, time
import dl
bf, iters, seed, PEN, Tmax, outf = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), sys.argv[6]
random.seed(seed)
sec = None; pre = []; suf = []; blocks = []
for ln in open(bf).read().splitlines():
    s = ln.split("#")[0].strip() if not ln.startswith("T0") else ln.strip()
    if ln.startswith("PREFIX"): sec = "pre"; continue
    if ln.startswith("SUFFIX"): sec = "suf"; continue
    if ln.startswith("=="): sec = "blk"; blocks.append([ln[2:].strip(), [[]]]); continue
    if ln.strip() == "--": blocks[-1][1].append([]); continue
    if not s: continue
    if sec == "pre": pre.append(s)
    elif sec == "suf": suf.append(s)
    else: blocks[-1][1][-1].append(s)
t0, preL = dl.parse_lines(pre); _, sufL = dl.parse_lines(suf)
B = [(nm, [dl.parse_lines(v)[1] for v in vs]) for nm, vs in blocks]
dec = dl.Dec()
def build(st):
    legs = list(preL)
    for bi, vi, on in st:
        if on: legs += B[bi][1][vi]
    return legs + sufL
import re
def arr(line):
    m = re.match(r"(\+1 )?\d\d:\d\d:\d\d-(\+1 )?(\d\d):(\d\d):(\d\d)", line)
    return (86400 if m.group(2) else 0) + int(m.group(3))*3600 + int(m.group(4))*60 + int(m.group(5))
def dep(line):
    m = re.match(r"(\+1 )?(\d\d):(\d\d):(\d\d)", line)
    return (86400 if m.group(1) else 0) + int(m.group(2))*3600 + int(m.group(3))*60 + int(m.group(4))
def ev(st):
    r = dec.ev(t0, build(st), log=False)
    if r is None: return 1e12, None
    legs = list(preL)
    for bi, vi, on in st:
        if on: legs += B[bi][1][vi]
    r2 = dec.ev(t0, legs, log=False)
    if r2 is None: return 1e12, None
    r["dit"] = r2["end"]
    return r["end"] + 0.3*r2["end"] + PEN*len(r["miss"]), r
    dit = [l for l in r["log"] if "ride F   Coney Island-Stillwell Av" in l and "Forest Hills" in l]
    key = dep(dit[-1]) if dit else r["end"]
    r["dit"] = key
    return key + PEN * len(r["miss"]), r
# initial: file order, variant 0, all on
cur = [(i, 0, True) for i in range(len(B))]
cs, cr = ev(cur); best = (cs, cur[:], cr)
print("start", dl.fmt(cr["end"]), len(cr["miss"]), flush=True)
for it in range(iters):
    T = Tmax * (5.0 / Tmax) ** (it / iters)
    nb = cur[:]; n = len(nb); m = random.random()
    if m < 0.35:
        i = random.randrange(n); x = nb.pop(i); nb.insert(random.randrange(n), x)
    elif m < 0.55:
        i, j = random.sample(range(n), 2); nb[i], nb[j] = nb[j], nb[i]
    elif m < 0.75:
        i = random.randrange(n); bi, vi, on = nb[i]; nv = len(B[bi][1])
        if nv == 1: continue
        nb[i] = (bi, random.randrange(nv), on)
    elif m < 0.85:
        i = random.randrange(n); bi, vi, on = nb[i]; nb[i] = (bi, vi, not on)
    else:
        i = random.randrange(n - 1); j = min(n, i + random.randint(2, 4)); nb[i:j] = nb[i:j][::-1]
    s, r = ev(nb)
    if r is None: continue
    if s <= cs or random.random() < math.exp(-(s - cs) / T):
        cur, cs, cr = nb, s, r
        if s < best[0]:
            best = (s, nb[:], r)
            print(f"it {it} best dit {dl.fmt(r['dit'])} end {dl.fmt(r['end'])} miss {len(r['miss'])}", flush=True)
s, st, r = best
print("BEST", dl.fmt(r["end"]), "elapsed", dl.fmt(r["end"] - r["first"]), "miss", [dl.NAME[m] for m in r["miss"]])
with open(outf, "w") as f:
    f.write("\n".join(pre) + "\n")
    for bi, vi, on in st:
        if on:
            f.write(f"# {B[bi][0]} v{vi}\n")
            for rt, a, b in B[bi][1][vi]: f.write(f"{rt} | {a} | {b}\n")
    f.write("\n".join(suf) + "\n")
