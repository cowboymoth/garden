# show a plan with W/F-ending stations pre-visited (+N counts only non-W/F stations)
import sys
from lib2 import *
from lib import legs_from_file
t0, legs = legs_from_file(sys.argv[1])
while legs and (legs[-1][0] in ("W", "F") or legs[-1] == ("N", "[R09]", "[R01]")): legs = legs[:-1]
d = Dec2(); WF = wf_set()
nodit = "-n" in sys.argv
r = d.ev(t0, legs + ([] if nodit else [("N", "[R09]", "[R01]")]), pre=WF, log=True)
if r is None: print("BAD LEG"); sys.exit()
for x in r["log"]: print(x[:112])
print("end", fmt(r["end"]), "missing", len(r["miss"]), " ".join(f"{NAME[m]}[{m}]" for m in sorted(r["miss"])) if len(r["miss"]) < 40 else "")
