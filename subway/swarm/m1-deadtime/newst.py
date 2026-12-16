# list newly visited stations per ride
import json,sys,csv
name={r['stop_id']:r['stop_name'] for r in csv.DictReader(open('/Users/arakelian/Desktop/garden/subway/gtfs/stops.txt',encoding='utf-8-sig'))}
A=json.load(open(sys.argv[1]))['actions'];seen=set()
lo=sys.argv[2] if len(sys.argv)>2 else '00:00'; hi=sys.argv[3] if len(sys.argv)>3 else '99'
for a in A:
    if a['Kind']!='ride': continue
    new=[s for s in a['Stops'] if s not in seen]; seen|=set(a['Stops'])
    t=('+1 ' if a['DayOffset'] else '')+a['T0']
    if lo<=t<=hi or (a['DayOffset'] and hi=='99'):
        print(a['T0'],a['T1'],a['Route'],a['From'],'->',a['To'],':',', '.join(f"{name[s]}[{s}]" for s in new))
