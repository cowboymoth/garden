# backprop.py PLAN.json [target_finish_shift_s]
# For the fixed leg structure, compute for each action the LATEST time you could
# arrive at its start and still reach the finish by (finish - shift).
# Ride legs may switch to another trip of the same route with the same stop list.
import csv, json, sys
from collections import defaultdict
G = "/Users/arakelian/Desktop/garden/subway/gtfs/"
plan = json.load(open(sys.argv[1])); shift = int(sys.argv[2]) if len(sys.argv) > 2 else 60
def hms(s):
    h, m, x = map(int, s.split(":")); return h*3600+m*60+x
parent = {}
for r in csv.DictReader(open(G+"stops.txt", encoding="utf-8-sig")):
    parent[r["stop_id"]] = r["parent_station"] or r["stop_id"]
wk = {r["trip_id"]: r["route_id"] for r in csv.DictReader(open(G+"trips.txt")) if r["service_id"] == "Weekday"}
st = defaultdict(list)
for r in csv.DictReader(open(G+"stop_times.txt")):
    if r["trip_id"] in wk: st[r["trip_id"]].append((int(r["stop_sequence"]), parent[r["stop_id"]], hms(r["arrival_time"]), hms(r["departure_time"])))
for v in st.values(): v.sort()
# index: (from,to,stoplist) -> list of (dep,arr)
idx = defaultdict(list)
def key(trip, b, e):
    v = st[trip]; return tuple(x[1] for x in v[b:e+1])
need = {}
for a in plan["actions"]:
    if a["Kind"] == "ride": need[tuple(a["Stops"])] = 1
for t, v in st.items():
    ids = [x[1] for x in v]
    for k in need:
        if k[0] in ids:
            i = ids.index(k[0])
            if tuple(ids[i:i+len(k)]) == k:
                idx[k].append((v[i][3], v[i+len(k)-1][2], wk[t]))
acts = plan["actions"]
R = acts[-1]["T1s"] - shift  # required arrival at end of last action
chg = plan["chg_s"]
out = []
for i in range(len(acts)-1, -1, -1):
    a = acts[i]
    if a["Kind"] == "walk":
        R = R - (a["T1s"] - a["T0s"]); out.append((i, a, R, None)); continue
    k = tuple(a["Stops"]); off = a["DayOffset"]
    cands = [(d+off, r+off) for d, r, rt in idx[k] if r+off <= R]
    # also same-day/next-day variants
    cands += [(d+off-86400, r+off-86400) for d, r, rt in idx[k] if r+off-86400 <= R and off]
    if not cands: out.append((i, a, None, None)); print("no trip for", i); break
    d, r = max(cands)
    prev_walk = i > 0 and (acts[i-1]["Kind"] == "walk" or acts[i-1]["TripID"] == a["TripID"])
    R = d - (0 if prev_walk else chg)
    out.append((i, a, R, d))
for i, a, R, d in reversed(out):
    fmt = lambda s: "%s%02d:%02d:%02d" % ("+1 " if s >= 86400 else "", s//3600%24, s//60%60, s%60) if s is not None else "--"
    slack = (R - (a["T0s"] if a["Kind"]=="walk" else a["T0s"] - (0 if i>0 and (acts[i-1]["Kind"]=="walk" or acts[i-1]["TripID"]==a["TripID"]) else chg))) if R is not None else None
    print(f"{i:3d} {a['Kind']:4s} {a['Route']:3s} {a['From'][:22]:22s}->{a['To'][:22]:22s} actual {fmt(a['T0s'])} need-by {fmt(R)}  ({(slack or 0)//60:+d} min)")
