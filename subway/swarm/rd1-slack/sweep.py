# For each day's saved ms.py output: where the plan's last leg ended, how long the sweep took, and which rides gained stations in the sweep.
import sys, glob, re, os
tag=sys.argv[1]   # e.g. v3.legs
last=sys.argv[2] if len(sys.argv)>2 else 'Astoria-Ditmars Blvd'
for fn in sorted(glob.glob(f'/private/tmp/claude-501/s/992272185261/scratchpad/ms_{tag}_*.txt')):
    d=fn.split('_')[-1][:-4]; L=open(fn).read().splitlines()
    idx=[i for i,l in enumerate(L) if ('-> '+last) in l and ' ride ' in l]
    tail=L[idx[0]+1:] if idx else []
    gains=[re.sub(r'\s+',' ',l[:110]) for l in tail if re.search(r'\+[1-9]\d*\s+\d+$',l)]
    fin=[l for l in L if l.startswith('covered')]
    print(d, (L[idx[0]][:22] if idx else 'NOLAST'), '|', fin[0][:80] if fin else '')
    for g in gains: print('     ', g)
