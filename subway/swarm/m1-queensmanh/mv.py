# mv.py base.txt lo hi : try moving each leg i in [lo,hi) to every position j in [lo,hi]; decode with plan.py; report improvements
import sys, subprocess, re, os
base=[l.rstrip() for l in open(sys.argv[1]) if l.strip() and not l.startswith('#')]
hdr, legs = base[0], base[1:]
lo, hi = int(sys.argv[2]), int(sys.argv[3])
def score(ls):
    open('/tmp/mvtmp.txt' if False else 'mvtmp.txt','w').write('\n'.join([hdr]+ls)+'\n')
    o=subprocess.run(['python3','../../plan.py','mvtmp.txt'],capture_output=True,text=True).stdout
    m=re.search(r'covered (\d+)/475.*elapsed (\d+):(\d+):(\d+)',o)
    if not m: return (0,0)
    c=int(m.group(1)); e=int(m.group(2))*3600+int(m.group(3))*60+int(m.group(4))
    return (c,-e)
b=score(legs); print('base',b,flush=True)
best=b
for i in range(lo,hi):
    for j in range(lo,hi+1):
        if j in (i,i+1): continue
        ls=legs[:]; x=ls.pop(i); ls.insert(j if j<i else j-1,x)
        s=score(ls)
        if s[0]==475 and s>=b and s!=b or s[0]==475 and s[1]>b[1]:
            print('IMPROVE',i,j,s,flush=True)
            open('mv_%d_%d.txt'%(i,j),'w').write('\n'.join([hdr]+ls)+'\n')
