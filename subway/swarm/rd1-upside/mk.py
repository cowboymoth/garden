# mk.py base.txt out.txt "old block lines (\n sep)" "new block"  -- replace a block of legs
import sys
b=open(sys.argv[1]).read(); old=sys.argv[3].replace('\\n','\n'); new=sys.argv[4].replace('\\n','\n')
assert old in b, 'block not found'
open(sys.argv[2],'w').write(b.replace(old,new,1))
