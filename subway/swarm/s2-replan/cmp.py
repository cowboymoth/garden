# cmp.py res_TAG.tsv [res_TAG2.tsv ...] : per-day table vs rigid + median / 25th pct of the change
import sys, statistics
def sec(t):
    if t in ("FAIL", None): return None
    h, m, s = map(int, t.split(":")); return h*3600+m*60+s
def hms(x):
    sg = "-" if x < 0 else "+"; x = abs(int(x)); return f"{sg}{x//3600}:{x%3600//60:02d}:{x%60:02d}"
def load(f): return {l.split()[1]: l.split() for l in open(f) if l.strip()}
base = load("/Users/arakelian/Desktop/garden/subway/swarm/s2-replan/rigid.tsv")
test = set(open("/Users/arakelian/Desktop/garden/subway/swarm/s2-replan/days_test.txt").read().split())
for f in sys.argv[1:]:
    r = load(f); print("==", f)
    for grp in ("train", "test", "all"):
        ds = []
        for d in sorted(r):
            if grp == "train" and d in test or grp == "test" and d not in test: continue
            a, b = sec(base[d][2]), sec(r[d][2])
            if a is None or b is None: print("  FAIL", d); continue
            ds.append(b - a)
            if grp != "all": print(f"  {d} rigid {base[d][2]:>9} new {r[d][2]:>9} chg {hms(b-a):>9} replans {r[d][3]:>3} {r[d][4]}")
        if ds:
            q = statistics.quantiles(ds, n=4) if len(ds) > 1 else [ds[0]]*3
            print(f"  [{grp}] n={len(ds)} median chg {hms(statistics.median(ds))}  p25 {hms(q[0])}  p75 {hms(q[2])}  best {hms(min(ds))}  worst {hms(max(ds))}  better {sum(x<0 for x in ds)} worse {sum(x>0 for x in ds)}  mean {hms(sum(ds)/len(ds))}")
