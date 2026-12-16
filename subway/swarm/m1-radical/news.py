import json,sys,csv
N={r['stop_id']:r['stop_name'] for r in csv.DictReader(open('/Users/arakelian/Desktop/garden/subway/gtfs/stops.txt',encoding='utf-8-sig')) if r['location_type']=='1'}
d=json.load(open(sys.argv[1])); seen=set()
for a in d['actions']:
  if a['Kind']!='ride': continue
  new=[s for s in a['Stops'] if s not in seen]; seen.update(a['Stops'])
  print(a['T0'],a['Route'],a['From'],'->',a['To'],':',', '.join(N[s] for s in new))
