# Summarise DAY lines from a liveBatch output: per-day table + 25th pct / median / best per policy.
# usage: python3 summ.py val2_best_224300.txt
import re, sys
def sec(s):
    if s == 'INCOMPLETE': return None
    h, m, x = map(int, s.split(':')); return h*3600+m*60+x
def f(t): return 'INCOMPLETE' if t is None else f'{t//3600}:{t//60%60:02d}:{t%60:02d}'
def d(a, b):
    if a is None or b is None: return '  n/a'
    x = b-a; return ('+' if x > 0 else '-' if x < 0 else ' ') + f'{abs(x)//60}m'
rows = []
for L in open(sys.argv[1]):
    m = re.match(r'DAY (\S+) rigid (\S+) \| proactive (\S+) \(replans (\d+) adopt (\d+) alight (\d+).*?\| reactive (\S+) \(replans (\d+) adopt (\d+)', L)
    if m: rows.append(m.groups())
print('| day | rigid | proactive | Δ | adopt/replans | reactive | Δ | adopt/replans |\n|---|---|---|---|---|---|---|---|')
cols = {'rigid': [], 'proactive': [], 'reactive': []}
for day, r, p, pr, pa, pal, q, qr, qa in rows:
    R, P, Q = sec(r), sec(p), sec(q)
    cols['rigid'].append(R); cols['proactive'].append(P); cols['reactive'].append(Q)
    print(f'| {day} | {f(R)} | {f(P)} | {d(R,P)} | {pa}/{pr} | {f(Q)} | {d(R,Q)} | {qa}/{qr} |')
print('\n| policy | 25th pct (1-in-4) | median | best | worst complete | incomplete |\n|---|---|---|---|---|---|')
for k, v in cols.items():
    ok = sorted(x for x in v if x is not None); n = len(v)
    full = ok + [10**9]*(n-len(ok))  # incomplete = worst
    q = lambda p: full[min(n-1, int(p*(n-1)+0.5))]
    print(f'| {k} | {f(q(0.25)) if q(0.25)<10**9 else "INC"} | {f(q(0.5)) if q(0.5)<10**9 else "INC"} | {f(ok[0])} | {f(ok[-1])} | {n-len(ok)} |')
