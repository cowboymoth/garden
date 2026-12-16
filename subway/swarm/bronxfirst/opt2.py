"""opt2.py: local search (relocate / variant / swap) over chunk orders, parallel decodes.

Score = elapsed (decoded by the shared solver in plan mode, no completion) + PEN per missing station.
Usage: python3 opt2.py STATE.json OUTPREFIX [rounds]
STATE.json: {"order": [...], "var": {...}}  (chunks defined in CHUNKS below)
"""
import json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

SOLVER = "/Users/arakelian/Desktop/garden/subway/solver"
DIR = "/Users/arakelian/Desktop/garden/subway/swarm/bronxfirst/"
PEN = 900
WORKERS = int(os.environ.get("WORKERS", 3))

CH = {
    "NIGHT": [[("2", "201", "247"), ("Q", "D31", "D43"), ("N", "D43", "R01")]],
    "E":   [[("E", "G21", "G05")], []],
    "J":   [[("J", "G05", "M23")], [("J", "M23", "G05")]],
    "ONE": [[("1", "142", "101")], [("1", "101", "142")]],
    "WB":  [[("D", "D01", "D03"), ("B", "D03", "D13"), ("3", "302", "301"), ("4", "416", "401")],
            [("4", "401", "416"), ("3", "301", "302"), ("D", "D13", "D01")]],
    "EB":  [[("5", "501", "505"), ("6X", "601", "608"), ("6", "608", "640")],
            [("6", "640", "601"), ("5", "505", "501")],
            [("5", "501", "505"), ("6", "601", "640")]],
    "LM45": [[("4", "418", "239")], [("5", "418", "239")], [("4", "239", "418")]],
    "NL3": [[("3", "239", "257")], [("3", "257", "239")]],
    "LE":  [[("L", "L26", "L29"), ("L", "L29", "L22")],
            [("L", "L26", "L29"), ("L", "L29", "L01")],
            [("L", "L01", "L29")],
            [("L", "L26", "L29"), ("L", "L29", "L17")]],
    "LW":  [[("L", "L22", "L01")], [("L", "L01", "L22")], [("L", "L17", "L01")], []],
    "ROCK": [[("A", "A51", "H04"), ("H", "H04", "H15"), ("H", "H15", "H12"), ("A", "H06", "H11"), ("A", "H11", "A61"), ("A", "A61", "A65")],
             [("A", "A61", "A65"), ("A", "A61", "H04"), ("H", "H04", "H15"), ("H", "H15", "H12"), ("A", "H06", "H11"), ("A", "H11", "A61")],
             [("A", "A55", "A65"), ("A", "H02", "A61"), ("A", "A61", "H04"), ("H", "H04", "H15"), ("H", "H15", "H12"), ("A", "H06", "H11")],
             [("A", "A55", "A65"), ("A", "H02", "A61"), ("A", "A61", "H11"), ("A", "H11", "H06"), ("H", "H12", "H15")]],
    "CC":  [[("C", "A55", "A09"), ("A", "A09", "A02")],
            [("A", "A02", "A09"), ("C", "A09", "A55")]],
    "SEVEN": [[("7", "726", "701"), ("7", "701", "718")],
              [("7", "726", "701"), ("7", "701", "719")],
              [("7", "725", "701"), ("7", "701", "726")],
              [("7", "726", "701"), ("7", "701", "714")]],
    "G":   [[("G", "G22", "F27")], [("G", "F27", "G22")], [("G", "G22", "G36")], [("G", "G36", "G22")]],
    "FQ":  [[("F", "F01", "A41")], [("F", "A41", "F01")], [("F", "F01", "F27")]],
    "FC":  [[("F", "A41", "D43")], [("F", "F27", "D43")], [("F", "D43", "A41")], [("F", "D43", "F27")], []],
    "WE":  [[("D", "D43", "B12")], [("D", "B12", "D43")], [("D", "D43", "D22")]],
    "BR":  [[("R", "R36", "R45")], [("R", "R45", "R36")]],
    "M":   [[("M", "M08", "M01"), ("M", "M01", "G08")],
            [("M", "G08", "M01")],
            [("M", "M01", "G08")]],
    "Q":   [[("Q", "Q05", "D30")], [("Q", "D30", "Q05")], [("Q", "Q05", "D43")], [("Q", "D43", "Q05")]],
    "BX":  [[("B", "D15", "D26")], [("B", "D26", "D15")], [("D", "D15", "D22")], []],
    "FS":  [[("FS", "D26", "S01")], [("FS", "S01", "D26")]],
    "GS":  [[("GS", "901", "902")], [("GS", "902", "901")]],
    "E53": [[("E", "F09", "E01")], [("E", "E01", "F09")], [("E", "D14", "E01")], [("E", "E01", "D14")], []],
}


