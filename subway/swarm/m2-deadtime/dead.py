# Dead-time hunter: parse plan.py timeline, list waits >3 min, walks, and zero-new rides.
import sys,re,subprocess
out=subprocess.run(['python3','/Users/arakelian/Desktop/garden/subway/plan.py',sys.argv[1]],capture_output=True,text=True).stdout
def t(s):
    d=0
    if s.startswith('+1 '): d=86400; s=s[3:]
    h,m,*r=s.split(':'); return d+int(h)*3600+int(m)*60+(int(r[0]) if r else 0)
rows=[]
for l in out.splitlines():
    m=re.match(r'^(\+1 )?(\d\d:\d\d:\d\d)-(\+1 )?(\d\d:\d\d:\d\d) (ride \S+|walk)\s+(.{30}) -> (.{30}) \+(\d+)',l)
    if m:
        a=t((m.group(1) or '')+m.group(2)); b=t((m.group(3) or '')+m.group(4))
        rows.append((a,b,m.group(5),m.group(6).strip(),m.group(7).strip(),int(m.group(8))))
items=[];prev=None;W=0;WT=0
for r in rows:
    if prev and r[0]-prev[1]>180: items.append(((r[0]-prev[1])/60,'WAIT at %s before %s'%(r[3],r[2])))
    if prev: WT+=r[0]-prev[1]
    if r[2]=='walk': W+=r[1]-r[0]; items.append(((r[1]-r[0])/60,'WALK %s -> %s'%(r[3],r[4])))
    elif r[5]==0: items.append(((r[1]-r[0])/60,'DEAD RIDE %s %s -> %s'%(r[2],r[3],r[4])))
    prev=r
fmt=lambda s:'%02d:%02d'%(s//3600%24,s//60%60)
for m,s in sorted(items,reverse=True): print('%6.1f  %s'%(m,s))
print('total walk %.0f min, total wait %.0f min'%(W/60,WT/60))
print(out.splitlines()[-2])
