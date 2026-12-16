# evaluate plan variants: python3 ev.py base.txt  (reads variants from stdin as python list of (label, lines))
import subprocess,re,sys,json,os
D='/Users/arakelian/Desktop/garden/subway/swarm/m1-deadtime/tmp/'
def run(lines,tag='v'):
    f=D+tag+'.txt'; open(f,'w').write('\n'.join(lines)+'\n')
    out=subprocess.run(['python3','/Users/arakelian/Desktop/garden/subway/plan.py',f],capture_output=True,text=True).stdout
    m=re.search(r'covered (\d+)/475.*elapsed (\d+):(\d+):(\d+)',out)
    if not m: return None,None,out
    cov=int(m.group(1)); 
    try: tot=json.load(open(D+tag+'.json'))['total_seconds']
    except Exception: tot=None
    miss=out.split('MISSING:')[-1].strip()
    return cov,tot,miss
def fmt(t): return '%d:%02d:%02d'%(t//3600,t//60%60,t%60) if t else '-'
if __name__=='__main__':
    L=[l for l in open(sys.argv[1]).read().splitlines() if l.strip() and not l.startswith('#')]
    L=[l.split('#')[0].rstrip() for l in L]
    mode=sys.argv[2]
    if mode=='del':
        for i in range(1,len(L)):
            c,t,m=run(L[:i]+L[i+1:])
            print(i,L[i],c,fmt(t),m[:80] if c and c<475 else '',flush=True)
    if mode=='swap':
        for i in range(1,len(L)-1):
            V=L[:]; V[i],V[i+1]=V[i+1],V[i]
            c,t,m=run(V)
            print(i,L[i],'<->',L[i+1],c,fmt(t),m[:80] if c and c<475 else '',flush=True)
