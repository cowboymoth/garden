# Turn subwaydata.nyc recorded train times (MTA realtime feed archive) for service day D
# into a GTFS-style folder realday/D/ that the solver/verifier can read via GTFS_DIR.
# Times are seconds after local midnight of D; D+1 trips get +86400 so a run can cross midnight.
# Usage: python3 realday/build_day.py 2026-12-10
import csv, sys, os, tarfile, io, urllib.request, datetime, shutil
from zoneinfo import ZoneInfo
R = '/Users/arakelian/Desktop/garden/subway/realday'
G = '/Users/arakelian/Desktop/garden/subway/gtfs'
NY = ZoneInfo('America/New_York')
day = datetime.date.fromisoformat(sys.argv[1])
mid = datetime.datetime(day.year, day.month, day.day, tzinfo=NY).timestamp()
def fetch(d):
    f = f'{R}/raw/subwaydatanyc_{d}_csv.tar.xz'
    if not os.path.exists(f):
        import subprocess  # curl: python's bundled certs fail on this machine
        subprocess.run(['curl', '-sfL', '-m', '180', '-o', f, f'https://subwaydata.nyc/data/subwaydatanyc_{d}_csv.tar.xz'], check=True)
    tf = tarfile.open(f)
    get = lambda suf: io.TextIOWrapper(tf.extractfile([m for m in tf.getmembers() if m.name.endswith(suf)][0]))
    return get('_trips.csv'), get('_stop_times.csv')
out = f'{R}/{day}'; os.makedirs(out, exist_ok=True)
for f in ('stops.txt', 'routes.txt', 'transfers.txt'): shutil.copy(f'{G}/{f}', out)
parents = {r['stop_id'] for r in csv.DictReader(open(f'{G}/stops.txt', encoding='utf-8-sig'))}
# --- feed-gap repair -------------------------------------------------------------------------
# The realtime feed sometimes drops a stop record (e.g. ~half of L trips miss one of L16/L20/L21/L22)
# or the final arrival at a terminal. A train cannot skip a stop its stopping pattern makes, so we
# match each recorded trip to the published weekday stopping pattern of its route that contains all
# its recorded stops with the FEWEST extra stops, and re-insert the missing interior stops (times
# interpolated from the published running times). A missing final terminal stop is added the same way.
import collections
_rt = {r['trip_id']: r['route_id'] for r in csv.DictReader(open(f'{G}/trips.txt', encoding='utf-8-sig')) if r['service_id'] == 'Weekday'}
_seq = collections.defaultdict(list)
for r in csv.DictReader(open(f'{G}/stop_times.txt', encoding='utf-8-sig')):
    if r['trip_id'] in _rt:
        h, m, x = map(int, r['departure_time'].split(':'))
        _seq[r['trip_id']].append((int(r['stop_sequence']), r['stop_id'], h*3600+m*60+x))
PAT = collections.defaultdict(dict)   # route -> {stop tuple: cumulative scheduled seconds}
for tid, v in _seq.items():
    v.sort(); st0 = v[0][2]
    key = tuple(x[1] for x in v)
    if key not in PAT[_rt[tid]]: PAT[_rt[tid]][key] = [x[2]-st0 for x in v]
BYSTOP = collections.defaultdict(list)  # (route, stop) -> patterns containing it
for rt, pats in PAT.items():
    for key, off in pats.items():
        for sid in set(key): BYSTOP[(rt, sid)].append((key, off))
# --- glued-train detector: consecutive recorded stops must be reachable along track in the time given ---
_par = {r['stop_id']: (r['parent_station'] or r['stop_id']) for r in csv.DictReader(open(f'{G}/stops.txt', encoding='utf-8-sig'))}
_uf = {}
def _find(x):
    while _uf.get(x, x) != x: x = _uf[x]
    return x
for r in csv.DictReader(open(f'{G}/transfers.txt', encoding='utf-8-sig')):   # one node per station complex
    a_, b_ = _find(_par.get(r['from_stop_id'], r['from_stop_id'])), _find(_par.get(r['to_stop_id'], r['to_stop_id']))
    if a_ != b_: _uf[a_] = b_
