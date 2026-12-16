# Replay a plan (.legs) against recorded real train movements on many real weekdays.
# For each day: follow the plan's legs in order, always boarding the first real train that
# serves the needed stops (like a runner with a printed plan), then sweep up anything the
# day's disruptions made you miss (greedy completion). Prints elapsed per day + summary.
# Usage: python3 realday/replay.py plan.legs 2026-11-03 2026-12-11
import sys, os, subprocess, datetime, re, json
R = '/Users/arakelian/Desktop/garden/subway/realday'; S = '/Users/arakelian/Desktop/garden/subway'
legs, a, b = sys.argv[1], *map(datetime.date.fromisoformat, sys.argv[2:4])
skip = {datetime.date(2026, 11, 26), datetime.date(2026, 11, 27)}  # Thanksgiving + day after
out = []
d = a
while d <= b:
    if d.weekday() < 5 and d not in skip:
        if not os.path.exists(f'{R}/{d}/stop_times.txt'):
            subprocess.run(['python3', f'{R}/build_day.py', str(d)], check=True, capture_output=True)
        env = dict(os.environ, GTFS_DIR=f'{R}/{d}', NOCOPY='1', PLAN='1', COMPLETE='1', GOMAXPROCS='2')
        txt = subprocess.run([f'{S}/solver', '-legs', legs], env=env, capture_output=True, text=True).stdout
        m = re.findall(r'covered (\d+)/(\d+), first train (\S+), now (.+?), elapsed (\d+):(\d\d):(\d\d)', txt)
        if m:
            c, n, ft, fin, h, mi, s = m[-1]; el = int(h)*3600+int(mi)*60+int(s)
            out.append(dict(day=str(d), wd=d.strftime('%a'), covered=int(c), stations=int(n), first=ft, finish=fin, el=el))
            print(f'{d} {d:%a} covered {c}/{n} first {ft} finish {fin} elapsed {h}:{mi}:{s}', flush=True)
    d += datetime.timedelta(days=1)
full = sorted(x['el'] for x in out if x['covered'] == x['stations'])
f = lambda s: f'{s//3600}:{s//60%60:02d}:{s%60:02d}'
if full:
    print(f'days fully covered: {len(full)}/{len(out)} | best {f(full[0])} | median {f(full[len(full)//2])} | worst {f(full[-1])} | under 21:14:42: {sum(x < 76482 for x in full)}')
json.dump(out, open(f'{R}/replay_{os.path.basename(legs)}.json', 'w'), indent=1)
