"""Turn Percepta's published "best" route (window.SUBWAY_DATA.best in their
subway-challenge-stack.html, replayed on historical day 2026-05-26) into a plan.py file.
One plan leg per Percepta ride. Also writes best_anchor.json: Percepta's own clock
(arrival at end of each ride) so we can compare against our model leg by leg."""
import json
D = json.load(open("/Users/arakelian/Desktop/garden/subway/swarm/mo/percepta_subway_data.json"))
st = D["stations"]; b = D["best"]; T0 = b["start"] - 86400  # 95587 s = 26:33:07 -> 02:33:07
hm = lambda t: "%02d:%02d:%02d" % (t // 3600 % 24, t // 60 % 60, t % 60)
lines = ["# SOURCE: Percepta stack page, SUBWAY_DATA.best (their model route, day 2026-05-26, total 77515 s = 21:31:55)",
         "# Every leg below is KNOWN (Percepta's published ride list); times in comments are THEIR model clock.",
         "T0 %02d:%02d" % (T0 // 3600, T0 // 60 % 60)]
anchors = []
for L in b["legs"]:
    if L[0] == "w":
        if L[1] != L[2]:
            lines.append("#   run/walk %s -> %s (%s-%s)" % (st[L[1]][1], st[L[2]][1], hm(T0 + L[3]), hm(T0 + L[4])))
        continue
    rt, s = L[1], L[2]
    a, z = st[s[0][0]], st[s[-1][0]]
    lines.append("%s | [%s] | [%s]   # %s %s -> %s %s" % (rt, a[0], z[0], hm(T0 + s[0][1]), a[1], hm(T0 + s[-1][1]), z[1]))
    anchors.append({"route": rt, "from": a[0], "to": z[0], "to_name": z[1], "dep": T0 + s[0][1], "arr": T0 + s[-1][1]})
open("/Users/arakelian/Desktop/garden/subway/swarm/mo/best.txt", "w").write("\n".join(lines) + "\n")
json.dump(anchors, open("/Users/arakelian/Desktop/garden/subway/swarm/mo/best_anchor.json", "w"))
print("\n".join(lines))
