# actuals.py - what the trains ACTUALLY did, recovered from the recorded GTFS-realtime snapshots, plus a check of
# how good the live predictions were.
#
#   python3 live/actuals.py                         # all recorded snapshots -> live/actual_<day>/ + error report
#   python3 live/actuals.py --day 2026-12-16        # service day whose midnight is t=0 (times before it dropped)
#   python3 live/actuals.py --from "2026-12-16 05:00" --to "2026-12-17 02:00" --day 2026-12-16
#   python3 live/actuals.py --no-write              # just the prediction-error report
#
# How an "actual" departure is found: each trip's update lists only the stops still ahead of it. When a stop
# drops out of the list, the train has left it; its actual departure = the LAST prediction the feed gave for that
# stop (capped at the time of the first snapshot that no longer lists it - it cannot have left later than that).
# Only stops that were AHEAD of the new first listed stop count as passed; a stop that vanishes from the middle or
# end of the list was rerouted/skipped, not served, and is dropped. When a whole trip vanishes (reached its terminal), the stops it
# still listed count as served only if their last prediction was <= vanish time + 2 min.
#
# Output folder has the same CSV layout as realday/<date>/ (trips.txt, stop_times.txt + copies of stops.txt,
# routes.txt, transfers.txt), so the solver replays it with GTFS_DIR=.../live/actual_<day>.
import os, sys, csv, shutil, datetime, argparse, statistics
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import snap

S = snap.S
PASS_SLACK = 120   # s: a vanished stop counts as served if its last prediction <= vanish snapshot + this
GONE = 600         # s: a trip missing from its feed this long is closed (brief dropouts are tolerated)
LEADS = {5: (270, 330), 10: (570, 630), 20: (1140, 1260)}  # validation buckets: minutes -> lead window (s)


class Trip:
    __slots__ = ('tid', 'route', 'dir', 'feed', 'pend', 'done', 'last', 'gone')

    def __init__(self, tid, route, dr, feed):
        self.tid, self.route, self.dir, self.feed = tid, route, dr, feed
        self.pend = {}   # stop -> (arr, dep) last prediction, still listed
        self.done = {}   # stop -> (arr, dep) observed actual
        self.last = 0    # feed time it was last listed
        self.gone = 0    # feed time of the first snapshot that no longer listed it (0 = listed)


def run(t0=None, t1=None):
    idx = snap.index()
    trips, stats = {}, {'snaps': 0, 'capped': 0, 'skipped_stops': 0}
    veh = {}       # (key, stop) -> [first, last] epoch the vehicle feed said STOPPED_AT that stop
    preds = []     # (key, stop, lead_minutes, predicted_dep, snapshot_time)
    span = [None, None]
    for feed in snap.FEEDS:
        for ts, path in idx[feed]:
            if (t0 and ts < t0) or (t1 and ts > t1):
                continue
            p = snap.parse(path)
            if p is None:
                continue
            tf, upd, vs = p
            tf = tf or int(ts.timestamp())
            stats['snaps'] += 1
            span[0] = min(span[0] or tf, tf); span[1] = max(span[1] or tf, tf)
            seen = set()
            for key, tid, route, dr, stops in upd:
                seen.add(key)
                t = trips.get(key)
                if t is None:
                    t = trips[key] = Trip(tid, route, dr, feed)
                cur = {s: (a, d) for s, a, d in stops}
                prev = list(t.pend)           # last listing, in trip order
                first = prev.index(stops[0][0]) if stops[0][0] in t.pend else None
                for i, s in enumerate(prev):
                    if s not in cur:          # stop dropped out of the update -> train left it (or skips it)
                        a, d = t.pend[s]
                        if first is not None:  # order known: before the new first stop = passed, after = skipped
                            if i < first:
                                close_stop(t, s, a, d, tf, stats, force=True)
                            else:
                                stats['skipped_stops'] += 1
                        else:                  # new first stop never seen before: fall back to the time rule
                            close_stop(t, s, a, d, tf, stats)
                t.pend = cur
                t.last, t.gone = tf, 0
                for s, a, d in stops:          # remember predictions at the validation leads
                    lead = d - tf
                    for m, (lo, hi) in LEADS.items():
                        if lo <= lead <= hi:
                            preds.append((key, s, m, d, tf))
            for key, (s, status, vt) in vs.items():
                if status == 1 and vt:  # STOPPED_AT
                    r = veh.setdefault((key, s), [vt, vt])
                    r[0], r[1] = min(r[0], vt), max(r[1], vt)
            # trips of THIS feed that were not listed: start/continue their absence clock, close after GONE
            for key, t in trips.items():
                if key in seen or not t.pend or t.feed != feed:
                    continue
                if not t.gone:
                    t.gone = tf
                elif tf - t.gone >= GONE:
                    close_trip(t, stats)
    for t in trips.values():  # end of recording: vanished trips close; still-listed stops are the future, dropped
        if t.gone and t.pend:
            close_trip(t, stats)
    return trips, veh, preds, stats, span


