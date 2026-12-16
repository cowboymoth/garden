# snap.py - turn the recorded MTA GTFS-realtime snapshots into the replanner's Pred JSON.
#
#   python3 live/snap.py latest                      # newest snapshot set -> JSON on stdout
#   python3 live/snap.py "2026-12-15 23:45:00"       # the 8 feeds nearest to and not after that time
#   python3 live/snap.py 23:45:00 --day 2026-12-15   # --day = service day whose midnight is t=0
#   python3 live/snap.py latest -o live/preds.json   # write to a file (atomic rename, safe to poll)
#
# Output: {"now": <s after service-day midnight>, "day": "YYYY-MM-DD", "snap": {feed: "YYYYMMDD-HHMMSS"},
#          "preds": [{"Trip", "Route", "Dir", "Stops": [{"Stop", "Arr", "Dep"}]}]}
# Matches swarm/rp2/solver.go Pred/PredStop: times are seconds after the service day's local midnight and keep
# counting past 24:00 (00:30 the next morning = 88200). Dir 0 = northbound (N stop suffix), 1 = southbound (S),
# the same as direction_id in the static GTFS. Stops already passed (time < now - 60 s) are dropped.
#
# The service day defaults to the local date of the snapshot. A run that crosses midnight must pass --day
# (or SERVICE_DAY=YYYY-MM-DD) so the clock keeps counting instead of wrapping to 0.
import gzip, os, sys, glob, json, csv, datetime, argparse
from google.transit import gtfs_realtime_pb2

S = '/Users/arakelian/Desktop/garden/subway'
RAW = f'{S}/live/raw'
FEEDS = ['gtfs', 'gtfs-ace', 'gtfs-bdfm', 'gtfs-g', 'gtfs-jz', 'gtfs-nqrw', 'gtfs-l', 'gtfs-si']
STALE = 600  # a feed whose newest snapshot is older than this (s) is left out (recorder fetch failing)

STATIC_ROUTES = {r['route_id'] for r in csv.DictReader(open(f'{S}/gtfs/routes.txt'))}


def route_id(r, stop_ids):
    """Feed route id -> static GTFS route id. The feeds already use the static ids (A, GS, FS, H, SI, 6X ...);
    this only patches the odd variants seen in other NYCT feeds (5X, SS, bare S)."""
    if r in STATIC_ROUTES:
        return r
    if r.endswith('X') and r[:-1] in STATIC_ROUTES:  # e.g. 5X: no separate static route, it is a 5
        return r[:-1]
    if r == 'SS':
        return 'SI'
    if r == 'S' and stop_ids:  # bare "S" shuttle: tell them apart by stop prefix
        return {'9': 'GS', 'S': 'FS', 'H': 'H'}.get(stop_ids[0][0], 'GS')
    return r  # unknown: passed through (the solver skips routes it does not know)


def stamp(dirname, fname):
    """raw/YYYYMMDD/HHMMSS_feed.pb.gz -> local datetime of the poll."""
    return datetime.datetime.strptime(os.path.basename(dirname) + fname[:6], '%Y%m%d%H%M%S')


def index(days=None):
    """All recorded snapshots: {feed: sorted [(datetime, path)]}. days = list of YYYYMMDD folders (default all)."""
    out = {f: [] for f in FEEDS}
    dirs = sorted(glob.glob(f'{RAW}/2*'))
    if days:
        dirs = [d for d in dirs if os.path.basename(d) in days]
    for d in dirs:
        for fn in os.listdir(d):
            if not fn.endswith('.pb.gz'):
                continue
            feed = fn[7:-6]
            if feed in out:
                out[feed].append((stamp(d, fn), f'{d}/{fn}'))
    for f in out:
        out[f].sort()
    return out


