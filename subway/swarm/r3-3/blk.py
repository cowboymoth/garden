# block-level annealer. Day = OPENER + permutation of blocks (each with variants) + END legs.
# score = arrival time of last day leg + PEN * missing non-tail stations
import sys, random, math, time, json
sys.path.insert(0, "/Users/arakelian/Desktop/garden/subway/swarm/percepta")
import dl
import os
TAILIDS = set(json.load(open(os.environ.get("TAILF","/Users/arakelian/Desktop/garden/subway/swarm/r3-3/tail3_ids.json"))))
def L(s): return [tuple(x.strip() for x in leg.split("|")) for leg in s.split(";") if leg.strip()]
def load(fn):
    t0 = None; opener = []; blocks = []; endl = []; cur = None
    for ln in open(fn):
        ln = ln.split("#")[0].rstrip()
        if not ln.strip(): continue
        if ln.startswith("T0"): h, m = ln.split()[1].split(":"); t0 = int(h)*3600+int(m)*60
        elif ln.startswith("OPEN:"): opener = L(ln[5:])
        elif ln.startswith("END:"): endl = L(ln[4:])
        elif ln.startswith("B "): cur = [ln[2:].strip(), []]; blocks.append(cur)
        else: cur[1].append(L(ln))
    return t0, opener, blocks, endl
t0, OPEN, BLOCKS, END = load(sys.argv[1])
mins = float(sys.argv[2]); rs = int(sys.argv[3]); outf = sys.argv[4]
PEN = float(sys.argv[5]) if len(sys.argv) > 5 else 240
random.seed(rs)
import os
DEAD = int(os.environ.get("DEAD", "74040")); LATE = float(os.environ.get("LATE", "10"))
if os.environ.get("T0"): h,m = os.environ["T0"].split(":"); t0 = int(h)*3600+int(m)*60
d = dl.Dec()
def legs_of(state):
    order, var = state
    out = list(OPEN)
    for b in order: out += BLOCKS[b][1][var[b]]
    return out + END
cache = {}
def ev(state):
    key = (tuple(state[0]), tuple(state[1]))
    if key in cache: return cache[key]
    r = d.ev(t0, legs_of(state))
    if not r: cache[key] = (1e12, 999, 0); return cache[key]
    miss = [m for m in r["miss"] if m not in TAILIDS]
    sc = r["end"] + PEN * len(miss) + LATE * max(0, r["end"] - DEAD)
    cache[key] = (sc, len(miss), r["end"]); return cache[key]
def hm(s): s=int(s); return f"{s//3600:02d}:{s//60%60:02d}:{s%60:02d}"
n = len(BLOCKS)
state = (list(range(n)), [0]*n)
if len(sys.argv) > 6:  # initial order file: names with optional :variant
    names = [b[0] for b in BLOCKS]; order=[]; var=[0]*n
    for tok in open(sys.argv[6]).read().split():
        nm, _, v = tok.partition(":"); i = names.index(nm); order.append(i); var[i] = int(v or 0)
    state = (order + [i for i in range(n) if i not in order], var)
cur = ev(state); best = cur; bs = (list(state[0]), list(state[1]))
print("start", cur[1], hm(cur[2]), flush=True)
def save():
    o, v = bs
    open(outf, "w").write(f"T0 {t0//3600:02d}:{t0//60%60:02d}\n" + "\n".join(" | ".join(x) for x in legs_of(bs)) + "\n")
    open(outf + ".order", "w").write(" ".join(f"{BLOCKS[i][0]}:{v[i]}" for i in o) + "\n")
save()
T = float(sys.argv[7]) if len(sys.argv) > 7 else 400.0
end = time.time() + mins*60; it = 0
while time.time() < end:
    it += 1
    o, v = list(state[0]), list(state[1]); mv = random.random()
    if mv < 0.35:
        i = random.randrange(n); x = o.pop(i); j = random.randrange(n); o.insert(j, x)
    elif mv < 0.55:
        i = random.randrange(n); j = random.randrange(n); o[i], o[j] = o[j], o[i]
    elif mv < 0.65:
        i = random.randrange(n-1); j = min(n, i + random.randint(2, 4)); o[i:j] = o[i:j][::-1]
    else:
        b = random.randrange(n)
        if len(BLOCKS[b][1]) > 1: v[b] = random.randrange(len(BLOCKS[b][1]))
        if random.random() < 0.5:
            i = o.index(b); x = o.pop(i); o.insert(max(0, min(len(o), i + random.randint(-3, 3))), x)
    st = (o, v); r = ev(st)
    if r[0] <= cur[0] or random.random() < math.exp(-(r[0]-cur[0])/T):
        state, cur = st, r
        if r[0] < best[0]:
            best = r; bs = (list(o), list(v)); save()
            print(f"it {it} miss {r[1]} end {hm(r[2])} score {hm(r[0])}", flush=True)
    if it % 500 == 0 and cur[0] > best[0] + 3600: state = (list(bs[0]), list(bs[1])); cur = best
print("DONE", it, best[1], hm(best[2]))
