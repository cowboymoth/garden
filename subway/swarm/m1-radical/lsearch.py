import subprocess, re, sys
def hms(s):
    off=0
    if s.startswith('+1 '): off=86400; s=s[3:]
    h,m,x=map(int,s.split(':')); return off+h*3600+m*60+x
def run(hdr,lg,tag):
    fn=f'ls/{tag}.txt'; open(fn,'w').write(hdr+"\n"+"\n".join(lg)+"\n")
    return subprocess.run(['python3','../../plan.py',fn],capture_output=True,text=True).stdout
def ev(hdr,lg,tag,Ks=(244,308,381,406,441)):
    out=run(hdr,lg,tag)
    m=re.search(r'covered (\d+)/475.*elapsed (\d+):(\d+):(\d+)',out)
    cov=int(m.group(1)); el=int(m.group(2))*3600+int(m.group(3))*60+int(m.group(4))
    ts={}
    for line in out.splitlines():
        mm=re.match(r'(\+1 )?(\d\d:\d\d:\d\d)-(\+1 )?(\d\d:\d\d:\d\d) .* \+(\d+)\s+(\d+)$',line)
        if mm:
            c=int(mm.group(6)); t=hms((mm.group(3) or '')+mm.group(4))
            for K in Ks:
                if c>=K and K not in ts: ts[K]=t
    f=lambda t:'%02d:%02d'%(t//3600%24,t//60%60) if t else '--'
    return cov,el,[f(ts.get(K)) for K in Ks]
def load(fn):
    L=open(fn).read().splitlines(); return L[0],[l for l in L if '|' in l]
