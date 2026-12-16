# step.py TT.out OUTDIR i [i2 ...]: per-day wait/ride growth (min) and real board time for given timetable ride indices
import sys
sys.argv, args = sys.argv[:3], sys.argv[3:]
exec(open('fr.py').read().split("good = sorted")[0])
for a in args:
    i = int(a); r = rides[i]
    print(f"== {i} {r['route']} {r['frm']} -> {r['to']} tt board {hm(r['t0'])}")
    for d in sorted(res, key=lambda d: res[d][1]):
        x = res[d][0][i]; el = res[d][1]
        print(f"  {d} el {el//3600}:{el//60%60:02d}  " + ('NOMATCH' if x is None else f"wait {x[0]/60:6.1f} ride {x[1]/60:5.1f} lag {x[2]/60:5.0f} board {hm(x[3])} dnew {x[4]}"))
