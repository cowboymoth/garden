"""opt.py: simulated annealing over the ORDER of hand-made route chunks.

Each chunk is a short list of legs (route, from_id, to_id) with a few variants
(e.g. ridden one way or the other). A candidate route = fixed night prefix +
chunks in some order, each with a chosen variant. We score a candidate by
decoding it with the shared solver in plan mode (PLAN=1, no greedy completion)
and reading elapsed time + a penalty per missing station.

Usage: python3 opt.py SEED ITERS OUTPREFIX [init.json]
"""
import json, os, random, re, subprocess, sys, math, tempfile

SOLVER = "/Users/arakelian/Desktop/garden/subway/solver"
DIR = "/Users/arakelian/Desktop/garden/subway/swarm/bronxfirst/"
PEN = 600  # seconds per missing station

T0 = 0
PREFIX = [("2", "201", "247"), ("Q", "D31", "D43"), ("N", "D43", "R01")]

C = {
    "E":   [[("E", "G21", "G05")]],
    "J":   [[("J", "G05", "M23")], [("J", "M23", "G05")]],
    "ONE": [[("1", "142", "101")], [("1", "101", "142")]],
    "WB":  [[("D", "D01", "D03"), ("B", "D03", "D13"), ("3", "302", "301"), ("4", "416", "401")],
            [("4", "401", "416"), ("3", "301", "302"), ("D", "D13", "D01")],
            [("4", "401", "416"), ("3", "301", "302"), ("B", "D13", "D03"), ("D", "D03", "D01")]],
    "EB":  [[("5", "501", "505"), ("6X", "601", "608"), ("6", "608", "640")],
            [("6", "640", "601"), ("5", "505", "501")],
            [("5", "501", "505"), ("6", "601", "640")]],
    "LM45": [[("4", "418", "239")], [("5", "418", "239")]],
    "NL3": [[("3", "239", "257")], [("3", "257", "239")]],
    "LC":  [[("L", "L26", "L29"), ("L", "L29", "L22")],
            [("L", "L26", "L29"), ("L", "L29", "L01")],
            [("L", "L01", "L29")]],
    "LW":  [[("L", "L22", "L01")], [("L", "L01", "L22")], []],
    "ROCK": [[("A", "A51", "H04"), ("H", "H04", "H15"), ("H", "H15", "H12"), ("A", "H06", "H11"), ("A", "H11", "A61"), ("A", "A61", "A65")],
             [("A", "A61", "A65"), ("A", "A61", "H04"), ("H", "H04", "H15"), ("H", "H15", "H12"), ("A", "H06", "H11"), ("A", "H11", "A61")]],
    "CC":  [[("C", "A55", "A09"), ("A", "A09", "A02")],
            [("A", "A02", "A09"), ("C", "A09", "A55")]],
    "SEVEN": [[("7", "726", "701"), ("7", "701", "718")],
              [("7", "726", "701"), ("7", "701", "719")],
              [("7", "725", "701"), ("7", "701", "726")]],
    "G":   [[("G", "G22", "F27")], [("G", "F27", "G22")]],
    "F":   [[("F", "F01", "D43")], [("F", "D43", "F01")]],
    "DR":  [[("D", "D43", "R36"), ("R", "R36", "R45")],
            [("R", "R45", "R36"), ("D", "R36", "D43")]],
    "M":   [[("M", "M08", "M01"), ("M", "M01", "G08")],
            [("M", "G08", "M01")],
            [("M", "M01", "G08")]],
    "Q":   [[("Q", "Q05", "D30")], [("Q", "D30", "Q05")], [("Q", "Q05", "D43")]],
    "BX":  [[("B", "D15", "D26")], [("B", "D26", "D15")], []],
    "FS":  [[("FS", "D26", "S01")], [("FS", "S01", "D26")]],
    "GS":  [[("GS", "901", "902")], [("GS", "902", "901")]],
    "E53": [[("E", "F09", "E01")], [("E", "E01", "F09")]],
}


def legs_of(order, var):
    out = list(PREFIX)
    for name in order:
        out += C[name][var[name]]
    return out


def evaluate(order, var, tag="x", keep=None):
    legs = legs_of(order, var)
    fd, path = tempfile.mkstemp(suffix=".legs", dir=DIR + "tmp")
    with os.fdopen(fd, "w") as f:
        json.dump({"T0": T0, "Legs": [{"Route": r, "From": a, "To": b} for r, a, b in legs]}, f)
    env = dict(os.environ, PLAN="1", GOMAXPROCS="1", PLANOUT=keep or "/dev/null")
    r = subprocess.run([SOLVER, "-legs", path], env=env, capture_output=True, text=True)
    os.unlink(path)
    m = re.search(r"covered (\d+)/(\d+), first train (\S+), now (\+1 )?(\S+), elapsed (\d+):(\d+):(\d+)", r.stdout)
    if not m:
        return 10**9, r.stdout
    cov, n = int(m.group(1)), int(m.group(2))
    el = int(m.group(6)) * 3600 + int(m.group(7)) * 60 + int(m.group(8))
    return el + PEN * (n - cov), r.stdout


def fmt(s):
    return f"{s//3600}:{s//60%60:02d}:{s%60:02d}"


def main():
    seed, iters, outp = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    rng = random.Random(seed)
    os.makedirs(DIR + "tmp", exist_ok=True)
    if len(sys.argv) > 4:
        st = json.load(open(sys.argv[4]))
        order, var = st["order"], st["var"]
    else:
        order = ["E", "J", "ONE", "WB", "EB", "LM45", "NL3", "LC", "ROCK", "CC", "SEVEN", "G", "F", "DR",
                 "LW", "M", "Q", "BX", "FS", "GS", "E53"]
        var = {k: 0 for k in C}
        var["ONE"] = 0
    cur, _ = evaluate(order, var)
    best, bo, bv = cur, list(order), dict(var)
    print("start", fmt(cur), flush=True)
    T_hi, T_lo = float(os.environ.get("THI", 600)), float(os.environ.get("TLO", 30))
    for it in range(iters):
        T = T_hi * (T_lo / T_hi) ** (it / max(1, iters - 1))
        no, nv = list(order), dict(var)
        mv = rng.random()
        n = len(no)
        if mv < 0.4:
            i = rng.randrange(n); x = no.pop(i); j = rng.randrange(n); no.insert(j, x)
        elif mv < 0.6:
            i, j = rng.randrange(n), rng.randrange(n); no[i], no[j] = no[j], no[i]
        elif mv < 0.9:
            k = rng.choice([k for k in no if len(C[k]) > 1]); nv[k] = rng.randrange(len(C[k]))
        else:
            i = rng.randrange(n); k = 2 + rng.randrange(3); j = min(n, i + k)
            blk = no[i:j]; del no[i:j]; p = rng.randrange(len(no) + 1); no[p:p] = blk
        sc, _ = evaluate(no, nv)
        if sc <= cur or rng.random() < math.exp(-(sc - cur) / T):
            order, var, cur = no, nv, sc
            if sc < best:
                best, bo, bv = sc, list(no), dict(nv)
                json.dump({"order": bo, "var": bv, "score": best}, open(outp + ".json", "w"))
                print(f"[{it}] best {fmt(best)}  {' '.join(f'{k}{bv[k]}' for k in bo)}", flush=True)
    print("done best", fmt(best))
    # write a plan txt for the best
    legs = legs_of(bo, bv)
    with open(outp + ".txt", "w") as f:
        f.write("T0 00:00\n")
        for r, a, b in legs:
            f.write(f"{r} | [{a}] | [{b}]\n")


if __name__ == "__main__":
    main()
