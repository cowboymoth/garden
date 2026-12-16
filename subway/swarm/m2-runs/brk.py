# brk.py plan.json : time breakdown (ride-new, ride-dead, walk, wait) + walking metres
import json,sys
d=json.load(open(sys.argv[1]))
A=d['actions'];prev=None;tot={'ridenew':0,'ridedead':0,'walk':0,'wait':0};m=0
for a in A:
    t0=a['T0s']+86400*a.get('DayOffset',0)*0;t1=a['T1s']
    if prev is not None and a['T0s']>prev: tot['wait']+=a['T0s']-prev
    dur=a['T1s']-a['T0s']
    if a['Kind']=='walk': tot['walk']+=dur; m+=a['Meters']
    elif a['New']>0: tot['ridenew']+=dur
    else: tot['ridedead']+=dur; print('dead ride',a['Route'],a['From'],'->',a['To'],a['T0'],dur//60,'min')
    prev=a['T1s']
for k,v in tot.items(): print(k, round(v/60,1),'min')
print('walk km',round(m/1000,1),'miles',round(m/1609,1))
