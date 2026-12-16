# Summarise final/*.txt: per route, per day rigid / rigidX / resolve, then 1-in-4 (25th pct), median, best
# over the 11 val days (INCOMPLETE ranks last). Nov 17 and Sep 4 are listed separately (they are fit days).
import sys, re, glob, os
d = sys.argv[1] if len(sys.argv) > 1 else 'final'
val = [l.strip() for l in open('/Users/arakelian/Desktop/garden/subway/realday/days_cleanval.txt') if l.strip() and not l.startswith('#')]
def sec(s):
    if s.startswith('INC'): return 10**9
    h, m, x = map(int, s.split(':')); return h*3600 + m*60 + x
def hms(v): return 'INCOMPLETE' if v >= 10**9 else '%d:%02d:%02d' % (v//3600, v//60%60, v%60)
for route in ['best_224300', 'best_243153', 'best_real_242449']:
    rows = {}
    for f in glob.glob(f'{d}/{route}_*.txt'):
        for l in open(f):
            m = re.match(r'DAY (\S+) rigid (\S+) \| rigidX (\S+)(?: \[[^\]]*\])? \| resolve (\S+) \(checks (\d+) solves (\d+) adopt (\d+) alight (\d+), (\d+)s, leak (\d+)\)', l)
            if m: rows[m.group(1)] = m.groups()[1:]
    if not rows: continue
    print(f'\n### {route}\n| day | rigid (old exec) | rigid explicit | resolve | Δ vs rigid | solves/adopt/alight | secs | leak |\n|---|---|---|---|---|---|---|---|')
    for day in val + ['2026-11-17', '2026-09-04']:
        if day not in rows: print(f'| {day} | (not run) |||||||'); continue
        r, x, s, ch, so, ad, al, t, lk = rows[day]
        dl = '' if max(sec(r), sec(s)) >= 10**9 else '%+dm' % round((sec(s)-sec(r))/60)
        tag = ' (fit day)' if day not in val else ''
        print(f'| {day}{tag} | {r} | {x} | {s} | {dl} | {so}/{ad}/{al} | {t} | {lk} |')
    print('\n| policy (11 val days) | 1-in-4 (25th pct) | median | best | incomplete |\n|---|---|---|---|---|')
    for i, name in enumerate(['rigid (old exec)', 'rigid explicit', 'resolve']):
        v = sorted(sec(rows[day][i]) for day in val if day in rows)
        if not v: continue
        print(f'| {name} | {hms(v[len(v)//4])} | {hms(v[len(v)//2])} | {hms(v[0])} | {sum(x >= 10**9 for x in v)} |')
