"""Block-order local search using plan.py as the evaluator (decode only).
usage: ls.py blocks.txt iters seed outprefix
blocks.txt: lines; '== PREFIX' section, '== SUFFIX' section, '== B name [R]' blocks (R = reversible: legs reversed & each leg From/To swapped).
"""
import subprocess, sys, random, re, os, json, math
PLAN = "/Users/arakelian/Desktop/garden/subway/plan.py"
src, iters, seed, outp = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
random.seed(seed)
pre, suf, blocks = [], [], []
cur = None
for ln in open(src):
    ln = ln.rstrip("\n")
    if ln.startswith("== PREFIX"): cur = pre; continue
    if ln.startswith("== SUFFIX"): cur = suf; continue
    if ln.startswith("== B"):
        p = ln.split(); blocks.append({"name": p[2], "rev": "R" in p[3:], "legs": []}); cur = blocks[-1]["legs"]; continue
    if ln.strip() and not ln.startswith("#"): cur.append(ln)
def rev(legs):
    out = []
    for l in reversed(legs):
        r, a, b = [x.strip() for x in l.split("|")]
        out.append(f"{r} | {b} | {a}")
    return out
cache = {}
def evaluate(state):
    key = tuple(state)
    if key in cache: return cache[key]
    lines = list(pre)
    for i, d in state:
        L = blocks[i]["legs"]
        lines += rev(L) if d else L
    lines += suf
    fn = f"{outp}.tmp{seed}.txt"
    open(fn, "w").write("\n".join(lines) + "\n")
    out = subprocess.run(["python3", PLAN, fn], capture_output=True, text=True).stdout
    m = re.search(r"covered (\d+)/475.*elapsed (\d+):(\d+):(\d+)", out)
    if not m: res = (10**9, 0, out)
    else:
        cov = int(m.group(1)); el = int(m.group(2))*3600+int(m.group(3))*60+int(m.group(4))
        res = (el + 900*(475-cov), cov, el)
    cache[key] = res
    return res
state = [(i, 0) for i in range(len(blocks))]
best = cur_s = evaluate(state); best_state = list(state)
T = float(sys.argv[5]) if len(sys.argv) > 5 else 1800.0
for it in range(iters):
    s = list(state)
    mv = random.random()
    i, j = random.randrange(len(s)), random.randrange(len(s))
    if mv < 0.4:
        x = s.pop(i); s.insert(j, x)
    elif mv < 0.7:
        s[i], s[j] = s[j], s[i]
    else:
        b, d = s[i]
        if not blocks[b]["rev"]: continue
        s[i] = (b, 1 - d)
    r = evaluate(s)
    if r[0] < cur_s[0] or random.random() < math.exp(-(r[0]-cur_s[0])/max(T,1)):
        state, cur_s = s, r
        if r[0] < best[0]:
            best, best_state = r, list(s)
            print(f"it {it} best score {r[0]} cov {r[1]} el {r[2]//3600}:{r[2]//60%60:02d}  " + " ".join(blocks[b]['name']+("'" if d else "") for b,d in s), flush=True)
    T *= 0.993
lines = list(pre)
for i, d in best_state:
    L = blocks[i]["legs"]; lines += rev(L) if d else L
lines += suf
open(f"{outp}.best.txt", "w").write("\n".join(lines) + "\n")
print("DONE", best[:2], best[2] if isinstance(best[2],int) else '')
