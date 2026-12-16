import re,sys
def t(l):
    m=re.match(r'(\+1 )?(\d\d):(\d\d):(\d\d)',l)
    if not m: return None
    return (24*3600 if m.group(1) else 0)+int(m.group(2))*3600+int(m.group(3))*60+int(m.group(4))
def legs(f):
    out={}
    for l in open(f):
        if t(l) is None or ' ride ' not in l: continue
        key=l[l.index('ride'):l.index('ride')+70]
        out.setdefault(key,t(l))
    return out
a=legs(sys.argv[1]); b=legs(sys.argv[2])
for k,v in b.items():
    print('%+5s'%(str((v-a[k])//60) if k in a else 'new'), k[:66])
