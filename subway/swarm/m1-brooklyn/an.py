import json,sys
j=json.load(open(sys.argv[1])); A=j['actions']
prev=None; W=R=K=0; Rz=0
f=lambda t:'%02d:%02d'%(t//3600%24,t//60%60)
for a in A:
    if prev is not None:
        gap=a['T0s']-prev
        if gap>240: print(f"  wait {gap//60:3d}m before {a['Kind']} {a['Route']} {a['From']} at {f(a['T0s'])}")
        W+=gap
    d=a['T1s']-a['T0s']
    if a['Kind']=='ride':
        R+=d
        if a['New']==0: Rz+=d
        else: pass
    else: K+=d
    prev=a['T1s']
print('wait',W//60,'ride',R//60,'(zero-new',Rz//60,') walk',K//60)