node = lambda sid: _find(_par.get(sid, sid))
TRACK = collections.defaultdict(set)   # undirected: consecutive stops of any published pattern (incl. express hops)
for rt, pats in PAT.items():
    for key in pats:
        for x, y in zip(key, key[1:]):
            TRACK[node(x)].add(node(y)); TRACK[node(y)].add(node(x))
_hopc = {}
def hops(a, b):
    a, b = node(a), node(b)
    if a == b: return 0
    if a not in _hopc:
        dist = {a: 0}; fr = [a]
        while fr:
            nx = []
            for u in fr:
                for w in TRACK[u]:
                    if w not in dist: dist[w] = dist[u] + 1; nx.append(w)
            fr = nx
        _hopc[a] = dist
    return _hopc[a].get(b, 999)
SPLITS = collections.Counter()
def segments(route, clean):
    """split where the next recorded stop can't be reached along track in the time between them (glued trains)"""
    out, st = [], 0
    for i in range(len(clean) - 1):
        h = hops(clean[i][2], clean[i+1][2]); dt = clean[i+1][0] - clean[i][1]
        if h > 8 and h * 40 > dt:
            SPLITS[(route, clean[i][2], clean[i+1][2], h, dt)] += 1
            if i + 1 - st >= 2: out.append(clean[st:i+1])
            st = i + 1
    if len(clean) - st >= 2: out.append(clean[st:])
    return out
ROUTE_ALIAS = {'6X': '6', '7X': '7', 'FX': 'F'}
repaired = [0, 0]
def repair(route, clean):
    rec = [c[2] for c in clean]
    best = None
    for key, off in BYSTOP.get((route, rec[0]), []) + (BYSTOP.get((ROUTE_ALIAS.get(route, ''), rec[0]), []) if route in ROUTE_ALIAS else []):
        pos, j = [], key.index(rec[0])
        ok = True
        for sid in rec:
            try: j = key.index(sid, j); pos.append(j); j += 1
            except ValueError: ok = False; break
        if not ok: continue
        extra = (pos[-1] - pos[0] + 1) - len(rec)
        if best is None or extra < best[0]: best = (extra, key, off, pos)
    if best is None: return clean
    extra, key, off, pos = best
    if extra > 3: return clean          # too different from any pattern: leave as recorded
    out = []
    for i in range(len(clean)):
        out.append(clean[i])
        if i + 1 < len(clean) and pos[i+1] > pos[i] + 1:
            a, b = clean[i][1], clean[i+1][0]; oa, ob = off[pos[i]], off[pos[i+1]]
            for k in range(pos[i]+1, pos[i+1]):
                t = a + (b - a) * (off[k] - oa) / max(1, ob - oa)
                out.append((int(t), int(t), key[k])); repaired[0] += 1
    if pos[-1] == len(key) - 2:         # only the terminal is missing
        t = clean[-1][1] + (off[-1] - off[-2]); out.append((t, t, key[-1])); repaired[1] += 1
    return out

TW = open(f'{out}/trips.txt', 'w', newline=''); tw = csv.writer(TW); tw.writerow(['route_id', 'trip_id', 'service_id', 'trip_headsign', 'direction_id', 'shape_id'])
SW = open(f'{out}/stop_times.txt', 'w', newline=''); sw = csv.writer(SW); sw.writerow(['trip_id', 'stop_id', 'arrival_time', 'departure_time', 'stop_sequence'])
fmt = lambda s: f'{s//3600:02d}:{s%3600//60:02d}:{s%60:02d}'
ntr = nst = 0
import math
_ll = {r['stop_id']: (float(r['stop_lat']), float(r['stop_lon'])) for r in csv.DictReader(open(f'{G}/stops.txt', encoding='utf-8-sig'))}
def _dist(a, b):
    (la1, lo1), (la2, lo2) = _ll[a], _ll[b]
    x = math.radians(lo2 - lo1) * math.cos(math.radians((la1 + la2) / 2)); y = math.radians(la2 - la1)
    return 6371000 * math.hypot(x, y)
