# per day: number of trains (any route) serving each lower-Lex local station southbound-ish between H0 and H1
import pickle,os,sys,csv,subprocess
S='/Users/arakelian/Desktop/garden/subway'
days=[l.split()[0] for w in ('train','test') for l in open(f'{S}/realday/days_{w}.txt') if l.strip() and not l.startswith('#')]
sts=sys.argv[1].split(','); h0=float(sys.argv[2])*3600; h1=float(sys.argv[3])*3600
for day in days:
    P=f'/private/tmp/claude-501/s/992272185261/scratchpad/rsvc_{day}.pkl'
    if not os.path.exists(P): subprocess.run(['python3','rsvc.py',day,'[601]','00:00','1'],capture_output=True)
    wk,trips=pickle.load(open(P,'rb'))
    cnt={s:0 for s in sts}
    for tid,v in trips.items():
        for _,s,t in v:
            if s in cnt and h0<=t<h1: cnt[s]+=1
    print(day, ' '.join(f"{s}:{cnt[s]}" for s in sts))
