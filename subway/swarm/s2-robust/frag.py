# frag.py: compare a plan's real-day timelines with its timetable timeline, leg by leg.
# For each timetable ride (in order) we find the matching real ride (same from->to station names,
# greedy forward). "lateness" = real arrival - timetable arrival. The LOSS charged to a step is how
# much lateness grew during it, split into:
#   wait loss  = growth between previous arrival and this boarding (missed connection / headway)
#   ride loss  = growth while on the train (in-train time longer than timetable)
# Usage: python3 frag.py TT.out DIR prefix  (reads DIR/prefix.<date>.out for train days)
import re, sys, collections
L = re.compile(r'^(\+1 )?(\d\d):(\d\d):(\d\d)-(\+1 )?(\d\d):(\d\d):(\d\d) (ride|walk) (.{4})(.{30}) -> (.{30})\s+\+(\d+)\s+(\d+)')
def sec(p, h, m, s): return (86400 if p else 0) + int(h)*3600 + int(m)*60 + int(s)
def parse(fn):
    out = []
    for ln in open(fn):
        m = L.match(ln)
        if not m: continue
        g = m.groups()
        out.append(dict(t0=sec(*g[0:4]), t1=sec(*g[4:8]), kind=g[8], route=g[9].strip(), frm=g[10].strip(), to=g[11].strip(), new=int(g[12]), cum=int(g[13])))
    # drop exact duplicate lines (solver sometimes prints a line twice)
    ded = []
    for r in out:
        if ded and r == ded[-1]: continue
        ded.append(r)
    return ded
def fmt(t): return ('+1 ' if t >= 86400 else '') + f'{t%86400//3600:02d}:{t%3600//60:02d}'
if __name__ == '__main__':
    tt = parse(sys.argv[1]); d = sys.argv[2]; pre = sys.argv[3]
    days = [l.split()[0] for l in open('/Users/arakelian/Desktop/garden/subway/realday/days_' + (sys.argv[4] if len(sys.argv) > 4 else 'train') + '.txt') if l.strip() and not l.startswith('#')]
    import os
    days = [x for x in days if x not in os.environ.get('EXCL', '').split(',')]
    rides = [r for r in tt if r['kind'] == 'ride']
    tot_wait = collections.defaultdict(list); tot_ride = collections.defaultdict(list); late_at = collections.defaultdict(list)
    sweep = {}
    for day in days:
        rl = parse(f'{d}/{pre}.{day}.out')
        j = 0; prev_late = 0; prev_key = 'start'
        for i, r in enumerate(rides):
            k = j
            while k < len(rl) and not (rl[k]['kind'] == 'ride' and rl[k]['frm'] == r['frm'] and rl[k]['to'] == r['to']): k += 1
            key = f"{i:02d} {r['route']:2s} {r['frm'][:22]} -> {r['to'][:22]} (tt {fmt(r['t0'])})"
            if k >= len(rl):  # not ridden as planned on this day (leg skipped/rerouted)
                late_at[key].append(None); continue
            x = rl[k]; j = k + 1
            lb = x['t0'] - r['t0']; la = x['t1'] - r['t1']
            tot_wait[key].append(lb - prev_late); tot_ride[key].append(la - lb); late_at[key].append(la)
            prev_late = la
        # plan end = arrival of the last matched ride; sweep = what's after it
        fin = rl[-1]['t1'] if rl else 0
        sweep[day] = (fin - rides[-1]['t1'], prev_late)
    rows = []
    for key in late_at:
        w = tot_wait.get(key, []); rr = tot_ride.get(key, [])
        rows.append((sum(max(0, v) for v in w) + sum(max(0, v) for v in rr), key, w, rr, late_at[key]))
    rows.sort(reverse=True)
    print(f"{'step':70s} {'loss_tot':>8s} {'wait+':>6s} {'ride+':>6s} {'days>5m':>7s} {'med':>5s} {'max':>5s} {'late_med':>8s} {'miss':>4s} {'net':>5s}")
    for tot, key, w, rr, la in rows:
        per = [max(0, a) + max(0, b) for a, b in zip(w, rr)]
        per_s = sorted(per)
        lm = sorted(v for v in la if v is not None)
        print(f"{key:70s} {tot/60:8.0f} {sum(max(0,v) for v in w)/60:6.0f} {sum(max(0,v) for v in rr)/60:6.0f} {sum(p > 300 for p in per):7d} {per_s[len(per_s)//2]/60 if per else 0:5.0f} {max(per)/60 if per else 0:5.0f} {lm[len(lm)//2]/60 if lm else 0:8.0f} {sum(v is None for v in la):4d} {(sum(w)+sum(rr))/60:5.0f}")
    print('\nper day: lateness at last planned ride (min) | extra after plan end incl. sweep (min)')
    for day in days: print(day, f"{sweep[day][1]/60:6.0f}", f"{(sweep[day][0]-sweep[day][1])/60:6.0f}")
