# ana.py plan.txt : decode and summarize ride/walk/wait/deadhead time
import subprocess, sys, re
out = subprocess.run(["python3","/Users/arakelian/Desktop/garden/subway/plan.py",sys.argv[1]],capture_output=True,text=True).stdout
def t(s):
    s=s.replace("+1 ","")
    h,m,x=map(int,s.split(":")); return h*3600+m*60+x
rows=[]
for l in out.splitlines():
    m=re.match(r"(\+1 )?(\d\d:\d\d:\d\d)-(\+1 )?(\d\d:\d\d:\d\d) (ride|walk)\s+(\S*)\s+(.*?)\s+->\s+(.*?)\s+\+(\d+)\s+(\d+)",l)
    if m:
        a=t(m.group(2))+(86400 if m.group(1) else 0); b=t(m.group(4))+(86400 if m.group(3) else 0)
        rows.append((a,b,m.group(5),m.group(6),int(m.group(9))))
ride=walk=wait=dead=0; prev=None
for a,b,k,r,n in rows:
    if prev is not None and a>prev: wait+=a-prev
    if k=="walk": walk+=b-a
    else:
        ride+=b-a
        if n==0: dead+=b-a
    prev=b
f=lambda s:f"{s//3600}:{s//60%60:02d}"
print("ride",f(ride),"(deadhead rides",f(dead),") walk",f(walk),"wait",f(wait),"total",f(rows[-1][1]-rows[0][0]))
print([l for l in out.splitlines() if l.startswith("covered")][0])
