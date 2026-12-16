# print, per ride, which stations were NEW (first visits), from a plan.json
import json,sys,csv
S='/Users/arakelian/Desktop/garden/subway'
name={r['stop_id']:r['stop_name'] for r in csv.DictReader(open(S+'/gtfs/stops.txt',encoding='utf-8-sig')) if r['location_type']=='1'}
d=json.load(open(sys.argv[1])); seen=set(); after=sys.argv[2] if len(sys.argv)>2 else '00:00'
for a in d['actions']:
    if a['Kind']!='ride': continue
    new=[s for s in a['Stops'] if s not in seen]; seen|=set(a['Stops'])
    tt=('+1 ' if a['DayOffset'] else '')+a['T0']
    if a['DayOffset'] or a['T0']>=after:
        print(tt, a['Route'], a['From'],'->',a['To'],':',', '.join(f"{name.get(s,s)}[{s}]" for s in new))
