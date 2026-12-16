# rem.py plan.json : list missing stations excluding those the 22:59 late N covers
import json, csv, sys
NSET = set("R01 R03 R04 R05 R06 R08 R09 R11 R13 R14 R15 R16 R17 R18 R19 R20 R21 R22 R23 R24 R25 R26 R27 R28 R29 R30 R31 R32 R33 R34 R35 R36 R39 R40 R41 N02 N03 N04 N05 N06 N07 N08 N09 N10 D43".split())
name = {r["stop_id"]: r["stop_name"] for r in csv.DictReader(open("/Users/arakelian/Desktop/garden/subway/gtfs/stops.txt", encoding="utf-8-sig")) if r["location_type"] == "1"}
d = json.load(open(sys.argv[1])); seen = set()
cut = 10**9
if len(sys.argv) > 2:
    h, m = map(int, sys.argv[2].split(":")); cut = h*3600+m*60
for a in d["actions"]:
    if a["Kind"] == "ride" and a["T1s"] <= cut: seen.update(a["Stops"])
allids = set(json.load(open("/Users/arakelian/Desktop/garden/subway/.served.json"))["name"])
# restrict to stations served by some weekday trip
served = set(); [served.update(v) for k, v in json.load(open("/Users/arakelian/Desktop/garden/subway/.served.json"))["served"].items() if k != "SI"]
miss = sorted((served - seen) - NSET)
print(len(seen & served), "covered;", len(miss), "non-N missing;", len((served - seen) & NSET), "N-set missing")
print(" ".join(f"{name[m]}[{m}]" for m in miss))
