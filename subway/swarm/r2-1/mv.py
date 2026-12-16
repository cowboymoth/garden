# mv.py base.txt 'old1=>new1' ... : apply replacements (\n allowed) and print key times
import sys, subprocess, re
s = open(sys.argv[1]).read()
for rep in sys.argv[3:]:
    o, n = rep.split("=>"); o = o.replace("\\n", "\n"); n = n.replace("\\n", "\n")
    assert o in s, o
    s = s.replace(o, n, 1)
open(sys.argv[2], "w").write(s)
out = subprocess.run(["python3", "/Users/arakelian/Desktop/garden/subway/swarm/r2-1/dl.py", sys.argv[2]], capture_output=True, text=True).stdout.splitlines()
keys = ["ride G ", "ride 1   South Ferry", "ride D ", "ride J   Broad", "ride 6   125 St"]
for l in out:
    if any(k in l for k in keys): print("  ", l[:100])
print("  ", out[-2][:120]); print("  ", out[-1][:200])
