# sens.py plan.txt k0 k1 X1,X2,..  : for legs k0..k1, start at leg k with T0 = its board time - X, print end time
import json,subprocess,sys
f=sys.argv[1]; base=f[:-4]
d=json.load(open(base+'.json'))
L=open(f).read().splitlines()
lines=[l.split('#')[0].strip() for l in L[1:] if l.split('#')[0].strip()]
rides=[a for a in d['actions'] if a['Kind']=='ride']
def tosec(s):
    p=s.replace('+1 ','').split(':'); return int(p[0])*3600+int(p[1])*60+int(p[2])+(86400 if '+1' in s else 0)
def fmt(x): x%=86400; return f"{x//3600:02d}:{x%3600//60:02d}"
# map each line to first ride whose From matches line's From station id via 'FromID' if present
import pickle
name, wk, trips = pickle.load(open("/Users/arakelian/Desktop/garden/subway/.svc.pkl", "rb"))
ri=0; mp={}
for k,l in enumerate(lines):
    fr=l.split('|')[1].strip().strip('[]')
    to=l.split('|')[2].strip().strip('[]')
    # find ride at or after ri whose alight stop == to
    for j in range(ri,len(rides)):
        t=trips[rides[j]['TripID']]; st=t[rides[j]['AlightSeq']][1]
        if st==to: mp[k]=j; ri=j+1; break
k0,k1=int(sys.argv[2]),int(sys.argv[3]); Xs=[float(x) for x in sys.argv[4].split(',')]
prev=0
for k in range(k0,k1+1):
    # T0 = time we become free at start = board time of the first ride after previous leg
    j0 = mp[k-1]+1 if k-1 in mp else None
    if k not in mp or j0 is None: print(k,'skip?',lines[k]); continue
    t=tosec(rides[j0]['T0']); out=[]
    for X in Xs:
        open('tt.txt','w').write(f"T0 {fmt(t-int(X*60))}\n"+"\n".join(lines[k:])+"\n")
        r=subprocess.run(['python3','../../plan.py','tt.txt'],capture_output=True,text=True).stdout
        c=[x for x in r.splitlines() if x.startswith('covered')][0]
        out.append(c.split('now ')[1].split(',')[0])
    print(k,rides[j0]['T0'],lines[k],out,flush=True)
