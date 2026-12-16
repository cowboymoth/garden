# for each day: N departures from Ditmars 22:30-02:00, flags: L=28St local, M=Montague(Court St), S=Sea Beach(8 Av N02), C=reaches Coney
import csv,sys,pickle,os,subprocess
S='/Users/arakelian/Desktop/garden/subway'
days=[l.split()[0] for f in ('train','test') for l in open(f'{S}/realday/days_{f}.txt') if l.strip() and not l.startswith('#')]
for d in days:
    P=f'/private/tmp/claude-501/s/992272185261/scratchpad/rsvc_{d}.pkl'
    if not os.path.exists(P): subprocess.run(['python3','rsvc.py',d,'[R01]','23:00','1'],capture_output=True)
    wk,trips=pickle.load(open(P,'rb'))
    out=[]
    for tid,v in trips.items():
        if wk[tid]!='N': continue
        st=[s for _,s,_ in v]
        if 'R01' in st[:-1]:
            t=v[st.index('R01')][2]
            if 22.4*3600<=t<=26*3600:
                f=('L' if 'R18' in st else '.')+('M' if 'R28' in st else '.')+('S' if 'N02' in st else '.')+('C' if 'D43' in st else '.')
                out.append((t,f))
    print(d,' '.join('%02d:%02d%s'%(t//3600,t//60%60,f) for t,f in sorted(out)))
