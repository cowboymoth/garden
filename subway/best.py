# Leaderboard: scan every plan JSON under swarm/, then run verify.py on the fastest
# candidates until N of them pass. Prints: elapsed, json path, matching .txt plan.
import json, glob, os, subprocess, sys, re
N = int(sys.argv[1]) if len(sys.argv) > 1 else 3
D = os.path.dirname(os.path.abspath(__file__))
c = []
for f in glob.glob(D + '/swarm/**/*.json', recursive=True):
    try:
        t = json.load(open(f)).get('total_seconds')
        if t: c.append((t, f))
    except Exception: pass
c.sort(); ok = 0
for t, f in c[:40]:
    out = subprocess.run(['python3', D + '/verify.py', f], capture_output=True, text=True).stdout
    m = re.search(r'elapsed[^:]*: (\d+:\d\d:\d\d)', out)
    if 'missing: []' in out and 'no timing/stop errors' in out and m:
        txt = f[:-5] + '.txt'
        print(m.group(1), f, txt if os.path.exists(txt) else '(no .txt beside it)')
        ok += 1
        if ok >= N: break
