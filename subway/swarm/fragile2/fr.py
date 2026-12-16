# fr.py: where does a route fall behind its timetable plan on real days?
# usage: python3 fr.py TT.out OUTDIR [top N]
# For each timetable ride (in order) find the matching real ride (same from->to station, greedy forward).
# lag = (real time - real first train) - (tt time - tt first train)   -> lag that actually costs elapsed time
# growth at a step = lag after the ride - lag after the previous matched ride
#   wait part = boarding lag - previous lag   (missed connection / headway / service gap)
#   ride part = arrival lag - boarding lag      (slower train than scheduled)
# MISS = wait growth > 150 s (more than ~one 2-3 min headway of slop).
# CASCADE = how much MORE lag the rest of the day adds after a miss than after a clean connection:
#   downstream(day) = final lag - lag after this step;  cascade = mean(downstream|miss) - mean(downstream|no miss)
import re, sys, os, collections, statistics as st
L = re.compile(r'^(\+1 )?(\d\d):(\d\d):(\d\d)-(\+1 )?(\d\d):(\d\d):(\d\d) (ride|walk) (.{4})(.{30}) -> (.{30})\s+\+(\d+)\s+(\d+)')
E = re.compile(r'covered (\d+)/(\d+), first train ((?:\+1 )?\d\d:\d\d:\d\d)')
def ts(s):
    d = 0
    if s.startswith('+1 '): d, s = 86400, s[3:]
    h, m, x = map(int, s.split(':')); return d + h*3600 + m*60 + x
def sec(p, h, m, s): return (86400 if p else 0) + int(h)*3600 + int(m)*60 + int(s)
def parse(fn):
    out = []; first = None; full = False
    for ln in open(fn):
        m = L.match(ln)
        if m:
            g = m.groups()
            r = dict(t0=sec(*g[0:4]), t1=sec(*g[4:8]), kind=g[8], route=g[9].strip(), frm=g[10].strip(), to=g[11].strip(), new=int(g[12]), cum=int(g[13]))
            if not out or r != out[-1]: out.append(r)
        e = E.search(ln)
        if e: first = ts(e.group(3)); full = e.group(1) == e.group(2)
    last = max((r['t1'] for r in out if r['new'] > 0), default=None)
    return out, first, (last - first) if (full and last) else None
def hm(t): return ('+1 ' if t >= 86400 else '') + f'{t%86400//3600:02d}:{t%3600//60:02d}'
tt, ttf, _ = parse(sys.argv[1]); od = sys.argv[2]; top = int(sys.argv[3]) if len(sys.argv) > 3 else 25
rides = [r for r in tt if r['kind'] == 'ride']
tt_end = max(r['t1'] for r in rides if r['new'] > 0) - ttf
days = sorted(f[:-4] for f in os.listdir(od) if f.endswith('.out'))
res = {}; sweep = {}
for d in days:
    rl, rf, el = parse(f'{od}/{d}.out')
    if el is None: continue      # failed day (data artifact) - excluded from the ranking
    j = 0; prev = 0; row = []
    for i, r in enumerate(rides):
        k = j
        while k < min(len(rl), j + 10) and not (rl[k]['kind'] == 'ride' and rl[k]['frm'] == r['frm'] and rl[k]['to'] == r['to']): k += 1
        if k >= min(len(rl), j + 10): row.append(None); continue   # ride not taken as planned (skipped / rerouted)
        x = rl[k]; j = k + 1
        lb = (x['t0'] - rf) - (r['t0'] - ttf); la = (x['t1'] - rf) - (r['t1'] - ttf)
        row.append((lb - prev, la - lb, la, x['t0'], x['new'] - r['new'])); prev = la
    lastplan = max((x[3] for x in row if x), default=0)
    sw = [x for x in rl if x['t0'] > lastplan and x['kind'] == 'ride' and x['new'] > 0]
    sweep[d] = (rl[-1]['t1'] - max(x['t1'] for x in rl if x['t0'] <= lastplan + 1) if sw else 0, sum(x['new'] for x in sw), ' '.join(f"{x['route']}:{x['frm'][:12]}>{x['to'][:12]}" for x in sw))
    res[d] = (row, el, el - tt_end)
good = sorted(res, key=lambda d: res[d][1])[:len(res)//2]   # best half of days: these set 1-in-4 and median
print(f'tt elapsed to last new station {tt_end//3600}:{tt_end//60%60:02d}  days analysed {len(res)}  (good half = {len(good)} best days)')
rows = []
for i, r in enumerate(rides):
    W = []; R = []; miss = []; down_m = []; down_n = []; gm = 0; skip = 0; nomatch = 0; boards = []
    for d, (row, el, fl) in res.items():
        x = row[i]
        if x is None: nomatch += 1; continue
        w, rr, la, b, dn = x; W.append(w); R.append(rr); boards.append(b)
        if dn < 0: skip += 1
        if w > 150: miss.append(w); down_m.append(fl - la)
        else: down_n.append(fl - la)
        if d in good: gm += max(0, w) + max(0, rr)
    pos = sum(max(0, v) for v in W) + sum(max(0, v) for v in R)
    casc = (st.mean(down_m) - st.mean(down_n)) if (down_m and down_n) else 0
    rows.append(dict(i=i, key=f"{r['route']:2s} {r['frm'][:20]:20s}->{r['to'][:20]:20s} tt {hm(r['t0'])}", tot=pos/60, wait=sum(max(0, v) for v in W)/60,
        ride=sum(max(0, v) for v in R)/60, nmiss=len(miss), medmiss=(st.median(miss)/60 if miss else 0), casc=casc/60,
        impact=(sum(miss) / 60 + len(miss) * casc / 60), good=gm/60, skip=skip, nomatch=nomatch,
        board=(hm(int(st.median(boards))) if boards else '-')))
rows.sort(key=lambda z: -z['tot'])
print(f"{'#':>2} {'ride':54s} {'loss':>5s} {'wait':>5s} {'ride':>5s} {'goodH':>5s} {'miss':>4s} {'med/m':>5s} {'casc':>5s} {'impact':>6s} {'skipSt':>6s} {'nomat':>5s} {'realBoardMed':>12s}")
for z in rows[:top]:
    print(f"{z['i']:2d} {z['key']:54s} {z['tot']:5.0f} {z['wait']:5.0f} {z['ride']:5.0f} {z['good']:5.0f} {z['nmiss']:4d} {z['medmiss']:5.1f} {z['casc']:5.1f} {z['impact']:6.0f} {z['skip']:6d} {z['nomatch']:5d} {z['board']:>12s}")
print('\nend-of-route sweep (stations a planned leg missed, picked up after the plan):')
for d in sorted(res, key=lambda d: res[d][1]):
    if sweep[d][1]: print(f"  {d} sweep {sweep[d][0]/60:5.0f} min  {sweep[d][1]} st  {sweep[d][2][:150]}")
print('\nper day: elapsed | final lag vs tt (min) | lag at each 4h checkpoint')
for d in sorted(res, key=lambda d: res[d][1]):
    row, el, fl = res[d]
    print(d, f'{el//3600}:{el//60%60:02d}', f'{fl/60:5.0f}', ' '.join(f"{(row[i][2]/60 if row[i] else float('nan')):4.0f}" for i in range(0, len(rides), 6)))
