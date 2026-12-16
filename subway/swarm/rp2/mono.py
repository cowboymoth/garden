# Monotonicity check over MONO lines: a run that starts no later AND has a change time no longer
# must not finish later by more than TOL seconds (absolute finish clock). Incomplete = never finishes.
import sys, re, collections
TOL = 180
res = collections.defaultdict(dict)  # (day,cfg) -> {(chg,shift): fin}
for f in sys.argv[1:]:
    for l in open(f):
        m = re.match(r'MONO (\S+) (\S+) chg=(\d+) shift=(-?\d+) fin=(-?\d+)', l)
        if m:
            d, c, ch, sh, fin = m.groups()
            fin = int(fin); fin = 10**9 if fin < 0 else fin
            res[(f.split('mono_')[-1][:-4], d, c)][(int(ch), int(sh))] = fin
def hms(s): return 'INC' if s >= 10**9 else '%d:%02d:%02d' % (s//3600, s//60%60, s%60)
tot = collections.Counter(); pairs = collections.Counter(); worst = collections.defaultdict(int)
for (r, d, c), v in sorted(res.items()):
    ks = list(v)
    for a in ks:
        for b in ks:
            if a != b and a[0] <= b[0] and a[1] <= b[1]:
                pairs[c] += 1
                if v[a] > v[b] + TOL:
                    tot[c] += 1
                    worst[c] = max(worst[c], min(v[a]-v[b], 99*3600))
                    print('VIOL %-22s %s %s chg/shift %s -> %s finishes %s later (%s vs %s)' % (r, d, c, a, b, hms(min(v[a]-v[b],99*3600)), hms(v[a]), hms(v[b])))
for c in pairs:
    print('%s: %d violations of %d ordered pairs, worst +%s' % (c, tot[c], pairs[c], hms(worst[c])))
