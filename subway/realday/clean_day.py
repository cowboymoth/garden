# Repair physically impossible stretches in a recorded day (subwaydata.nyc archive) -> realday_clean/<day>/
# The archive sometimes stamps several consecutive stops with (almost) the same time, which makes a train look
# catchable after it actually left, or faster than it can go. For each trip, every impossible segment
# (faster than ~30 m/s between stations) is widened into a window of neighbouring stops until the window's
# recorded time covers what the scheduled timetable needs for it; inside that window the time is redistributed
# in proportion to the scheduled running times. Trip start/end and all times outside the windows are kept.
import csv,sys,os,shutil,math,collections,statistics
S='/Users/arakelian/Desktop/garden/subway/'
geo={r['stop_id']:(float(r['stop_lat']),float(r['stop_lon'])) for r in csv.DictReader(open(S+'gtfs/stops.txt',encoding='utf-8-sig'))}
def dist(a,b):
    (la1,lo1),(la2,lo2)=geo.get(a[:3],(0,0)),geo.get(b[:3],(0,0)); return math.hypot((la1-la2)*111000,(lo1-lo2)*84000)
def hms(t): h,m,s=map(int,t.split(':')); return h*3600+m*60+s
def fmt(t): return f"{t//3600:02d}:{t%3600//60:02d}:{t%60:02d}"
TYP=S+'realday/typical_segments.tsv'
def typical():
    if os.path.exists(TYP): return {tuple(l.split('\t')[:2]):float(l.split('\t')[2]) for l in open(TYP)}
    by=collections.defaultdict(list); seg=collections.defaultdict(list)
    for r in csv.DictReader(open(S+'gtfs/stop_times.txt')): by[r['trip_id']].append((int(r['stop_sequence']),hms(r['arrival_time']),r['stop_id'][:3]))
    for v in by.values():
        v.sort()
        for (a,t1,x),(b,t2,y) in zip(v,v[1:]):
            if t2>t1: seg[(x,y)].append(t2-t1)
    out={k:statistics.median(v) for k,v in seg.items()}
    with open(TYP,'w') as f:
        for (a,b),v in out.items(): f.write(f"{a}\t{b}\t{v}\n")
    return out
PAT=None
def patterns():
    # every distinct stop pattern per (route, direction) in the published timetable: the true stop order
    global PAT
    if PAT is not None: return PAT
    rt={r['trip_id']:r['route_id'] for r in csv.DictReader(open(S+'gtfs/trips.txt'))}
    by=collections.defaultdict(list)
    for r in csv.DictReader(open(S+'gtfs/stop_times.txt')): by[r['trip_id']].append((int(r['stop_sequence']),r['stop_id']))
    PAT=collections.defaultdict(set)
    for t,v in by.items():
        v.sort(); PAT[(rt.get(t),v[0][1][-1])].add(tuple(x[1] for x in v))
    PAT={k:sorted(v,key=len) for k,v in PAT.items()}
    return PAT
def true_order(route,stops):
    # match on station (first 3 chars): some lines (e.g. the M) switch N/S platform labels mid-route
    ps=[x[:3] for x in stops]; ss=set(ps)
    if len(ss)<len(ps): return None
    for d in ('N','S'):
        for p in patterns().get((route,d),[]):
            q=[x[:3] for x in p]
            if ss<=set(q):
                pos={s:i for i,s in enumerate(q)}
                o=sorted(range(len(ps)),key=lambda k:pos[ps[k]])
                # the trip may run in either direction of this pattern: take whichever order is closer to the
                # recorded one (count out-of-order pairs); if the recorded order already fits, change nothing
                inv=lambda x:sum(1 for i in range(len(x)) for j in range(i+1,len(x)) if x[i]>x[j])
                r=o[::-1]
                o=o if inv(o)<=inv(r) else r
                return None if inv(o)==0 else o
    return None
def bad(x,y,dt): d=dist(x,y); return d>300 and dt<=max(10,d/30)
def main(day):
    typ=typical(); src=f'{S}realday/{day}/'; dst=f'{S}realday_clean/{day}/'; os.makedirs(dst,exist_ok=True)
    for f in os.listdir(src):
        if f!='stop_times.txt': shutil.copy(src+f,dst+f)
    rows=list(csv.DictReader(open(src+'stop_times.txt'))); by=collections.defaultdict(list)
    for i,r in enumerate(rows): by[r['trip_id']].append(i)
    nfix=0; nreord=0
    rte={r['trip_id']:r['route_id'] for r in csv.DictReader(open(src+'trips.txt'))}
    for t,idx in by.items():
        idx.sort(key=lambda i:int(rows[i]['stop_sequence']))
        o=true_order(rte.get(t),[rows[i]['stop_id'] for i in idx])
        if o is not None and o!=list(range(len(idx))):
            # put stops in true order; keep the recorded times as an increasing sequence (sorted) so the repair below
            # treats the scrambled stretch as compressed and spreads it by scheduled running times
            times=sorted(rows[i]['arrival_time'] or rows[i]['departure_time'] for i in idx)
            idx=[idx[k] for k in o]; nreord+=1
            for n,(i,tt) in enumerate(zip(idx,times)):
                rows[i]['stop_sequence']=str(n+1); rows[i]['arrival_time']=rows[i]['departure_time']=tt
        st=[rows[i]['stop_id'][:3] for i in idx]; tm=[hms(rows[i]['arrival_time'] or rows[i]['departure_time']) for i in idx]
        need=lambda k: typ.get((st[k],st[k+1])) or (dist(st[k],st[k+1])/12+30)
        k=0; changed=False
        while k<len(st)-1:
            if not bad(st[k],st[k+1],tm[k+1]-tm[k]): k+=1; continue
            i,j=k,k+1
            while (tm[j]-tm[i]) < 0.8*sum(need(m) for m in range(i,j)) and (i>0 or j<len(st)-1):
                # grow toward the side with more slack (recorded time beyond scheduled need)
                if i==0: j+=1
                elif j==len(st)-1: i-=1
                else:
                    sl=(tm[i]-tm[i-1])-need(i-1); sr=(tm[j+1]-tm[j])-need(j)
                    if sl>=sr: i-=1
                    else: j+=1
            tot=tm[j]-tm[i]; w=[need(m) for m in range(i,j)]; W=sum(w); acc=tm[i]
            for m in range(i,j-1):
                acc+=tot*w[m-i]/W; tm[m+1]=int(round(acc))
            changed=True; nfix+=1; k=j
        if changed:
            for i,tt in zip(idx,tm): rows[i]['arrival_time']=rows[i]['departure_time']=fmt(tt)
    with open(dst+'stop_times.txt','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    return nfix,nreord,len(by)
if __name__=='__main__':
    for d in sys.argv[1:]: print(d,*main(d),flush=True)