def legs_of(order, var):
    out = []
    for name in order:
        out += CH[name][var[name]]
    return out


def evaluate(order, var, keep=None):
    legs = legs_of(order, var)
    fd, path = tempfile.mkstemp(suffix=".legs", dir=DIR + "tmp")
    with os.fdopen(fd, "w") as f:
        json.dump({"T0": 0, "Legs": [{"Route": r, "From": a, "To": b} for r, a, b in legs]}, f)
    env = dict(os.environ, PLAN="1", GOMAXPROCS="1", PLANOUT=keep or "/dev/null")
    r = subprocess.run([SOLVER, "-legs", path], env=env, capture_output=True, text=True)
    os.unlink(path)
    m = re.search(r"covered (\d+)/(\d+), first train (\S+), now (\+1 )?(\S+), elapsed (\d+):(\d+):(\d+)", r.stdout)
    if not m:
        return 10**9
    cov, n = int(m.group(1)), int(m.group(2))
    el = int(m.group(6)) * 3600 + int(m.group(7)) * 60 + int(m.group(8))
    return el + PEN * (n - cov)


def fmt(s):
    return f"{s//3600}:{s//60%60:02d}:{s%60:02d}"


def write_txt(order, var, path):
    with open(path, "w") as f:
        f.write("T0 00:00\n")
        for name in order:
            f.write(f"# {name} v{var[name]}\n")
            for r, a, b in CH[name][var[name]]:
                f.write(f"{r} | [{a}] | [{b}]\n")


def neighbours(order, var):
    n = len(order)
    out = []
    for i in range(1, n):               # never move NIGHT (index 0)
        for j in range(1, n):
            if i == j: continue
            no = list(order); x = no.pop(i); no.insert(j, x)
            out.append((no, var))
    for k in order:
        for v in range(len(CH[k])):
            if v != var[k]:
                nv = dict(var); nv[k] = v
                out.append((order, nv))
    return out


def main():
    st = json.load(open(sys.argv[1])); outp = sys.argv[2]
    rounds = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    order, var = st["order"], st["var"]
    for k in order: var.setdefault(k, 0)
    os.makedirs(DIR + "tmp", exist_ok=True)
    cur = evaluate(order, var)
    print("start", fmt(cur), flush=True)
    pool = ThreadPoolExecutor(WORKERS)
    for rd in range(rounds):
        cands = neighbours(order, var)
        improved = False
        B = WORKERS * 4
        for s in range(0, len(cands), B):
            batch = cands[s:s + B]
            scores = list(pool.map(lambda c: evaluate(*c), batch))
            bi = min(range(len(batch)), key=lambda i: scores[i])
            if scores[bi] < cur:
                order, var = list(batch[bi][0]), dict(batch[bi][1]); cur = scores[bi]
                improved = True
                json.dump({"order": order, "var": var, "score": cur}, open(outp + ".state", "w"))
                write_txt(order, var, outp + ".plan.txt")
                print(f"r{rd} {fmt(cur)} {' '.join(f'{k}{var[k]}' for k in order)}", flush=True)
        if not improved:
            break
    print("final", fmt(cur), flush=True)


if __name__ == "__main__":
    main()
