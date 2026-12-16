# matrix.py: per-day loss (min) for chosen step indices; also real boarding clock time
import sys, os
sys.argv = sys.argv  # TT DIR PREFIX idx,idx,...
from frag import parse, fmt
tt = parse(sys.argv[1]); D = sys.argv[2]; pre = sys.argv[3]; idx = [int(x) for x in sys.argv[4].split(',')]
which = os.environ.get('WHICH', 'train')
days = [l.split()[0] for l in open(f'/Users/arakelian/Desktop/garden/subway/realday/days_{which}.txt') if l.strip() and not l.startswith('#')]
rides = [r for r in tt if r['kind'] == 'ride']
print('day       ' + ' '.join(f"{i:>11d}" for i in idx) + '   (loss min / real board time)')
for day in days:
    rl = parse(f'{D}/{pre}.{day}.out'); j = 0; prev = 0; cells = {}
    for i, r in enumerate(rides):
        k = j
        while k < len(rl) and not (rl[k]['kind'] == 'ride' and rl[k]['frm'] == r['frm'] and rl[k]['to'] == r['to']): k += 1
        if k >= len(rl): continue
        x = rl[k]; j = k + 1
        la = x['t1'] - r['t1']; cells[i] = (la - prev, x['t0']); prev = la
    print(day, ' '.join((f"{cells[i][0]/60:4.0f}/{fmt(cells[i][1])[-5:]}" if i in cells else '          -') .rjust(11) for i in idx))
print('tt        ' + ' '.join(fmt(rides[i]['t0'])[-5:].rjust(11) for i in idx))
