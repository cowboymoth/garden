# Part A/B table: per day rigid-old / rigid-explicit / patched / switch / polish, then 1-in-4, median, best
# over the 11 val days (INCOMPLETE ranks last). Usage: python3 summ2.py swfinal
import re, glob, sys
d = sys.argv[1] if len(sys.argv) > 1 else 'swfinal'
val = [l.strip() for l in open('/Users/arakelian/Desktop/garden/subway/realday/days_cleanval.txt') if l.strip() and not l.startswith('#')]
def sec(s): 
    if s.startswith('INC'): return 10**9
    h, m, x = map(int, s.split(':')); return h*3600+m*60+x
def hms(v): return 'INCOMPLETE' if v >= 10**9 else '%d:%02d:%02d' % (v//3600, v//60%60, v%60)
pol = ['rigid', 'rigidX', 'patched', 'switch', 'polish']
names = ['rigid-old', 'rigid explicit', 'patched-old', 'switch', 'static polish']
for route in ['best_224300', 'best_243153']:
    rows = {}
    for f in glob.glob(f'{d}/*_{route}.txt'):
        for l in open(f):
            if l.startswith('DAY'):
                day = l.split()[1]
                rows[day] = {p: re.search(r'(?:^| )' + p + r' (\S+)', l).group(1) for p in pol}
                m = re.search(r'switch \S+ \(greedy (\d+) planned (\d+) alt (\d+)', l)
                rows[day]['alt'] = m.group(3) if m else '?'
    print(f'\n### {route}\n| day | ' + ' | '.join(names) + ' | alts used |\n|' + '---|' * (len(names) + 2))
    for day in val + ['2026-11-17', '2026-09-04']:
        if day in rows:
            tag = ' (fit)' if day not in val else ''
            print(f'| {day}{tag} | ' + ' | '.join(rows[day][p] for p in pol) + f' | {rows[day]["alt"]} |')
    print('\n| policy (11 val days) | 1-in-4 (25th pct) | median | best | incomplete |\n|---|---|---|---|---|')
    for p, nm in zip(pol, names):
        v = sorted(sec(rows[x][p]) for x in val if x in rows)
        print(f'| {nm} | {hms(v[len(v)//4])} | {hms(v[len(v)//2])} | {hms(v[0])} | {sum(x >= 10**9 for x in v)} |')