fast = [0]  # trips dropped for physically impossible hops (two trains merged in the feed)
dirfix = [0, 0]  # trips dropped as hopelessly mixed, trips whose direction was corrected
out = {}   # trip uid -> (trip row, stops). A trip near midnight appears in two daily files: keep one copy.
for d in (day - datetime.timedelta(days=1), day, day + datetime.timedelta(days=1)):  # late-night trips belong to the previous service day
    trips, sts = fetch(d)
    keep = {}
    for r in csv.DictReader(trips):
        if r['route_id'] in ('SI', 'SS') or int(r['num_schedule_rewrites'] or 0) > 0: continue
        keep[r['trip_uid']] = r
    rows = {}
    for r in csv.DictReader(sts):
        if r['trip_uid'] not in keep or r['stop_id'] not in parents: continue
        a = r['arrival_time'] or r['departure_time']; b = r['departure_time'] or r['arrival_time']
        if not a: continue
        a, b = int(float(a) - mid), int(float(b) - mid)
        if a < 0 or b > 2 * 86400 - 1: continue
        rows.setdefault(r['trip_uid'], []).append((a, max(a, b), r['stop_id']))
    for uid, v in rows.items():
        # direction from the stop codes (N = northbound = 0, S = 1): the feed mislabels ~1% of trips,
        # and a mislabelled trip can trap a leg for a day (Nov 6). Badly mixed trips are garbage: drop.
        cnt = collections.Counter(x[2][-1] for x in v if x[2][-1] in 'NS')
        if cnt:
            maj, k = cnt.most_common(1)[0]
            want = '0' if maj == 'N' else '1'
            if keep[uid]['direction_id'] != want:
                keep[uid] = dict(keep[uid], direction_id=want); dirfix[1] += 1
        v.sort()
        # drop repeated stops and non-monotonic glitches
        clean = []
        for a, b, s in v:
            if clean and (s == clean[-1][2] or a < clean[-1][1]): continue
            clean.append((a, b, s))
        if len(clean) < 2: continue
        segs = segments(keep[uid]['route_id'], clean)
        if len(segs) != 1 or len(segs[0]) != len(clean): fast[0] += 1
        for si, clean in enumerate(segs):
          uid2 = uid if si == 0 else f'{uid}~{si}'
          if True:
            clean = repair(keep[uid]['route_id'], clean)
            # the feed sometimes glues two different trains under one trip id: a station repeats or the
            # clock runs backwards. Keep only the part before the first such break (a real train never does it).
            seenst = set()
            for i, (a, b, s) in enumerate(clean):
                if s in seenst or (i and a < clean[i-1][1]):
                    clean = clean[:i]; repaired.append(1); break
                seenst.add(s)
            if len(clean) < 2: continue
            if uid2 in out:
                repaired.append(1)                      # duplicate copy from the neighbouring day's file
                if len(out[uid2][1]) >= len(clean): continue
            out[uid2] = (keep[uid], clean)
for uid, (t, clean) in out.items():
    ntr += 1
    tw.writerow([t['route_id'], uid, 'Weekday', '', t['direction_id'], ''])
    for i, (a, b, s) in enumerate(clean, 1):
        sw.writerow([uid, s, fmt(a), fmt(b), i]); nst += 1
TW.close(); SW.close()
if os.environ.get('DEBUG_SPLITS'):
    for k, v in SPLITS.most_common(15): print('split', k, v)
print(day, 'trips', ntr, 'stop events', nst, '| repaired: inserted', repaired[0], 'interior stops,', repaired[1], 'terminal arrivals,', len(repaired)-2, 'duplicate/glued trips fixed | direction:', dirfix[1], 'relabelled,', dirfix[0], 'mixed dropped,', fast[0], 'trips split where they broke every stopping pattern')
