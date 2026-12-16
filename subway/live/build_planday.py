# Build a solver day folder (like realday/D) from the MTA "supplemented" GTFS, which includes planned work for the
# next 7 days. Trips active on day D, plus day D+1 trips leaving before 06:00 (shifted +24 h) so a run can cross midnight.
# Usage: python3 live/build_planday.py 2026-12-16
import csv, sys, os, shutil, datetime
S = '/Users/arakelian/Desktop/garden/subway'; G = f'{S}/live/supp'
d = datetime.date.fromisoformat(sys.argv[1]); d1 = d + datetime.timedelta(1)
def active(day):
    key = day.strftime('%Y%m%d'); wd = day.strftime('%A').lower(); on = set()
    for r in csv.DictReader(open(f'{G}/calendar.txt')):
        if r[wd] == '1' and r['start_date'] <= key <= r['end_date']: on.add(r['service_id'])
    for r in csv.DictReader(open(f'{G}/calendar_dates.txt')):
        if r['date'] == key: (on.add if r['exception_type'] == '1' else on.discard)(r['service_id'])
    return on
A0, A1 = active(d), active(d1)
out = f'{S}/live/plan_{d}'; os.makedirs(out, exist_ok=True)
for f in ('stops.txt', 'routes.txt', 'transfers.txt'): shutil.copy(f'{S}/gtfs/{f}', out)
trips = {}; rows = []
for r in csv.DictReader(open(f'{G}/trips.txt')):
    if r['service_id'] in A0: trips[r['trip_id']] = (r, 0)
    elif r['service_id'] in A1: trips[r['trip_id'] + '_D1'] = (r, 86400)
hms = lambda s: sum(int(x) * k for x, k in zip(s.split(':'), (3600, 60, 1)))
fmt = lambda t: f'{t // 3600:02d}:{t % 3600 // 60:02d}:{t % 60:02d}'
st = {}
for r in csv.DictReader(open(f'{G}/stop_times.txt')):
    for tid, off in ((r['trip_id'], 0), (r['trip_id'] + '_D1', 86400)):
        if tid in trips and trips[tid][1] == off:
            st.setdefault(tid, []).append((int(r['stop_sequence']), r['stop_id'], hms(r['arrival_time']) + off, hms(r['departure_time']) + off))
keep = {t for t, v in st.items() if not (trips[t][1] and min(x[3] for x in v) >= 86400 + 6 * 3600)}
with open(f'{out}/trips.txt', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['route_id', 'trip_id', 'service_id', 'trip_headsign', 'direction_id', 'shape_id'])
    for t in sorted(keep): r = trips[t][0]; w.writerow([r['route_id'], t, 'Weekday', r['trip_headsign'], r['direction_id'], ''])
with open(f'{out}/stop_times.txt', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['trip_id', 'stop_id', 'arrival_time', 'departure_time', 'stop_sequence'])
    for t in sorted(keep):
        for sq, sid, a, b in sorted(st[t]): w.writerow([t, sid, fmt(a), fmt(b), sq])
print(d, 'services', len(A0), '+', len(A1), '| trips', len(keep), '->', out)
