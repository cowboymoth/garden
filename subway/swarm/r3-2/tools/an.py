# summarize waits/walks/rides from a plan.py output file
import sys,re
def t(s):
    d=0
    if s.startswith('+1 '): d=86400; s=s[3:]
    h,m,x=s.split(':'); return d+int(h)*3600+int(m)*60+int(x)
prev=None; W=R=K=0
for ln in open(sys.argv[1]):
    m=re.match(r'((?:\+1 )?\d\d:\d\d:\d\d)-((?:\+1 )?\d\d:\d\d:\d\d) (\w+)\s+(\S*)\s+(.*?)\s+->\s+(.*?)\s+\+(\d+)\s+(\d+)',ln)
    if not m: continue
    a,b=t(m[1]),t(m[2])
    if prev is not None and a>prev: W+=a-prev; w=a-prev
    else: w=0
    if m[3]=='ride': R+=b-a
    else: K+=b-a
    print(f"{ln.rstrip()[:110]}  wait {w//60:3d}m  dur {(b-a)//60:3d}m")
    prev=b
print("ride %.1fh walk %.1fh wait %.1fh"%(R/3600,K/3600,W/3600))
