# find.py STOP1 STOP2 ... : list trips that serve all given stop ids in order, with times at first
import sys, pickle
name, wk, trips = pickle.load(open("/Users/arakelian/Desktop/garden/subway/.svc.pkl","rb"))
need=sys.argv[1:]
for tid,v in trips.items():
    ids=[s for _,s,_ in v]
    pos=[ids.index(n) if n in ids else -1 for n in need]
    if all(p>=0 for p in pos) and pos==sorted(pos):
        t=v[pos[0]][2]; t2=v[pos[-1]][2]
        print(f"{t//3600:02d}:{t//60%60:02d}->{t2//3600:02d}:{t2//60%60:02d} {wk[tid][0]} {wk[tid][1]} {name[v[0][1]]} nstops={len(v)}")
