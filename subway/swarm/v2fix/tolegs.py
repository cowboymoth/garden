# tolegs.py polished.json out.txt : convert solver actions to a plan.txt (merge same-trip rides)
import json,sys
d=json.load(open(sys.argv[1])); legs=[]
for x in d['actions']:
    if x['Kind']!='ride': continue
    if legs and legs[-1][3]==x['TripID']: legs[-1][2]=x['ToID']; continue
    legs.append([x['Route'],x['FromID'],x['ToID'],x['TripID'],x['T0s']])
t0=legs[0][4]-120
with open(sys.argv[2],'w') as f:
    f.write("T0 %02d:%02d\n"%(t0//3600,t0//60%60))
    for r,a,b,_,_ in legs: f.write(f"{r} | [{a}] | [{b}]\n")
