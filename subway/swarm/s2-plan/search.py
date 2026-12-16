# search.py -- real-day local search for the Subway Challenge plan (s2-plan).
#
# Idea in plain words: take a plan (a list of "ride route R from station A to station B" legs),
# make a small random change (drop a leg, move it, stretch/shrink it a few stops, swap the route,
# shift the start time, insert a "backup" leg ...), and score the changed plan on the REAL recorded
# days with the same solver PLAN-mode decode that realday/realscore.py uses. Keep the change if the
# upside-weighted score does not get worse. Repeat.
#
# Objective (lower is better): we care about the 25th-percentile day (the "record score") first,
# then the best days. To make the search less jumpy than a single order statistic, we use
#     obj = 0.5 * p25 + 0.5 * mean(sorted days 2..10)
# A day that fails / is incomplete counts as 40 h.
#
# Screening to save CPU: (1) timetable decode first; reject if it is >15 min worse than the current
# plan's timetable time. (2) score the current plan's 10 best days; reject if their mean got worse by
# >2 min. (3) only then score all train days.
#
# Usage: nice python3 search.py SEED.legs TAG [minutes] [seed]
# Worker count is read every iteration from ./threads (default 1) so it can be changed live.
import sys, os, re, json, random, subprocess, time, csv, math
from concurrent.futures import ThreadPoolExecutor
from collections import defaultdict

S = '/Users/arakelian/Desktop/garden/subway'; R = S + '/realday'; H = S + '/swarm/s2-plan'
seedf, tag = sys.argv[1], sys.argv[2]
minutes = float(sys.argv[3]) if len(sys.argv) > 3 else 60
rng = random.Random(int(sys.argv[4]) if len(sys.argv) > 4 else 1)
TRAIN = [l.split()[0] for l in open(f'{R}/days_train.txt') if l.strip() and not l.startswith('#')]
FAIL = 40 * 3600

# ---------- route stop patterns from the published timetable (for "shift an endpoint") ----------
trip_route = {}
with open(S + '/gtfs/trips.txt') as f:
    for r in csv.DictReader(f):
        trip_route[r['trip_id']] = (r['route_id'], r['direction_id'])
seqs = defaultdict(list)
with open(S + '/gtfs/stop_times.txt') as f:
    rd = csv.reader(f); next(rd)
    for tid, sid, a, d, q in rd:
        seqs[tid].append((int(q), sid.rstrip('NS')))
patterns = defaultdict(set)   # route -> set of stop tuples
for tid, l in seqs.items():
    l.sort()
    patterns[trip_route[tid][0]].add(tuple(s for _, s in l))
del seqs
patterns = {r: [p for p in ps] for r, ps in patterns.items()}
ROUTES = list(patterns)
def pats_with(route, a, b):
    out = []
    for p in patterns.get(route, ()):
        if a in p and b in p and p.index(a) < p.index(b):
            out.append(p)
    return out

# ---------- evaluation ----------
def legs_json(plan):
    return json.dumps({'T0': plan['T0'], 'Legs': [{'Route': r, 'From': a, 'To': b} for r, a, b in plan['legs']]})
pat_re = re.compile(r'covered (\d+)/(\d+), first train (\S+), now (.+?), elapsed (\d+):(\d\d):(\d\d)')
def run(path, day):
    env = dict(os.environ, PLAN='1', COMPLETE='1', GOMAXPROCS='1')
    if day:
        env.update(GTFS_DIR=f'{R}/{day}', NOCOPY='1')
    try:
        out = subprocess.run(['nice', S + '/solver', '-legs', path], env=env, capture_output=True, text=True, timeout=30).stdout
    except subprocess.TimeoutExpired:
        return FAIL
    if 'BAD LEG' in out and not day:
        return None   # leg that doesn't exist in the timetable
    m = pat_re.findall(out)
    if not m: return FAIL
    c, n, ft, fin, h, mi, s = m[-1]
    return int(h) * 3600 + int(mi) * 60 + int(s) if c == n else FAIL
cnt = [0]
def score(plan, days):
    cnt[0] += 1
    path = f'{H}/tmp_{tag}_{cnt[0] % 4}.legs'
    open(path, 'w').write(legs_json(plan))
    nth = 1
    try: nth = max(1, min(2, int(open(H + '/threads').read().strip())))
    except Exception: pass
    with ThreadPoolExecutor(nth) as ex:
        return dict(zip(days, ex.map(lambda d: run(path, d), days)))
def summarize(res):
    e = sorted(res[d] for d in TRAIN)
    p25 = e[int(.25 * len(e))]
    return 0.5 * p25 + 0.5 * sum(e[1:10]) / 9, p25, e[0], sum(x < 76482 for x in e)
def fmt(s): return 'FAIL' if s >= FAIL else f'{s//3600}:{s//60%60:02d}:{s%60:02d}'

