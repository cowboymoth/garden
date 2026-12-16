# per-leg lateness vs timetable: for each plan leg, find when the real-day replay finished it
# usage: legdelay.py plan.legs tt.out outdir
import sys, json, re, glob, os, csv
legs = json.load(open(sys.argv[1]))['Legs']; tt = sys.argv[2]; od = sys.argv[3]
names = {r['stop_id']: r['stop_name'] for r in csv.DictReader(open('/Users/arakelian/Desktop/garden/subway/gtfs/stops.txt'))}
def t2s(s):
    s = s.strip(); add = 0
    if s.startswith('+1'): add = 86400; s = s[2:].strip()
    h, m, x = map(int, s.split(':')); return add + h*3600 + m*60 + x
def parse(fn):
    rides = []
    for l in open(fn):
        m = re.match(r'(.{8,11}?)-(.{8,11}?) (ride|walk)\s+(\S*)\s+(.{30}) -> (.{30})', l)
        if m and m.group(3) == 'ride':
            rides.append((t2s(m.group(1)), t2s(m.group(2)), m.group(4), m.group(5).strip(), m.group(6).strip()))
    ends = []; p = 0
    for L in legs:
        nm = names.get(L['To'], L['To'])[:30].strip(); hit = None
        for j in range(p, len(rides)):
            if rides[j][4] == nm: hit = j; break
        if hit is None: ends.append(None)
        else: ends.append(rides[hit][1]); p = hit + 1
    return ends
T = parse(tt)
days = sorted(glob.glob(od + '/*.out'))
D = {os.path.basename(f)[5:10]: parse(f) for f in days}
print('%-34s %6s ' % ('leg', 'ttEnd') + ' '.join(k for k in D))
for i, L in enumerate(legs):
    row = '%-34s %6s ' % (f"{i:2d} {L['Route']:2s} {names.get(L['From'],'')[:12]}>{names.get(L['To'],'')[:14]}", '%02d:%02d' % (T[i]//3600 % 24, T[i]//60 % 60) if T[i] else '  -  ')
    for k, e in D.items():
        row += '  ---' if (e[i] is None or T[i] is None) else '%5d' % round((e[i[0]] if False else e[i] - T[i]) / 60)
    print(row)
