"""verify.py: independently re-check a plan.json against the raw MTA timetable.

It checks four things, without reusing any solver code:
  1. every ride is a real weekday trip, boarding and alighting at the stated
     stops at the stated times;
  2. the steps line up in time (you never board before you can get there);
  3. walking/running legs imply a sane pace;
  4. every subway station got a train stop with the runner aboard.
Usage: python3 verify.py [plan.json]
"""
import csv, json, math, sys
from collections import defaultdict

import os
G = (os.environ.get("GTFS_DIR", "").rstrip("/") + "/") if os.environ.get("GTFS_DIR") else "/Users/arakelian/Desktop/garden/subway/gtfs/"
plan = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "/Users/arakelian/Desktop/garden/subway/plan.json"))

def hms(s):
    h, m, x = map(int, s.split(":")); return h * 3600 + m * 60 + x

parent, coords = {}, {}
for r in csv.DictReader(open(G + "stops.txt", encoding="utf-8-sig")):
    parent[r["stop_id"]] = r["parent_station"] or r["stop_id"]
    if r["location_type"] == "1":
        coords[r["stop_id"]] = (float(r["stop_lat"]), float(r["stop_lon"]))
wk = {r["trip_id"]: r["route_id"] for r in csv.DictReader(open(G + "trips.txt", encoding="utf-8-sig"))
      if r["service_id"] == "Weekday" and r["route_id"] != "SI"}
st = defaultdict(list)
for r in csv.DictReader(open(G + "stop_times.txt", encoding="utf-8-sig")):
    if r["trip_id"] in wk:
        st[r["trip_id"]].append((int(r["stop_sequence"]), parent[r["stop_id"]], hms(r["arrival_time"]), hms(r["departure_time"])))
all_stations = {s for v in st.values() for _, s, _, _ in v}
for v in st.values(): v.sort()

def dist(a, b):
    (la1, lo1), (la2, lo2) = coords[a], coords[b]
    p = math.pi / 180
    h = math.sin((la2 - la1) * p / 2) ** 2 + math.cos(la1 * p) * math.cos(la2 * p) * math.sin((lo2 - lo1) * p / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(h))

errors, visited, first_seen = [], set(), {}
prev_end, prev_kind, prev_trip = None, None, None
walk_m = 0; max_pace = 0
for i, a in enumerate(plan["actions"]):
    if a["Kind"] == "ride":
        v = st.get(a["TripID"])
        if not v: errors.append(f"{i}: unknown trip {a['TripID']}"); continue
        off = a["DayOffset"]
        b, e = v[a["BoardSeq"]], v[a["AlightSeq"]]
        if b[1] != a["FromID"] or e[1] != a["ToID"]: errors.append(f"{i}: stop mismatch")
        if b[3] + off != a["T0s"] or e[2] + off != a["T1s"]: errors.append(f"{i}: time mismatch")
        if prev_end is not None:
            same_train = prev_kind == "ride" and prev_trip == a["TripID"]
            need = 0 if (same_train or prev_kind == "walk") else plan["chg_s"]
            if a["T0s"] < prev_end + need: errors.append(f"{i}: boards {a['T0s']-prev_end}s after arriving (need {need})")
        for k in range(a["BoardSeq"], a["AlightSeq"] + 1):
            s = v[k][1]
            if s not in visited:
                visited.add(s); first_seen[s] = v[k][2] + off
        prev_end, prev_kind, prev_trip = a["T1s"], "ride", a["TripID"]
    else:
        d = dist(a["FromID"], a["ToID"])
        t = a["T1s"] - a["T0s"]
        if prev_end is not None and a["T0s"] < prev_end: errors.append(f"{i}: walk starts early")
        walk_m += d * plan["detour"]
        if d > 400:
            max_pace = max(max_pace, d * plan["detour"] / max(1, t - plan["walk_overhead_s"]))
        prev_end, prev_kind = a["T1s"], "walk"

first = plan["actions"][0]["T0s"]
finish = max(first_seen.values())
T = finish - first
print(f"rides: {sum(a['Kind']=='ride' for a in plan['actions'])}, walks: {sum(a['Kind']=='walk' for a in plan['actions'])}")
print(f"stations stopped at: {len(visited)} / {len(all_stations)} served by weekday subway trips")
print(f"missing: {sorted(all_stations - visited)}")
print(f"street distance on foot: {walk_m/1609:.1f} mi, fastest pace used: {max_pace*2.237:.1f} mph")
print(f"elapsed (first train -> last new station): {T//3600}:{T//60%60:02d}:{T%60:02d}")
print("ERRORS:" if errors else "no timing/stop errors", errors[:20])
