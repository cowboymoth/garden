# For each station: how many trips END there (last recorded stop) vs START there, per real day.
# A low end/start ratio at a terminal means the feed often drops the terminal arrival.
import csv, sys, collections
R='/Users/arakelian/Desktop/garden/subway/realday/'
days=sys.argv[1:]
names={r['stop_id']:r['stop_name'] for r in csv.DictReader(open(R+days[0]+'/stops.txt'))}
E=collections.Counter(); S=collections.Counter()
for d in days:
    last={}; first={}
    for r in csv.DictReader(open(R+d+'/stop_times.txt')):
        t=r['trip_id']; sq=int(r['stop_sequence']); st=r['stop_id'][:-1] if r['stop_id'][-1] in 'NS' else r['stop_id']
        if t not in first or sq<first[t][0]: first[t]=(sq,st)
        if t not in last or sq>last[t][0]: last[t]=(sq,st)
    for t in last: E[last[t][1]]+=1; S[first[t][1]]+=1
for st in sorted(set(E)|set(S), key=lambda s:-S[s]):
    if S[st]>=20*len(days)/len(days) and S[st]>10:
        print(f"{st:5s} {names.get(st,'?')[:30]:30s} starts {S[st]:5d} ends {E[st]:5d} ratio {E[st]/max(1,S[st]):.2f}")
