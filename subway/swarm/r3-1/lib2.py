# r3-1 helpers v2: decoder with pre-visited W/F-ending stations
import sys, json, subprocess, random
sys.path.insert(0, "/Users/arakelian/Desktop/garden/subway/swarm/r3-1")
from lib import NAME, SERVED, ALL, pat, KEY2, build_pool2, leg, fmt, parse_lines, write_plan
from dl import res
D = "/Users/arakelian/Desktop/garden/subway/"
ASTORIA = {'R01','R03','R04','R05','R06','R08'}
ALLS = set().union(*[set(v) for k, v in SERVED.items() if k != 'SI'])
class Dec2:
    def __init__(self):
        self.p = subprocess.Popen([D + "swarm/r3-1/dec2/dec2"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        self.cache = {}
    def resolve(self, legs):
        L = []
        for rt, a, b in legs:
            k = (rt, a, b)
            if k not in self.cache:
                fa, fb = res(rt, a), res(rt, b)
                self.cache[k] = {"Route": rt, "From": fa, "To": fb} if fa and fb else None
            if self.cache[k] is None: return None
            L.append(self.cache[k])
        return L
    def ev(self, t0, legs, pre=(), log=False):
        L = self.resolve(legs)
        if L is None: return None
        self.p.stdin.write(json.dumps({"T0": t0, "Legs": L, "Log": log, "Pre": list(pre)}) + "\n"); self.p.stdin.flush()
        r = json.loads(self.p.stdout.readline())
        if r.get("bad"): return None
        return r
_d = None
def wf_set(kind="W"):
    global _d
    _d = _d or Dec2()
    if kind == "W":
        r = _d.ev(72000, [("W", "Astoria-Ditmars Blvd", "86 St"), ("F", "Coney Island-Stillwell Av", "Jamaica-179 St")])
    return sorted((ALLS - set(r["miss"])) - ASTORIA)
