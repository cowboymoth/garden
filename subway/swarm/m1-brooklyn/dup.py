import json,sys,pickle
name,wk,trips=pickle.load(open('/Users/arakelian/Desktop/garden/subway/.svc.pkl','rb'))
j=json.load(open(sys.argv[1])); seen=set(); tot=0
for a in j['actions']:
    if a['Kind']!='ride': continue
    st=a['Stops']; dur=a['T1s']-a['T0s']; n=len(st)-1
    old=[s for s in st[1:] if s in seen]
    seen|=set(st)
    if old and n:
        t=dur*len(old)/n; tot+=t
        if t>240: print('%5.1f min dup'%(t/60), a['Route'],a['From'],'->',a['To'],len(old),'of',n)
print('total dup ride min',tot/60)