def parse(path):
    """One snapshot -> (header epoch, [(key, trip_id, route, dir, [(stop, arr_epoch, dep_epoch)])], vehicles).
    key = start_date/trip_id, unique across days (trip ids repeat every day). Missing arrival or departure is
    filled from the other; a stop with neither is skipped. vehicles = {key: (stop_id, status, epoch)}."""
    m = gtfs_realtime_pb2.FeedMessage()
    try:
        m.ParseFromString(gzip.open(path).read())
    except Exception as e:  # truncated file (recorder mid-write) or bad fetch: skip it
        print(f'warn: cannot parse {path}: {e}', file=sys.stderr)
        return None
    trips, veh = [], {}
    for e in m.entity:
        if e.HasField('trip_update'):
            tu = e.trip_update
            stops = []
            for s in tu.stop_time_update:
                a = s.arrival.time if s.HasField('arrival') else 0
                d = s.departure.time if s.HasField('departure') else 0
                if not (a or d):
                    continue
                stops.append((s.stop_id, a or d, d or a))
            if not stops:
                continue
            # direction: from the N/S suffix of the stop ids (the trip id also says ..N/..S, stop ids are surer)
            suf = stops[0][0][-1]
            dr = 0 if suf == 'N' else 1 if suf == 'S' else (0 if '..N' in tu.trip.trip_id else 1)
            key = tu.trip.start_date + '/' + tu.trip.trip_id
            trips.append((key, tu.trip.trip_id, route_id(tu.trip.route_id, [x[0] for x in stops]), dr, stops))
        elif e.HasField('vehicle') and e.vehicle.stop_id:
            v = e.vehicle
            veh[v.trip.start_date + '/' + v.trip.trip_id] = (v.stop_id, v.current_status, v.timestamp)
    return m.header.timestamp, trips, veh


def parse_time(s, idx):
    """'latest' | epoch | 'YYYY-MM-DD HH:MM[:SS]' | 'YYYYMMDD-HHMMSS' | 'HH:MM[:SS]' (on the newest recorded date)."""
    newest = max(v[-1][0] for v in idx.values() if v)
    if s == 'latest':
        return newest
    if s.isdigit() and len(s) >= 9:
        return datetime.datetime.fromtimestamp(int(s))
    for f in ('%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M', '%Y%m%d-%H%M%S', '%Y-%m-%dT%H:%M:%S'):
        try:
            return datetime.datetime.strptime(s, f)
        except ValueError:
            pass
    for f in ('%H:%M:%S', '%H:%M'):
        try:
            t = datetime.datetime.strptime(s, f).time()
            return datetime.datetime.combine(newest.date(), t)
        except ValueError:
            pass
    raise SystemExit(f'cannot parse time {s!r}')


def midnight(day):
    """Epoch of local midnight starting the service day (DST-safe via local mktime)."""
    return int(datetime.datetime.combine(day, datetime.time()).timestamp())


def snapshot(when='latest', day=None, slack=60):
    """Pred JSON dict for the snapshot set at/just before `when`. day = service day (date); default = date of `when`."""
    idx = index()
    T = parse_time(when, idx) if isinstance(when, str) else when
    day = day or (datetime.date.fromisoformat(os.environ['SERVICE_DAY']) if os.environ.get('SERVICE_DAY') else T.date())
    base = midnight(day)
    now = int(T.timestamp()) - base
    preds, used, warn = [], {}, []
    for feed in FEEDS:
        cand = [x for x in idx[feed] if x[0] <= T]
        if not cand:
            warn.append(f'{feed}: no snapshot')
            continue
        ts, path = cand[-1]
        age = (T - ts).total_seconds()
        if age > STALE:
            warn.append(f'{feed}: newest snapshot {age:.0f}s old, skipped')
            continue
        if age > 90:
            warn.append(f'{feed}: snapshot {age:.0f}s old')
        p = parse(path)
        if p is None:
            warn.append(f'{feed}: unreadable')
            continue
        used[feed] = ts.strftime('%Y%m%d-%H%M%S')
        for key, tid, route, dr, stops in p[1]:
            st = []
            for sid, a, d in stops:
                a, d = a - base, d - base
                if max(a, d) < now - slack:
                    continue  # already passed
                st.append({'Stop': sid, 'Arr': a, 'Dep': d})
            if st:
                preds.append({'Trip': key, 'Route': route, 'Dir': dr, 'Stops': st})
    return {'now': now, 'day': day.isoformat(), 'snap': used, 'warnings': warn, 'preds': preds}


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('when', nargs='?', default='latest')
    ap.add_argument('--day', help='service day YYYY-MM-DD (its midnight is t=0)')
    ap.add_argument('-o', '--out', help='write JSON here (atomic) instead of stdout')
    a = ap.parse_args()
    j = snapshot(a.when, datetime.date.fromisoformat(a.day) if a.day else None)
    for w in j['warnings']:
        print('warn:', w, file=sys.stderr)
    s = json.dumps(j, separators=(',', ':'))
    if a.out:
        with open(a.out + '.tmp', 'w') as f:
            f.write(s)
        os.replace(a.out + '.tmp', a.out)
        n = sum(len(p['Stops']) for p in j['preds'])
        print(f"now={j['now']} ({j['now']//3600:02d}:{j['now']%3600//60:02d}:{j['now']%60:02d}) trains={len(j['preds'])} stops={n} -> {a.out}", file=sys.stderr)
    else:
        print(s)