def close_stop(t, s, a, d, tf, stats, force=False):
    if d > tf + PASS_SLACK and not force:
        stats['skipped_stops'] += 1   # still predicted in the future when it vanished: rerouted, not served
        return
    if d > tf:
        stats['capped'] += 1
        d = tf
    t.done[s] = (min(a, d), d)


def close_trip(t, stats):
    for s, (a, d) in t.pend.items():
        close_stop(t, s, a, d, t.gone, stats)
    t.pend = {}


def write_day(trips, day, out):
    base = snap.midnight(day)
    stops_ok = {r['stop_id'] for r in csv.DictReader(open(f'{S}/gtfs/stops.txt'))}
    os.makedirs(out, exist_ok=True)
    for f in ('stops.txt', 'routes.txt', 'transfers.txt'):
        shutil.copy(f'{S}/gtfs/{f}', out)
    fmt = lambda x: f'{x // 3600:02d}:{x % 3600 // 60:02d}:{x % 60:02d}'
    nt = ns = bad = 0
    with open(f'{out}/trips.txt', 'w', newline='') as ft, open(f'{out}/stop_times.txt', 'w', newline='') as fs:
        wt, ws = csv.writer(ft), csv.writer(fs)
        wt.writerow(['route_id', 'trip_id', 'service_id', 'trip_headsign', 'direction_id', 'shape_id'])
        ws.writerow(['trip_id', 'stop_id', 'arrival_time', 'departure_time', 'stop_sequence'])
        for key in sorted(trips):
            t = trips[key]
            rows, last = [], -1
            for s, (a, d) in sorted(t.done.items(), key=lambda kv: (kv[1][1], kv[1][0])):
                a, d = a - base, d - base
                if a < 0 or s not in stops_ok:
                    bad += 1
                    continue
                a = max(a, last)       # keep times non-decreasing along the trip
                rows.append((s, a, max(a, d)))
                last = max(a, d)
            if len(rows) < 2:
                continue
            tid = key.replace('/', '_')
            wt.writerow([t.route, tid, 'Weekday', '', t.dir, ''])
            for i, (s, a, d) in enumerate(rows, 1):
                ws.writerow([tid, s, fmt(a), fmt(d), i])
            nt += 1; ns += len(rows)
    return nt, ns, bad


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))]


def validate(trips, veh, preds, end):
    # only predictions whose train had 10 min of recording left after its predicted time to be observed;
    # otherwise late trains near the end of the recording would be missing and the errors biased "early"
    preds = [p for p in preds if p[3] + 600 <= end]
    print('\nPrediction error = predicted departure - observed departure (s); + means the train left EARLIER than predicted')
    print(f"{'lead':>6} {'n':>7} {'trains':>7} {'median':>7} {'med|e|':>7} {'p90|e|':>7} {'p95|e|':>7} {'late>2m':>8} {'early>2m':>9} {'unmatched':>9}")
    for m in LEADS:
        errs, tr, miss = [], set(), 0
        for key, s, mm, d, tf in preds:
            if mm != m:
                continue
            miss += 1
            act = trips[key].done.get(s) if key in trips else None
            if act:
                errs.append(d - act[1]); tr.add(key); miss -= 1
        if not errs:
            print(f'{m:>4}min  no matched predictions yet'); continue
        ab = [abs(e) for e in errs]
        late = sum(e < -120 for e in errs) / len(errs); early = sum(e > 120 for e in errs) / len(errs)
        print(f'{m:>4}min {len(errs):>7} {len(tr):>7} {statistics.median(errs):>7.0f} {statistics.median(ab):>7.0f} '
              f'{pct(ab, .9):>7} {pct(ab, .95):>7} {late:>8.1%} {early:>9.1%} {miss / (miss + len(errs)):>8.1%}')
    # sanity check of the "actual" proxy against the vehicle feed: a train seen STOPPED_AT a stop at time v
    # should not have departed it before v
    diffs = []
    for (key, s), (v0, v1) in veh.items():
        act = trips[key].done.get(s) if key in trips else None
        if act:
            diffs.append(act[1] - v1)
    if diffs:
        print(f'\nProxy check vs vehicle STOPPED_AT reports ({len(diffs)} stop visits): observed dep - last STOPPED_AT '
              f'time: median {statistics.median(diffs):.0f}s, p10 {pct(diffs, .1)}s, p90 {pct(diffs, .9)}s, '
              f'dep before last STOPPED_AT by >60s: {sum(d < -60 for d in diffs) / len(diffs):.1%}')


