# ls.py base.txt outprefix [maxevals]: hill-climb over leg edits, decoding with plan.py only.
import subprocess, re, json, random, sys, os
D = "/Users/arakelian/Desktop/garden/subway"
W = D + "/swarm/m1-clock/ls/" + (sys.argv[5] if len(sys.argv) > 5 else "a") + "_"
base, outp = sys.argv[1], sys.argv[2]
maxev = int(sys.argv[3]) if len(sys.argv) > 3 else 200
TAILK = int(os.environ.get("TAILK","32"))
random.seed(int(sys.argv[4]) if len(sys.argv) > 4 else 1)
lines = [l.strip() for l in open(base) if l.strip() and not l.startswith('#')]
t0 = [l for l in lines if l.startswith('T0')][0]
legs = [l.split('#')[0].strip() for l in lines if not l.startswith('T0')]
def ev(t0, legs, tag="cand"):
    f = W + tag + ".txt"
    open(f, "w").write(t0 + "\n" + "\n".join(legs) + "\n")
    out = subprocess.run(["python3", D + "/plan.py", f], capture_output=True, text=True).stdout
    m = re.search(r"covered (\d+)/475.*elapsed (\d+):(\d\d):(\d\d)", out)
    if not m: return (1e9, 0)
    cov = int(m.group(1)); el = int(m.group(2))*3600+int(m.group(3))*60+int(m.group(4))
    try:
        acts = json.load(open(W + tag + ".json"))["actions"]
        tot = sum(a["New"] for a in acts); target = tot - TAILK
        c = 0; prev = 0; day = 0; tb = 0
        for a in acts:
            t = a["T1s"]
            if t + day < prev - 3600: day += 86400
            prev = t + day; c += a["New"]
            if c >= target and tb == 0: tb = prev
    except Exception: tb = 0
    return (el + 4000*(475-cov), tb)
best = ev(t0, legs, "best"); print("start", best, flush=True)
n = 0
while n < maxev:
    L = legs[:]; T = t0; k = random.random(); i = random.randrange(len(L))
    if k < 0.15: desc = f"del {i} {L[i]}"; del L[i]
    elif k < 0.40:
        if i+1 >= len(L): continue
        L[i], L[i+1] = L[i+1], L[i]; desc = f"swap {i}"
    elif k < 0.70:
        j = max(0, min(len(L)-1, i + random.choice([-4,-3,-2,2,3,4])))
        x = L.pop(i); L.insert(j, x); desc = f"move {i}->{j}"
    elif k < 0.85:
        r, a, b = [s.strip() for s in L[i].split('|')]; L[i] = f"{r} | {b} | {a}"; desc = f"rev {i}"
    else:
        h, m = map(int, t0.split()[1].split(':')); mm = h*60+m+random.choice([-20,-10,10,20])
        T = f"T0 {mm//60:02d}:{mm%60:02d}"; desc = T
    n += 1
    s = ev(T, L)
    if s < best:
        best, legs, t0 = s, L, T
        print(n, "IMPROVED", desc, s, flush=True)
        open(outp + ".txt", "w").write(t0 + "\n" + "\n".join(legs) + "\n")
print("done", best)
