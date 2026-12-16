# mk.py base.txt out.txt "old1;old2" "new1;new2"  : replace a consecutive block of legs
import sys
L=[l for l in open(sys.argv[1]).read().splitlines() if l.strip() and not l.startswith('#')]
L=[l.split('#')[0].rstrip() for l in L]
old=sys.argv[3].split(';'); new=[x for x in sys.argv[4].split(';') if x]
for i in range(len(L)):
    if L[i:i+len(old)]==old: L=L[:i]+new+L[i+len(old):]; break
else: sys.exit('block not found: %s'%old)
open(sys.argv[2],'w').write('\n'.join(L)+'\n')
