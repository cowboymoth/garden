# split.py plan.txt K out.txt [term]: split every ride leg into chunks of <=K stops (using timetable decode),
# so the real-day replay can board any trip fragment. term=1 also splits off the last stop of each leg.
import json, sys, subprocess, re
S='/Users/arakelian/Desktop/garden/subway'
src, K, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
term = len(sys.argv) > 4 and sys.argv[4] == '1'
subprocess.run(['python3', S+'/plan.py', src], capture_output=True)
legs = json.load(open(src[:-4]+'.legs')); acts = [a for a in json.load(open(src[:-4]+'.json'))['actions'] if a['Kind']=='ride']
t0 = legs['T0']; lines = [f'T0 {t0//3600:02d}:{t0//60%60:02d}']
ai = 0
for L in legs['Legs']:
    # find the ride action executing this leg
    j = next((k for k in range(ai, len(acts)) if acts[k]['FromID']==L['From'] and acts[k]['ToID']==L['To']), None)
    if j is None:
        lines.append(f"{L['Route']} | [{L['From']}] | [{L['To']}]"); continue
    ai = j+1; st = acts[j]['Stops']
    cuts = list(range(0, len(st)-1, K)) + [len(st)-1]
    if term and len(st) > 2 and (len(st)-2) not in cuts: cuts.insert(-1, len(st)-2)
    cuts = sorted(set(cuts))
    for a, b in zip(cuts, cuts[1:]):
        lines.append(f"{L['Route']} | [{st[a]}] | [{st[b]}]")
open(out, 'w').write('\n'.join(lines)+'\n')
