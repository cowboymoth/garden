# ins.py base.txt "after-line-prefix" "legs;legs" out.txt : insert legs after the first line starting with prefix, decode, print key lines
import sys, subprocess
base, pre, legs, out = sys.argv[1:5]
s = open(base).read().splitlines()
i = [k for k, l in enumerate(s) if l.startswith(pre)][0]
s = s[:i+1] + [x.strip() for x in legs.split(";") if x.strip()] + s[i+1:]
open(out, "w").write("\n".join(s) + "\n")
r = subprocess.run(["python3", "/Users/arakelian/Desktop/garden/subway/plan.py", out], capture_output=True, text=True).stdout
for l in r.splitlines():
    if any(k in l for k in ("Lefferts", "Ditmars", "elapsed", "MISSING", "Queensboro Plaza  ")): print(l[:120])
