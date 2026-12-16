# arrs.py STATION H0 H1 : per day, list times (HH:MM) of trains stopping at STATION in window, with route
import pickle,os,sys,subprocess
S='/Users/arakelian/Desktop/garden/subway'
days=[l.split()[0] for w in ('train','test') for l in open(f'{S}/realday/days_{w}.txt') if l.strip() and not l.startswith('#')]
st=sys.argv[1]; h0=float(sys.argv[2])*3600; h1=float(sys.argv[3])*3600
for day in days:
    P=f'/private/tmp/claude-501/s/992272185261/scratchpad/rsvc_{day}.pkl'
    if not os.path.exists(P): subprocess.run(['python3','rsvc.py',day,'[601]','00:00','1'],capture_output=True)
    wk,trips=pickle.load(open(P,'rb'))
    ts=sorted((t,wk[tid]) for tid,v in trips.items() for _,s,t in v if s==st and h0<=t<h1)
    print(day[5:], ' '.join(f"{t//3600:02d}:{t//60%60:02d}{r}" for t,r in ts))
