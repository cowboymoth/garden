# client for the private decode server (dec/dec). Same model as solver PLAN mode.
import json, subprocess, sys
D = "/Users/arakelian/Desktop/garden/subway/"
C = json.load(open(D + ".served.json")); NAME, SERVED = C["name"], C["served"]
FREE = set("R01 R03 R04 R05 R06 R08 R09 R11 R13 R14 R15 R16 R17 R18 R19 R20 R21 R22 R23 R24 R25 R26 R27 R28 R29 R30 R31 R32 R33 R34 R35 R36 R39 R40 R41 R42 R43 R44 R45".split())
def res(rt, n):
    if n.startswith("["): return n[1:-1]
    c = [s for s in SERVED.get(rt, []) if NAME.get(s) == n]
    return c[0] if len(c) == 1 else None
def parse_lines(lines):
    t0 = None; legs = []
    for ln in lines:
        ln = ln.split("#")[0].strip()
        if not ln: continue
        if ln.startswith("T0"):
            h, m = ln.split()[1].split(":"); t0 = int(h)*3600+int(m)*60; continue
        rt, a, b = [x.strip() for x in ln.split("|")]
        legs.append((rt, a, b))
    return t0, legs
class Dec:
    def __init__(self):
        self.p = subprocess.Popen([D + "swarm/percepta/dec/dec"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
    def ev(self, t0, legs, log=False):
        L = []
        for rt, a, b in legs:
            fa, fb = res(rt, a), res(rt, b)
            if not fa or not fb: return None
            L.append({"Route": rt, "From": fa, "To": fb})
        self.p.stdin.write(json.dumps({"T0": t0, "Legs": L, "Log": log}) + "\n"); self.p.stdin.flush()
        r = json.loads(self.p.stdout.readline())
        if r.get("bad"): return None
        return r
def fmt(t):
    d = "+1 " if t >= 86400 else ""; t %= 86400
    return f"{d}{t//3600:02d}:{t//60%60:02d}:{t%60:02d}"
if __name__ == "__main__":
    t0, legs = parse_lines(open(sys.argv[1]).read().splitlines())
    d = Dec(); r = d.ev(t0, legs, log=True)
    for l in r["log"]: print(l)
    nf = [m for m in r["miss"] if m not in FREE]
    print("covered", r["nvis"], "end", fmt(r["end"]), "elapsed", fmt(r["end"]-r["first"]), "missing", len(r["miss"]), "nonfree", len(nf))
    print("MISSING:", ", ".join(f"{NAME[m]}[{m}]" for m in r["miss"]))
