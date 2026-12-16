# shared helpers for r3-1: pool of legs, W/F-ending objective, fast decoder
import sys, json, csv, pickle, random
sys.path.insert(0, "/Users/arakelian/Desktop/garden/subway/swarm/r3-1")
from dl import Dec, parse_lines, NAME, SERVED, fmt
D = "/Users/arakelian/Desktop/garden/subway/"
name, wk, trips = pickle.load(open(D + ".svc.pkl", "rb"))
dirn = {r["trip_id"]: r["direction_id"] for r in csv.DictReader(open(D + "gtfs/trips.txt")) if r["service_id"] == "Weekday"}
ALL = set(NAME)
# longest stop pattern per (route, dir)
pat = {}
for tid, v in trips.items():
    rt = wk[tid][0]; d = dirn.get(tid)
    seq = [s for _, s, _ in v]
    k = (rt, d)
    if k not in pat or len(seq) > len(pat[k]): pat[k] = seq
nroutes = {}
for rt, ss in SERVED.items():
    for s in ss: nroutes.setdefault(s, set()).add(rt)
term = set()
for seq in pat.values(): term.add(seq[0]); term.add(seq[-1])
KEY = {s for s in ALL if len(nroutes.get(s, ())) >= 2} | term
def leg(rt, a, b): return (rt, "[" + a + "]", "[" + b + "]")
def build_pool():
    pool = []
    for (rt, d), seq in pat.items():
        ks = [i for i, s in enumerate(seq) if s in KEY]
        for x in range(len(ks)):
            for y in range(x + 1, len(ks)):
                pool.append(leg(rt, seq[ks[x]], seq[ks[y]]))
    return list(dict.fromkeys(pool))
def legs_from_file(fn):
    t0, legs = parse_lines(open(fn).read().splitlines())
    return t0, legs
def write_plan(fn, t0, legs):
    with open(fn, "w") as f:
        f.write(f"T0 {t0//3600:02d}:{t0//60%60:02d}\n")
        for rt, a, b in legs:
            f.write(f"{rt} | {a} | {b}\n")
GROUPS = [set("1 2 3".split()), set("4 5 6 6X".split()), set("7 7X".split()), set("A C E".split()), set("B D F FX M".split()), set("N Q R W".split()), set("J Z".split()), {"L"}, {"G"}, {"GS"}, {"FS"}, {"H"}]
def grp(rt):
    for i, g in enumerate(GROUPS):
        if rt in g: return i
    return -1
xfer = set()
for r in csv.DictReader(open(D + "gtfs/transfers.txt")):
    if r["from_stop_id"] != r["to_stop_id"]: xfer.add(r["from_stop_id"]); xfer.add(r["to_stop_id"])
KEY2 = {s for s in ALL if len({grp(r) for r in nroutes.get(s, ())}) >= 2} | term | (xfer & ALL)
def build_pool2(extra=()):
    K = KEY2 | set(extra)
    pool = []
    for (rt, d), seq in pat.items():
        ks = [i for i, s in enumerate(seq) if s in K]
        for x in range(len(ks)):
            for y in range(x + 1, len(ks)):
                pool.append(leg(rt, seq[ks[x]], seq[ks[y]]))
    return list(dict.fromkeys(pool))
