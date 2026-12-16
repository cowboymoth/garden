# late.py plan.json HH:MM  -> stations first covered after HH:MM (day offset aware), excluding late-N + West End stations
import json,sys,pickle
name,wk,trips=pickle.load(open('/Users/arakelian/Desktop/garden/subway/.svc.pkl','rb'))
j=json.load(open(sys.argv[1])); hh,mm=map(int,sys.argv[2].split(':')); T=hh*3600+mm*60
Nset=set('R01 R03 R04 R05 R06 R08 R09 R11 R13 R14 R15 R16 R17 R18 R19 R20 R21 R22 R23 R24 R25 R26 R27 R28 R29 R30 R31 R32 R33 R34 R35 R36 R39 R40 R41 N02 N03 N04 N05 N06 N07 N08 N09 N10 D43'.split())
WE=set('B23 B22 B21 B20 B19 B18 B17 B16 B15 B14 B13 B12'.split())
seen={}
for a in j['actions']:
    if a['Kind']!='ride': continue
    for s in a['Stops']:
        if s not in seen: seen[s]=(a['T0s'],a['Route'],a['From'])
late=[(t,s,r,f) for s,(t,r,f) in seen.items() if t>=T and s not in Nset|WE]
late.sort()
for t,s,r,f in late: print('%02d:%02d'%(t//3600%24,t//60%60), r, f, '->', name[s], s)
print(len(late),'late non-N stations')
