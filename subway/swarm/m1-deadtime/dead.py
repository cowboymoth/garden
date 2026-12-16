# dead-time lister: for a plan json, print waits, walks, and rides with low yield
import json,sys
d=json.load(open(sys.argv[1])); A=d['actions']
prev=None; rows=[]
for i,a in enumerate(A):
    if prev is not None:
        w=a['T0s']-prev
        if w>60: rows.append((w,'wait',i,f"before {a['Kind']} {a['Route']} at {a['From']}"))
    dur=a['T1s']-a['T0s']
    if a['Kind']=='walk':
        rows.append((dur,'walk',i,f"{a['From']} -> {a['To']} {a['Meters']:.0f}m"))
    else:
        n=len(a['Stops']); new=a['New']
        rows.append((dur*(1-new/max(1,n)),'ride',i,f"{a['Route']} {a['From']} -> {a['To']} {dur//60}min new {new}/{n}"))
    prev=a['T1s']
tot=0
for r in sorted(rows,reverse=True)[:45]:
    print(f"{r[0]/60:6.1f} {r[1]:5} #{r[2]:2} {A[r[2]]['T0']} {r[3]}")
print('total wait',sum(r[0] for r in rows if r[1]=='wait')/60,'walk',sum(r[0] for r in rows if r[1]=='walk')/60)
