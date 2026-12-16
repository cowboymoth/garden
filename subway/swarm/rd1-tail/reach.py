# reach.py plan.json [slack_h]: for each ride in the timetable decode, window [T0-0.5h, T0+slack]: fraction of ROUTE trips through From and the stop
# just before To (in order) that also reach To. Low ratio = fragile To (the realtime data/short turns drop it). Aggregated over train days.
import pickle,json,sys
S='/Users/arakelian/Desktop/garden/subway'
days=[l.split()[0] for l in open(f'{S}/realday/days_train.txt') if l.strip() and not l.startswith('#')]
D={d:pickle.load(open(f'/private/tmp/claude-501/s/992272185261/scratchpad/rsvc_{d}.pkl','rb')) for d in days}
P=json.load(open(sys.argv[1])); sl=float(sys.argv[2]) if len(sys.argv)>2 else 4
for a in P['actions']:
    if a['Kind']!='ride': continue
    st=a['Stops']; f,pre,to=st[0],st[-2],st[-1]; t0=a['T0s']+a['DayOffset']*86400
    good=cand=0
    for d in days:
        wk,trips=D[d]
        for tid,v in trips.items():
            if wk[tid]!=a['Route']: continue
            ss=[x[1] for x in v]
            if f not in ss: continue
            i=ss.index(f)
            if not (t0-1800<=v[i][2]<t0+sl*3600): continue
            if pre in ss[i:]:
                cand+=1
                if to in ss[ss.index(pre,i):]: good+=1
    r=good/cand if cand else 0
    print(f"{'!!' if r<0.85 else '  '} {r:4.2f} ({good}/{cand}) {a['T0']} {a['Route']:2s} {a['From'][:22]:22s} -> {a['To'][:22]}")
