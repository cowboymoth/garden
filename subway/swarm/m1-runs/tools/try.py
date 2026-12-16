# try.py file1.txt [file2.txt ...] -> one-line summary per plan: covered, last time, elapsed, missing
import subprocess, sys, re
for f in sys.argv[1:]:
    out = subprocess.run(["python3", "/Users/arakelian/Desktop/garden/subway/plan.py", f], capture_output=True, text=True).stdout
    m = re.search(r"covered (\d+)/475.*elapsed (\S+)", out)
    miss = re.search(r"MISSING:(.*)", out)
    ms = miss.group(1).strip() if miss else ""
    nm = len(re.findall(r"\[\w+\]", ms))
    print(f"{f:16s} {m.group(1) if m else '?'} {m.group(2) if m else '?'}  missing {nm}: {ms[:150]}")
