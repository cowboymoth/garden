# rtrip.py DAY "[ID]" HH:MM route : print full stop list of the first real trip of route departing station at/after time
import pickle,sys,csv
S='/Users/arakelian/Desktop/garden/subway'
day,q,tm,rt=sys.argv[1:5]
name={r['stop_id']:r['stop_name'] for r in csv.DictReader(open(S+'/gtfs/stops.txt',encoding='utf-8-sig')) if r['location_type']=='1'}
wk,trips=pickle.load(open(f'/private/tmp/claude-501/s/992272185261/scratchpad/rsvc_{day}.pkl','rb'))
hh,mm=map(int,tm.split(':'));t0=hh*3600+mm*60
best=None
for tid,v in trips.items():
    if wk[tid]!=rt: continue
    for s in v[:-1]:
        if s[1]==q[1:-1] and s[2]>=t0 and (best is None or s[2]<best[0]): best=(s[2],tid)
v=trips[best[1]]
print(best[1]); print(' | '.join(f"{name.get(s[1],s[1])}[{s[1]}] {s[2]//3600:02d}:{s[2]//60%60:02d}" for s in v))
