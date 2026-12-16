# plan JSON (solver -out / PLANOUT) -> .legs (one leg per ride action), for seeding PLAN/RSA runs
import json, sys
d = json.load(open(sys.argv[1]))
legs = [{'Route': a['Route'], 'From': a['FromID'], 'To': a['ToID']} for a in d['actions'] if a['Kind'] == 'ride']
t0 = d['actions'][0]['T0s']
json.dump({'T0': t0, 'Legs': legs}, open(sys.argv[2], 'w'), indent=1)
print(len(legs), 'legs, T0', t0)
