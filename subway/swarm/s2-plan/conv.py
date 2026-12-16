# conv.py solver_out.json out.legs -- turn a solver output plan (list of rides/runs) into a .legs file.
# Each ride becomes one leg (route, board station, alight station). T0 = time of the first action - 60 s.
import sys, json
d = json.load(open(sys.argv[1]))
acts = d['actions']
legs = [{'Route': a['Route'], 'From': a['FromID'], 'To': a['ToID']} for a in acts if a['Kind'] == 'ride']
t0 = acts[0]['T0s'] - 60
json.dump({'T0': t0, 'Legs': legs}, open(sys.argv[2], 'w'))
print(len(legs), 'legs, T0', t0 // 3600, t0 // 60 % 60)
