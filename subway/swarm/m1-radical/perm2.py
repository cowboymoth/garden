import itertools, subprocess, re
L=open('pclean.txt').read().splitlines()
idx={i+1:l for i,l in enumerate(L)}
B={1:[idx[i] for i in range(2,7)],2:[idx[i] for i in range(7,15)],3:[idx[i] for i in range(15,24)],4:[idx[i] for i in range(24,33)],
   6:[idx[i] for i in range(41,51)],7:['E | [E01] | [G14]','7 | [710] | [701]','7 | [701] | [718]'],
   5:['Q | [Q01] | [D43]','Q | [D43] | [D42]','F | [D42] | [D21]','B | [D21] | [D22]','D | [D22] | [D43]','N | [D43] | [R41]','R | [R41] | [R45]','R | [R45] | [R27]','N | [R27] | [R01]']}
for p in itertools.permutations([2,3,4,6,7]):
    order=[1]+list(p)+[5]
    legs=[l for b in order for l in B[b]]
    fn='perm/q_'+''.join(map(str,order))+'.txt'
    open(fn,'w').write("T0 02:20\n"+"\n".join(legs)+"\n")
    out=subprocess.run(['python3','../../plan.py',fn],capture_output=True,text=True).stdout
    m=re.search(r'covered (\d+)/475.*elapsed (\S+)',out)
    print(m.group(1),m.group(2),fn,flush=True)
