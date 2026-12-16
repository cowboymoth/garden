"""plan.py: turn a human-readable plan into a legs file and decode it.

Plan format, one leg per line:  ROUTE | From station | To station
Use a GTFS id in brackets to disambiguate, e.g.  2 | [222] | Wakefield-241 St
Lines starting with # are comments; "T0 01:40" sets the start time.
Usage: python3 plan.py myplan.txt [--complete]
  writes myplan.legs and myplan.json (checkable with verify.py) and prints the timeline.
  --complete: after your legs, greedily sweep up missed stations (shows the cost of what you left out).
"""
import csv, json, os, subprocess, sys
G = "/Users/arakelian/Desktop/garden/subway/gtfs/"
cache = "/Users/arakelian/Desktop/garden/subway/.served.json"
if not os.path.exists(cache):
    parent, name = {}, {}
    for r in csv.DictReader(open(G + "stops.txt", encoding="utf-8-sig")):
        parent[r["stop_id"]] = r["parent_station"] or r["stop_id"]
        if r["location_type"] == "1": name[r["stop_id"]] = r["stop_name"]
    wk = {r["trip_id"]: r["route_id"] for r in csv.DictReader(open(G + "trips.txt")) if r["service_id"] == "Weekday"}
    served = {}
    for r in csv.DictReader(open(G + "stop_times.txt")):
        rt = wk.get(r["trip_id"])
        if rt: served.setdefault(rt, set()).add(parent[r["stop_id"]])
    json.dump({"name": name, "served": {k: sorted(v) for k, v in served.items()}}, open(cache, "w"))
C = json.load(open(cache)); name, served = C["name"], C["served"]
src = sys.argv[1]; t0 = 6000; legs = []; bad = []
for ln in open(src):
    ln = ln.split("#")[0].strip()
    if not ln: continue
    if ln.startswith("T0"):
        h, m = ln.split()[1].split(":"); t0 = int(h) * 3600 + int(m) * 60; continue
    rt, a, b = [x.strip() for x in ln.split("|")]
    def res(n):
        if n.startswith("["): return n[1:-1]
        c = [s for s in served.get(rt, []) if name.get(s) == n]
        if len(c) != 1: bad.append((rt, n, c)); return None
        return c[0]
    fa, fb = res(a), res(b)
    if fa and fb: legs.append({"Route": rt, "From": fa, "To": fb})
if bad: print("UNRESOLVED:", bad)
out = src.rsplit(".", 1)[0] + ".legs"
json.dump({"T0": t0, "Legs": legs}, open(out, "w"))
env = dict(os.environ, PLAN="1", GOMAXPROCS="2", PLANOUT=src.rsplit(".", 1)[0] + ".json")
if "--complete" in sys.argv: env["COMPLETE"] = "1"
r = subprocess.run(["/Users/arakelian/Desktop/garden/subway/solver", "-legs", out], env=env, capture_output=True, text=True)
print("\n".join(l for l in r.stdout.splitlines() if not l.startswith("loaded")))
