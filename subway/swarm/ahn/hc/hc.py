"""Leg-level hill climber / annealer. Evaluator = plan.py decode.
usage: hc.py seed.txt pool.txt minutes rngseed outprefix
pool.txt: candidate legs (one per line) that may be inserted.
Moves: delete a leg, insert pool leg, move leg, swap legs, replace leg by pool leg, shift T0.
"""
import subprocess, sys, random, re, math, time
PLAN = "/Users/arakelian/Desktop/garden/subway/plan.py"
seedf, poolf, mins, rs, outp = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
random.seed(rs)
lines = [l.strip() for l in open(seedf) if l.strip() and not l.startswith("#")]
t0 = lines[0].split()[1]; legs = lines[1:]
pool = [l.strip() for l in open(poolf) if l.strip() and not l.startswith("#")]
PEN = 1500
cache = {}
def ev(t0, legs):
    k = (t0, tuple(legs))
    if k in cache: return cache[k]
    fn = f"{outp}.w{rs}.txt"
    open(fn, "w").write(f"T0 {t0}\n" + "\n".join(legs) + "\n")
    out = subprocess.run(["python3", PLAN, fn], capture_output=True, text=True).stdout
    m = re.search(r"covered (\d+)/475.*elapsed (\d+):(\d+):(\d+)", out)
    if not m: r = (10**9, 0, 0)
    else:
        cov = int(m.group(1)); el = int(m.group(2))*3600+int(m.group(3))*60+int(m.group(4))
        r = (el + PEN*(475-cov), cov, el)
    cache[k] = r; return r
def hm(s): return f"{s//3600}:{s//60%60:02d}:{s%60:02d}"
cur = ev(t0, legs); best = cur; bl = (t0, list(legs))
print("start", cur[1], hm(cur[2]), flush=True)
end = time.time() + mins*60; it = 0
T = 300.0
while time.time() < end:
    it += 1
    L = list(legs); nt0 = t0
    mv = random.random(); n = len(L)
    if mv < 0.15 and n > 3:
        del L[random.randrange(1, n)]
    elif mv < 0.35:
        L.insert(random.randrange(1, n+1), random.choice(pool))
    elif mv < 0.55:
        i = random.randrange(1, n); x = L.pop(i); j = max(1, min(n-1, i + random.randint(-4, 4))); L.insert(j, x)
    elif mv < 0.7:
        i = random.randrange(1, n); j = max(1, min(n-1, i + random.randint(-3, 3))); L[i], L[j] = L[j], L[i]
    elif mv < 0.95:
        L[random.randrange(1, n)] = random.choice(pool)
    else:
        h, m_ = map(int, t0.split(":")); tot = h*60+m_+random.choice([-20,-10,10,20]); nt0 = f"{tot//60:02d}:{tot%60:02d}"
    r = ev(nt0, L)
    if r[0] <= cur[0] or random.random() < math.exp(-(r[0]-cur[0])/T):
        legs, t0, cur = L, nt0, r
        if r[0] < best[0]:
            best = r; bl = (nt0, list(L))
            print(f"it {it} best {r[1]} {hm(r[2])} score {r[0]}", flush=True)
            open(f"{outp}.best.txt", "w").write(f"T0 {nt0}\n" + "\n".join(L) + "\n")
    if it % 200 == 0 and cur[0] > best[0] + 1800:
        t0, legs = bl[0], list(bl[1]); cur = best
print("DONE", best[1], hm(best[2]))
