# Local search over plan legs using the real decoder (solver PLAN mode).
# Plan file sections: lines before '#BODY' fixed prefix, between '#BODY' and '#END' mutable body,
# lines after '#END' fixed suffix (should end arriving at Astoria-Ditmars Blvd).
# Pool file: candidate legs that may be inserted.
import json, os, random, re, subprocess, sys, time, math
D = "/Users/arakelian/Desktop/garden/subway/"
C = json.load(open(D + ".served.json")); name, served = C["name"], C["served"]
FREE = set("R01 R03 R04 R05 R06 R08 R09 R11 R13 R14 R15 R16 R17 R18 R19 R20 R21 R22 R23 R24 R25 R26 R27 R28 R29 R30 R31 R32 R33 R34 R35 R36 R39 R40 R41 R42 R43 R44 R45".split())
def res(rt, n):
    if n.startswith("["): return n[1:-1]
    c = [s for s in served.get(rt, []) if name.get(s) == n]
    return c[0] if len(c) == 1 else None
def parse(lines):
    t0 = None; legs = []
    for ln in lines:
        ln = ln.split("#")[0].strip()
        if not ln: continue
        if ln.startswith("T0"):
            h, m = ln.split()[1].split(":"); t0 = int(h)*3600+int(m)*60; continue
        rt, a, b = [x.strip() for x in ln.split("|")]
        legs.append((rt, a, b))
    return t0, legs
def tsec(s):
    day = 0
    if s.startswith("+1 "): day = 86400; s = s[3:]
    h, m, x = map(int, s.split(":")); return day + h*3600 + m*60 + x
WORK = sys.argv[4] if len(sys.argv) > 4 else "w"
def evaluate(t0, legs):
    L = []
    for rt, a, b in legs:
        fa, fb = res(rt, a), res(rt, b)
        if not fa or not fb: return None
        L.append({"Route": rt, "From": fa, "To": fb})
    p = D + f"swarm/percepta/ls/{WORK}.legs"
    json.dump({"T0": t0, "Legs": L}, open(p, "w"))
    env = dict(os.environ, PLAN="1", GOMAXPROCS="2")
    r = subprocess.run([D + "solver", "-legs", p], env=env, capture_output=True, text=True)
    out = r.stdout.splitlines()
    end = None; miss = []
    for l in out:
        if l.startswith("covered"):
            end = tsec(re.search(r"now (\S+(?: \S+)?), elapsed", l).group(1))
        if l.startswith("MISSING"):
            miss = re.findall(r"\[(\w+)\]", l)
    if end is None: return None
    nf = [m for m in miss if m not in FREE]
    return end, nf, out
def score(ev):
    end, nf, _ = ev
    return end + 480 * len(nf)
def fmt(t): return f"{t//3600:02d}:{t//60%60:02d}:{t%60:02d}"
if __name__ == "__main__":
    plan, pool_f, iters = sys.argv[1], sys.argv[2], int(sys.argv[3])
    lines = open(plan).read().splitlines()
    i0 = lines.index("#BODY"); i1 = lines.index("#END")
    t0, pre = parse(lines[:i0]); _, body = parse(lines[i0+1:i1]); _, suf = parse(lines[i1+1:])
    _, pool = parse(open(pool_f).read().splitlines()) if pool_f != "-" else (None, [])
    random.seed(int(time.time()))
    cur = body[:]; ev = evaluate(t0, pre+cur+suf); cs = score(ev); best = (cs, cur[:])
    print("start", fmt(ev[0]), len(ev[1]), "score", fmt(cs), flush=True)
    T = 300.0
    for it in range(iters):
        nb = cur[:]; mv = random.random()
        n = len(nb)
        if mv < 0.3 and n > 1:
            i, j = random.sample(range(n), 2); nb[i], nb[j] = nb[j], nb[i]; kind = "swap"
        elif mv < 0.6 and n > 1:
            i = random.randrange(n); x = nb.pop(i); nb.insert(random.randrange(n), x); kind = "move"
        elif mv < 0.72 and n > 2:
            i = random.randrange(n); x = nb.pop(i); kind = "del"
        elif mv < 0.85 and pool:
            nb.insert(random.randrange(n+1), random.choice(pool)); kind = "ins"
        else:
            i = random.randrange(n); j = min(n, i + random.randint(2, 5)); nb[i:j] = nb[i:j][::-1]; kind = "rev"
        e = evaluate(t0, pre+nb+suf)
        if e is None: continue
        s = score(e)
        if s <= cs or random.random() < math.exp(-(s-cs)/T):
            cur, cs, ev = nb, s, e
            if s < best[0]:
                best = (s, nb[:])
                print(f"it {it} {kind} best {fmt(e[0])} miss {len(e[1])} score {fmt(s)}", flush=True)
                with open(plan + ".best", "w") as f:
                    f.write("\n".join(lines[:i0+1] + [f"{a} | {b} | {c}" for a,b,c in nb] + lines[i1:]) + "\n")
        T *= 0.997
    print("done", fmt(best[0]))