def timetable_check(trips):
    """Baseline: how far the PUBLISHED timetable (MTA supplemented GTFS in live/supp, planned work included) is from
    the observed departures, on the same trips/stops. Trips are matched on origin-time + route + direction, the part
    of the trip id that realtime and static share (e.g. 136350_2..S). Added/unscheduled trips do not match."""
    import re
    G = f'{S}/live/supp'
    key_rt = lambda tid: (re.match(r'(\d{6}_[^.]+\.+[NS])', tid) or [None])[0]
    want = {}  # (date, origin key) -> trip
    for k, t in trips.items():
        if t.done and key_rt(t.tid):
            want[(k.split('/')[0], key_rt(t.tid))] = t
    dates = {d for d, _ in want}
    def active(key):
        day = datetime.datetime.strptime(key, '%Y%m%d'); wd = day.strftime('%A').lower(); on = set()
        for r in csv.DictReader(open(f'{G}/calendar.txt')):
            if r[wd] == '1' and r['start_date'] <= key <= r['end_date']: on.add(r['service_id'])
        for r in csv.DictReader(open(f'{G}/calendar_dates.txt')):
            if r['date'] == key: (on.add if r['exception_type'] == '1' else on.discard)(r['service_id'])
        return on
    act = {d: active(d) for d in dates}
    st2 = {}  # static trip_id -> (date, trip)
    for r in csv.DictReader(open(f'{G}/trips.txt')):
        m = re.search(r'_(\d{6}_[^.]+\.+[NS])', r['trip_id'])
        if not m: continue
        for d in dates:
            if r['service_id'] in act[d] and (d, m.group(1)) in want:
                st2[r['trip_id']] = (d, want[(d, m.group(1))])
    errs, n_tr = [], set()
    for r in csv.DictReader(open(f'{G}/stop_times.txt')):
        x = st2.get(r['trip_id'])
        if not x: continue
        d, t = x
        o = t.done.get(r['stop_id'])
        if not o: continue
        h, mi, se = map(int, r['departure_time'].split(':'))
        sched = snap.midnight(datetime.datetime.strptime(d, '%Y%m%d').date()) + h * 3600 + mi * 60 + se
        errs.append(sched - o[1]); n_tr.add(id(t))
    if errs:
        ab = [abs(e) for e in errs]
        print(f'\nTimetable baseline (scheduled - observed departure, {len(errs)} stop departures on {len(n_tr)} of '
              f'{len(want)} trips matched): median {statistics.median(errs):.0f}s, median|e| {statistics.median(ab):.0f}s, '
              f'p90|e| {pct(ab, .9)}s, p95|e| {pct(ab, .95)}s')
    else:
        print('\nTimetable baseline: no trips matched')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--day', help='service day YYYY-MM-DD (default: date of the first snapshot used)')
    ap.add_argument('--from', dest='t0'); ap.add_argument('--to', dest='t1')
    ap.add_argument('--out', help='output folder (default live/actual_<day>)')
    ap.add_argument('--no-write', action='store_true')
    ap.add_argument('--sched', action='store_true', help='also compare the published timetable (slower, ~10 s)')
    a = ap.parse_args()
    idx = snap.index()
    t0 = snap.parse_time(a.t0, idx) if a.t0 else None
    t1 = snap.parse_time(a.t1, idx) if a.t1 else None
    trips, veh, preds, stats, span = run(t0, t1)
    st = lambda e: datetime.datetime.fromtimestamp(e).strftime('%Y-%m-%d %H:%M:%S')
    nd = sum(len(t.done) for t in trips.values())
    print(f"snapshots {stats['snaps']} ({st(span[0])} -> {st(span[1])}) | trips {len(trips)} | observed stop departures {nd} "
          f"| capped {stats['capped']} | vanished-but-future (skipped) {stats['skipped_stops']}")
    if not a.no_write:
        day = datetime.date.fromisoformat(a.day) if a.day else datetime.datetime.fromtimestamp(span[0]).date()
        out = a.out or f'{S}/live/actual_{day}'
        nt, ns, bad = write_day(trips, day, out)
        print(f'day file: {nt} trips, {ns} stop times -> {out} (dropped {bad} stops: before day start or unknown stop id)')
    validate(trips, veh, preds, span[1])
    if a.sched:
        timetable_check(trips)
