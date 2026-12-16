# Build page/index.html: interactive map + timeline of the current best route.
# Usage: python3 page/build.py [plan.json]   (default: current leaderboard #1)
# Uses real GTFS track shapes and real per-stop times for every ride.
import json, csv, sys, os, subprocess, math
D = '/Users/arakelian/Desktop/garden/subway'
plan = sys.argv[1] if len(sys.argv) > 1 else subprocess.run(['python3', D+'/best.py', '1'], capture_output=True, text=True).stdout.split()[1]
P = json.load(open(plan)); acts = P['actions']; t00 = acts[0]['T0s']
stops = {r['stop_id']: r for r in csv.DictReader(open(D+'/gtfs/stops.txt'))}
par = {k: (r['parent_station'] or k) for k, r in stops.items()}
ll = lambda i: (float(stops[i]['stop_lat']), float(stops[i]['stop_lon']))
routes = {r['route_id']: r for r in csv.DictReader(open(D+'/gtfs/routes.txt'))}
trips = {r['trip_id']: r for r in csv.DictReader(open(D+'/gtfs/trips.txt'))}
shapes = {}
for r in csv.DictReader(open(D+'/gtfs/shapes.txt')):
    shapes.setdefault(r['shape_id'], []).append((int(r['shape_pt_sequence']), float(r['shape_pt_lat']), float(r['shape_pt_lon'])))
for k in shapes: shapes[k] = [(a, b) for _, a, b in sorted(shapes[k])]
need = {a['TripID'] for a in acts if a['TripID']}
st_times = {}
for r in csv.DictReader(open(D+'/gtfs/stop_times.txt')):
    if r['trip_id'] in need: st_times.setdefault(r['trip_id'], []).append(r)
def secs(t): h, m, s = map(int, t.split(':')); return h*3600+m*60+s
def dp(pts, eps=0.00006):  # Douglas-Peucker simplification (~6 m)
    if len(pts) < 3: return pts
    (y1, x1), (y2, x2) = pts[0], pts[-1]; dx, dy = x2-x1, y2-y1; L = math.hypot(dx, dy) or 1e-12
    i, dm = 0, -1
    for k in range(1, len(pts)-1):
        d = abs(dy*(pts[k][1]-x1) - dx*(pts[k][0]-y1)) / L
        if d > dm: i, dm = k, d
    return dp(pts[:i+1], eps)[:-1] + dp(pts[i:], eps) if dm > eps else [pts[0], pts[-1]]
def near(sh, p, lo=0):
    best, bi = 1e9, lo
    for k in range(lo, len(sh)):
        d = (sh[k][0]-p[0])**2 + ((sh[k][1]-p[1])*0.76)**2
        if d < best: best, bi = d, k
    return bi
r5 = lambda p: [round(p[0], 5), round(p[1], 5)]
bul = lambda r: {'6X': '6', '7X': '7', 'FX': 'F', 'H': 'S', 'FS': 'S', 'GS': 'S'}.get(r, r)
A, used = [], set()
for a in acts:
    o = dict(k=a['Kind'][0], r=a['Route'], b=bul(a['Route']), f=a['From'], to=a['To'], t0=a['T0s']-t00, t1=a['T1s']-t00, n=a['New'], m=round(a['Meters'] or 0))
    if a['Kind'] == 'ride':
        rows = sorted(st_times[a['TripID']], key=lambda r: int(r['stop_sequence']))
        ids = [par[r['stop_id']] for r in rows]
        i0 = ids.index(a['FromID']); i1 = len(ids)-1-ids[::-1].index(a['ToID'])
        seg = rows[i0:i1+1]; off = a['DayOffset'] - t00
        o['s'] = [par[r['stop_id']] for r in seg]
        o['st'] = [secs(r['departure_time'] if j < len(seg)-1 else r['arrival_time']) + off for j, r in enumerate(seg)]
        o['st'][0] = o['t0']; o['st'][-1] = o['t1']  # anchor to the plan's own times
        sh = shapes.get(trips[a['TripID']]['shape_id'])
        if sh:
            anchors, lo = [], 0
            for sid in o['s']:
                lo = near(sh, ll(sid), lo); anchors.append(lo)
            geo, ak = [], []
            for j in range(len(anchors)-1):
                piece = dp(sh[anchors[j]:anchors[j+1]+1]) if anchors[j+1] > anchors[j] else [ll(o['s'][j]), ll(o['s'][j+1])]
                if geo: piece = piece[1:]
                ak.append(len(geo) if not geo else len(geo)-1)
                geo += piece
            ak.append(len(geo)-1)
            o['g'] = [r5(p) for p in geo]; o['a'] = ak   # a[j] = index in g of stop j
        else:
            o['g'] = [r5(ll(s)) for s in o['s']]; o['a'] = list(range(len(o['s'])))
        used.update(o['s'])
    else:
        o['s'] = [a['FromID'], a['ToID']]; o['g'] = [r5(ll(a['FromID'])), r5(ll(a['ToID']))]; used.update(o['s'])
    A.append(o)
# faint background network: per route, the longest shapes with distinct endpoints
net = []
byr = {}
for t in trips.values():
    if t['route_id'] in ('SI', 'SS'): continue
    byr.setdefault(t['route_id'], set()).add(t['shape_id'])
for rid, sids in byr.items():
    seen = []
    for sid in sorted((s for s in sids if s in shapes), key=lambda s: -len(shapes[s])):
        sh = shapes[sid]; e = {tuple(r5(sh[0])), tuple(r5(sh[-1]))}
        if any(len(e & x) == 2 for x in seen): continue
        seen.append(e); net.append([rid, [r5(p) for p in dp(sh, 0.00015)]])
        if len(seen) >= 4: break
S = {i: [stops[i]['stop_name'], *r5(ll(i))] for i in used}
allst = [r5(ll(k)) for k, r in stops.items() if r['location_type'] == '1' and not k.startswith('S') or k in ('S01', 'S03', 'S04')]
C = {k: ['#'+(v['route_color'] or '808183'), '#'+(v['route_text_color'] or 'FFFFFF')] for k, v in routes.items()}
C['S'] = ['#808183', '#FFFFFF']
data = dict(plan=os.path.relpath(plan, D), total=P['total_seconds'], first=P['first_dep'], finish=P['finish'], t00=t00,
            stations=P['stations'], acts=A, st=S, col=C, net=net, allst=allst)
html = open(D+'/page/template.html').read().replace('/*DATA*/null', json.dumps(data, separators=(',', ':')))
open(D+'/page/index.html', 'w').write(html)
print('wrote page/index.html from', plan, len(html)//1024, 'KB')
