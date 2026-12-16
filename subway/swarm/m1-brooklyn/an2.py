import json,sys
j=json.load(open(sys.argv[1])); frm=sys.argv[2] if len(sys.argv)>2 else '00:00'
f=lambda t:'%s%02d:%02d:%02d'%('+' if t>=86400 else ' ',t//3600%24,t//60%60,t%60)
h,m=map(int,frm.split(':')); T=h*3600+m*60
for a in j['actions']:
    if a['T1s']<T: continue
    print(f(a['T0s']),f(a['T1s']),a['Kind'][:4],a['Route'] or '',a['From'][:26],'->',a['To'][:26],'+%d'%a['New'])
