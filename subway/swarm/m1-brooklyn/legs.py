# legs.py plan.json : per ride, list new stations (marking N-set ones with *)
import json,sys,pickle
name,wk,trips=pickle.load(open('/Users/arakelian/Desktop/garden/subway/.svc.pkl','rb'))
Nset=set('R01 R03 R04 R05 R06 R08 R09 R11 R13 R14 R15 R16 R17 R18 R19 R20 R21 R22 R23 R24 R25 R26 R27 R28 R29 R30 R31 R32 R33 R34 R35 R36 R39 R40 R41 N02 N03 N04 N05 N06 N07 N08 N09 N10 D43'.split())
seen=set()
f=lambda t:'%02d:%02d'%(t//3600%24,t//60%60)
for a in json.load(open(sys.argv[1]))['actions']:
    if a['Kind']!='ride': continue
    new=[s for s in a['Stops'] if s not in seen]; seen|=set(new)
    print(f(a['T0s']),f(a['T1s']),a['Route'],a['From'],'->',a['To'],len(new),':',', '.join(name[s]+('*' if s in Nset else '') for s in new))
