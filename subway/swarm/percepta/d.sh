#!/bin/bash
# decode plan, print timeline and compact missing list
python3 /Users/arakelian/Desktop/garden/subway/plan.py "$@" | python3 -c "
import sys,re
for l in sys.stdin:
    if l.startswith('MISSING'):
        items=re.findall(r'(.+?)\[(\w+)\]', l[8:])
        print('MISSING(%d):'%len(items), ', '.join(n.strip()+'['+i+']' for n,i in items))
    else: print(l,end='')
"
