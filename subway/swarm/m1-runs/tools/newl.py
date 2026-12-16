# newl.py plan.json [startidx] -> per ride list of new station names
import json, sys, pickle
name, wk, trips = pickle.load(open("/Users/arakelian/Desktop/garden/subway/.svc.pkl", "rb"))
d = json.load(open(sys.argv[1])); seen = set(); k=0
st = int(sys.argv[2]) if len(sys.argv)>2 else 0
for a in d['actions']:
    if a['Kind'] != 'ride': continue
    t = trips[a['TripID']]; stops = [s for _, s, tt in t]
    seg = stops[a['BoardSeq']:a['AlightSeq']+1]
    nw = [s for s in seg if s not in seen]; seen.update(seg)
    if k>=st: print(k, a['T0'], a['Route'], a['From'][:16], '->', a['To'][:16], ':', ', '.join(f"{name.get(s,s)[:14]}[{s}]" for s in nw))
    k+=1
