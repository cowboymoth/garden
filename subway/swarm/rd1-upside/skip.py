# skip.py ROUTE FROM_STOP(with dir) HH:MM HH:MM STOP1,STOP2.. : per train day, list departures of ROUTE at FROM in window and which of the stops each serves
import csv, sys
R='/Users/arakelian/Desktop/garden/subway/realday'
rt_,frm,a,b,chk=sys.argv[1:6]; chk=chk.split(',')
days=[l.split()[0] for l in open(f'{R}/days_{sys.argv[6] if len(sys.argv)>6 else "train"}.txt') if l.strip() and not l.startswith('#')]
tm=lambda s:int(s[:2])*3600+int(s[3:5])*60
A,B=tm(a),tm(b)
for d in days:
    rt={r['trip_id']:r['route_id'] for r in csv.DictReader(open(f'{R}/{d}/trips.txt'))}
    tr={}
    for r in csv.DictReader(open(f'{R}/{d}/stop_times.txt')):
        if rt[r['trip_id']]==rt_: tr.setdefault(r['trip_id'],[]).append((int(r['stop_sequence']),r['stop_id'],r['departure_time']))
    out=[]
    for t,v in tr.items():
        v.sort(); ids=[x[1] for x in v]
        if frm in ids:
            i=ids.index(frm); h,m,s=map(int,v[i][2].split(':')); T=h*3600+m*60+s
            if A<=T<B: out.append((T,v[i][2][:5]+':'+''.join('x' if c in ids[i:] else '.' for c in chk)))
    print(d,' '.join(o for _,o in sorted(out)))
