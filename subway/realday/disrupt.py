# Per-day disruption score: for every (line, station, hour) cell, compare that day's real stop count with the
# median across all recorded weekdays. A cell is "disrupted" if normally served (median >= 2 trains/hour)
# but that day had <= 30% of normal. Score = number of disrupted cells between 02:00 and 26:00 (02:00 next day).
import csv, os, collections, statistics
from concurrent.futures import ProcessPoolExecutor
R = '/Users/arakelian/Desktop/garden/subway/realday'
days = sorted(d for d in os.listdir(R) if d.startswith('2026-') and os.path.exists(f'{R}/{d}/stop_times.txt'))
def count(d):
    rt = {r['trip_id']: r['route_id'] for r in csv.DictReader(open(f'{R}/{d}/trips.txt'))}
    c = collections.Counter()
    for r in csv.DictReader(open(f'{R}/{d}/stop_times.txt')):
        h = int(r['departure_time'][:2])
        if 2 <= h < 26: c[(rt[r['trip_id']], r['stop_id'][:3], h)] += 1
    return d, c
if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: C = dict(ex.map(count, days))
    cells = set().union(*[set(c) for c in C.values()])
    med = {k: statistics.median(C[d].get(k, 0) for d in days) for k in cells}
    norm = [k for k in cells if med[k] >= 2 and not k[0].endswith('X')]  # express variants (6X/7X/FX) don't strand a runner
    rows = []
    for d in days:
        bad = [k for k in norm if C[d].get(k, 0) <= 0.3 * med[k]]
        lines = collections.Counter(k[0] for k in bad)
        rows.append((len(bad), d, ', '.join(f'{l}:{n}' for l, n in lines.most_common(4))))
    rows.sort()
    with open(f'{R}/disruption.txt', 'w') as f:
        f.write('# disrupted (line,station,hour) cells per day, 02:00-26:00; lower = cleaner\n')
        for n, d, s in rows: f.write(f'{d} {n:5d}  {s}\n')
    print(open(f'{R}/disruption.txt').read())
