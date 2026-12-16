"""Leg-by-leg: Percepta's own model clock (best_anchor.json) vs our model (PLAN.json from plan.py).
Usage: python3 compare.py best475.json"""
import json, sys
A = json.load(open("/Users/arakelian/Desktop/garden/subway/swarm/mo/best_anchor.json"))
P = json.load(open(sys.argv[1]))
acts = P["actions"]
hm = lambda t: "%02d:%02d" % (t // 3600 % 24, t // 60 % 60)
dur = lambda t: ("-" if t < 0 else "+") + "%d:%02d" % (abs(t) // 3600, abs(t) // 60 % 60)
EQ = {"R09": {"R09", "718"}, "D12": {"D12", "D13"}}
rides = [a for a in acts if a["Kind"] == "ride"]
def tabs(a): return a["T1s"]  # plan.py already writes absolute seconds (past midnight > 86400)
def t0abs(a): return a["T0s"]
j = 0; prev_d = None
print("%-4s %-34s %8s %8s %7s %7s  %s" % ("rt", "arrive at", "Percepta", "ours", "behind", "step", "ride-time diff"))
for an in A:
    ok = EQ.get(an["to"], {an["to"]})
    k = j
    while k < len(rides) and not (rides[k]["ToID"] in ok and rides[k]["Route"] in (an["route"], "D" if an["route"] == "B" else an["route"], "E" if an["route"] == "J" else an["route"])):
        k += 1
    if k == len(rides): print("no match", an); continue
    r = rides[k]; j = k + 1
    d = tabs(r) - an["arr"]
    ridediff = (tabs(r) - t0abs(r)) - (an["arr"] - an["dep"])
    print("%-4s %-34s %8s %8s %7s %7s  %s" % (an["route"], an["to_name"][:34], hm(an["arr"]), hm(tabs(r)), dur(d), dur(d - prev_d) if prev_d is not None else "", dur(ridediff)))
    prev_d = d
ride = sum(tabs(a) - t0abs(a) for a in rides)
walk = sum(tabs(a) - t0abs(a) for a in acts if a["Kind"] != "ride")
tot = P["total_seconds"]
print("\nours:     total %s  ride %s  walk %s  wait %s  boards %d" % (dur(tot), dur(ride), dur(walk), dur(tot - ride - walk), len(rides)))
print("Percepta: total +21:31  ride +15:16  walk +2:44  wait +3:30  boards 54   (77515/54970/9898/12647 s)")
