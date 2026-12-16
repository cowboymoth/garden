# compare two plan jsons: for each ride in B, show time shift vs the same (route,from,to) ride in A
import json,sys
A=json.load(open(sys.argv[1]))['actions'];B=json.load(open(sys.argv[2]))['actions']
ia={}
for a in A:
    if a['Kind']=='ride': ia.setdefault((a['Route'],a['FromID']),a)
for b in B:
    if b['Kind']!='ride': continue
    a=ia.get((b['Route'],b['FromID']))
    s=f"{(b['T0s']-a['T0s'])/60:+6.1f}" if a else '   new'
    print(s,b['T0'],b['Route'],b['From'],'->',b['To'],'+%d'%b['New'])
