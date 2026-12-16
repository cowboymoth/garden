import itertools, subprocess, re, sys
L=open('pclean.txt').read().splitlines()
idx={int(k):v for k,v in [(i+1,l) for i,l in enumerate(L)]}
B={1:range(2,7),2:range(7,15),3:range(15,24),4:range(24,33),5:range(33,41),6:range(41,51),7:range(51,55)}
res=[]
for p in itertools.permutations([2,3,4,5,6]):
    order=[1]+list(p)+[7]
    legs=[idx[i] for b in order for i in B[b]]
    fn='perm/p_'+''.join(map(str,order))+'.txt'
    open(fn,'w').write("T0 02:20\n"+"\n".join(legs)+"\n")
    out=subprocess.run(['python3','../../plan.py',fn],capture_output=True,text=True).stdout
    m=re.search(r'covered (\d+)/475.*elapsed (\S+)',out)
    res.append((m.group(1),m.group(2),fn)); print(m.group(1),m.group(2),fn,flush=True)
