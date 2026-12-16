"""svc.py: what trains leave a station around a given time (weekday timetable).

Usage: python3 svc.py "Station name or [ID]" HH:MM [minutes=60]
Shows each departure: time, route, direction, and the next stops it makes,
so you can see express vs local patterns at that hour.
"""
import csv, sys, json, os, pickle
G = "/Users/arakelian/Desktop/garden/subway/gtfs/"
P = "/Users/arakelian/Desktop/garden/subway/.svc.pkl"
if not os.path.exists(P):
    parent, name = {}, {}
    for r in csv.DictReader(open(G + "stops.txt", encoding="utf-8-sig")):
        parent[r["stop_id"]] = r["parent_station"] or r["stop_id"]
        if r["location_type"] == "1": name[r["stop_id"]] = r["stop_name"]
    wk = {r["trip_id"]: (r["route_id"], r["trip_headsign"]) for r in csv.DictReader(open(G + "trips.txt")) if r["service_id"] == "Weekday" and r["route_id"] != "SI"}
    trips = {}
    for r in csv.DictReader(open(G + "stop_times.txt")):
        if r["trip_id"] in wk:
            h, m, s = map(int, r["departure_time"].split(":"))
            trips.setdefault(r["trip_id"], []).append((int(r["stop_sequence"]), parent[r["stop_id"]], h * 3600 + m * 60 + s))
    for v in trips.values(): v.sort()
    pickle.dump((name, wk, trips), open(P, "wb"))
name, wk, trips = pickle.load(open(P, "rb"))
q = sys.argv[1]; hh, mm = map(int, sys.argv[2].split(":")); t0 = hh * 3600 + mm * 60
win = int(sys.argv[3]) * 60 if len(sys.argv) > 3 else 3600
ids = [q[1:-1]] if q.startswith("[") else [k for k, v in name.items() if v == q]
if not ids: sys.exit(f"no station named {q!r}")
rows = []
for tid, v in trips.items():
    for i, (_, s, t) in enumerate(v):
        for off in (0, 86400):
            if s in ids and t0 <= t - 0 + 0 and False: pass
        tt = t % 86400 if t >= 86400 else t
        if s in ids and i + 1 < len(v) and (t0 <= t < t0 + win or t0 <= t - 86400 < t0 + win):
            nxt = ", ".join(name[x[1]] for x in v[i + 1:i + 7])
            rows.append((t if t0 <= t < t0 + win else t - 86400, wk[tid][0], wk[tid][1], s, nxt, len(v) - i - 1))
for t, r, hs, s, nxt, n in sorted(rows):
    print(f"{t//3600:02d}:{t//60%60:02d} {r:3s} [{s}] to {hs:28.28s} next: {nxt} ... (+{n} stops)")
