# score a day plan under the W/F-ending objective: Ditmars arrival and missing (non W/F) stations
import sys
from lib import *
t0, legs = legs_from_file(sys.argv[1])
cut = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2] != "-v" else len(legs)
legs = legs[:cut]
while legs and legs[-1][0] in ("W", "F") : legs = legs[:-1]
d = Dec()
r = d.ev(72000, [("W", "Astoria-Ditmars Blvd", "86 St"), ("F", "Coney Island-Stillwell Av", "Jamaica-179 St")])
WF = ALL - set(r["miss"])
r = d.ev(t0, legs + [("N", "[R09]", "[R01]")], log="-v" in sys.argv)
if "-v" in sys.argv: print("\n".join(x[:110] for x in r["log"]))
miss = sorted(set(r["miss"]) - WF)
print("ditmars", fmt(r["end"]), "missing", len(miss), " ".join(f"{NAME[m]}[{m}]" for m in miss))