# ---------- mutations ----------
def load(fn):
    d = json.load(open(fn))
    return {'T0': d['T0'], 'legs': [(l['Route'], l['From'], l['To']) for l in d['Legs']]}
pool = set()
for fn in [seedf, S + '/swarm/rd1-november/best_real_274137.legs', S + '/swarm/m1-bronx/best_224300.legs',
           S + '/swarm/rd1-upside/best_real_260138.legs']:
    try: pool |= set(load(fn)['legs'])
    except Exception as ex: print('pool skip', fn, ex)
pool = sorted(pool)

def mutate(plan):
    legs = list(plan['legs']); t0 = plan['T0']; n = len(legs)
    k = rng.randrange(10); what = ''
    if k == 0:   # drop a leg
        i = rng.randrange(n); what = f'drop {i} {legs[i]}'; del legs[i]
    elif k == 1:  # swap neighbours
        i = rng.randrange(n - 1); legs[i], legs[i + 1] = legs[i + 1], legs[i]; what = f'swap {i}'
    elif k == 2:  # move a block of 1-3 legs a short distance
        b = rng.randint(1, 3); i = rng.randrange(n - b + 1); blk = legs[i:i + b]; rest = legs[:i] + legs[i + b:]
        j = max(0, min(len(rest), i + rng.randint(-8, 8))); legs = rest[:j] + blk + rest[j:]; what = f'move {i}x{b}->{j}'
    elif k in (3, 4, 5):  # shift one endpoint 1-3 stops along the line
        i = rng.randrange(n); r, a, b = legs[i]; ps = pats_with(r, a, b)
        if not ps: return None
        p = rng.choice(ps); ia, ib = p.index(a), p.index(b); d = rng.choice([-3, -2, -1, 1, 2, 3])
        if rng.random() < .5:
            ib += d
            if not (ia < ib < len(p)): return None
        else:
            ia += d
            if not (0 <= ia < ib): return None
        legs[i] = (r, p[ia], p[ib]); what = f'shift {i} {(r, a, b)}->{legs[i]}'
    elif k == 6:  # same stations, a different route
        i = rng.randrange(n); r, a, b = legs[i]
        alts = [x for x in ROUTES if x != r and pats_with(x, a, b)]
        if not alts: return None
        legs[i] = (rng.choice(alts), a, b); what = f'route {i} {r}->{legs[i][0]}'
    elif k == 7:  # start time
        d = rng.choice([-1, 1]) * rng.choice([60, 120, 300, 600, 900]); t0 += d; what = f't0 {d:+d}'
    elif k == 8:  # insert a pool leg (a "backup" leg, skipped at zero cost when not needed)
        L = rng.choice(pool); j = rng.randrange(n + 1); legs.insert(j, L); what = f'ins {j} {L}'
    else:  # duplicate an existing leg slightly later (backup for a feed gap / skipped stop)
        i = rng.randrange(n); j = min(n, i + rng.randint(1, 6)); legs.insert(j, legs[i]); what = f'dup {i}->{j}'
    if legs == plan['legs'] and t0 == plan['T0']: return None
    return {'T0': t0, 'legs': legs}, what

# ---------- main loop ----------
cur = load(seedf)
t_cur = score(cur, [None])[None]
res_cur = score(cur, TRAIN)
o_cur = summarize(res_cur)
best_o = o_cur
log = open(f'{H}/search_{tag}.log', 'a')
def P(*a):
    s = ' '.join(str(x) for x in a); print(s, flush=True); log.write(s + '\n'); log.flush()
P(f'START {seedf} tt {fmt(t_cur)} obj {fmt(int(o_cur[0]))} p25 {fmt(o_cur[1])} best {fmt(o_cur[2])} under {o_cur[3]}')
end = time.time() + minutes * 60; it = 0
while time.time() < end:
    m = mutate(cur)
    if not m: continue
    cand, what = m; it += 1
    t = score(cand, [None])[None]
    if t is None or t > t_cur + 900: continue
    core = sorted(TRAIN, key=lambda d: res_cur[d])[:10]
    rc = score(cand, core)
    if sum(rc.values()) > sum(res_cur[d] for d in core) + 120 * len(core): continue
    rest = [d for d in TRAIN if d not in rc]
    rc.update(score(cand, rest))
    o = summarize(rc)
    if o[0] <= o_cur[0]:
        cur, res_cur, o_cur, t_cur = cand, rc, o, t
        P(f'[{it}] ACCEPT {what} tt {fmt(t)} obj {fmt(int(o[0]))} p25 {fmt(o[1])} best {fmt(o[2])} under {o[3]} legs {len(cand["legs"])}')
        open(f'{H}/cur_{tag}.legs', 'w').write(legs_json(cur))
        if o[0] < best_o[0]:
            best_o = o
            open(f'{H}/best_{tag}.legs', 'w').write(legs_json(cur))
P(f'END iters {it} obj {fmt(int(best_o[0]))} p25 {fmt(best_o[1])} best {fmt(best_o[2])}')
