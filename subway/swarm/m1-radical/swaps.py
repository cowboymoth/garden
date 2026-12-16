import subprocess, re, sys
src=sys.argv[1]
L=open(src).read().splitlines()
hdr=[l for l in L if l.startswith('T0')][0]
legs=[l for l in L if '|' in l]
def ev(lg,tag):
    fn=f'ls/{tag}.txt'; open(fn,'w').write(hdr+"\n"+"\n".join(lg)+"\n")
    out=subprocess.run(['python3','../../plan.py',fn],capture_output=True,text=True).stdout
    m=re.search(r'covered (\d+)/475.*elapsed (\d+):(\d+):(\d+)',out)
    return int(m.group(1)), int(m.group(2))*3600+int(m.group(3))*60+int(m.group(4))
base=ev(legs,'base'); print('base',base,flush=True)
for i in range(len(legs)-1):
    lg=legs[:]; lg[i],lg[i+1]=lg[i+1],lg[i]
    r=ev(lg,f'sw{i}')
    if r[0]==475 and r[1]<base[1]: print('IMPROVE swap',i,r,legs[i],'<->',legs[i+1],flush=True)
    elif r[0]==475 and r[1]==base[1]: print('equal swap',i,flush=True)
print('done')
