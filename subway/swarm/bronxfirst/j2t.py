# convert a solver/verify json (actions) into a plan .txt using station IDs
import json,sys
d=json.load(open(sys.argv[1]))
rides=[a for a in d['actions'] if a['Kind']=='ride']
out=[]
for a in rides:
    if out and out[-1][3]==a['TripID'] and out[-1][2]==a['FromID']:
        out[-1][2]=a['ToID']; continue
    out.append([a['Route'],a['FromID'],a['ToID'],a['TripID']])
t0=rides[0]['T0'][:5]
print('T0',t0)
for r in out: print(f"{r[0]} | [{r[1]}] | [{r[2]}]")
