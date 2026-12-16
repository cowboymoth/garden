import json,sys
d=json.load(open(sys.argv[1]));prev=None
for a in d['actions']:
    w=(a['T0s']-prev)/60 if prev else 0
    print(f"{'wait %4.1f'%w if w>0.4 else '         '} {a['T0'][:5]}-{a['T1'][:5]} {a['Kind'][:4]} {a['Route']:3} {a['From'][:24]:24} -> {a['To'][:24]:24} +{a.get('New',0)}")
    prev=a['T1s']
