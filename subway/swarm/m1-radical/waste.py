import json,sys
d=json.load(open(sys.argv[1])); A=d['actions']
def t(a,k): return a[k+'s']+86400*a.get('DayOffset',0)
ride=dead=walk=wait=0; prev=None; rows=[]
for a in A:
  s=a['T0s']; e=a['T1s']
  if prev is not None:
    while s+86400*0<prev-43200: s+=86400
  if prev is not None and s<prev-43200: s+=86400
  # normalise to absolute using monotonic assumption
  if prev is not None:
    while s<prev-1: s+=86400
  dur=(e-a['T0s'])%86400
  w=0 if prev is None else s-prev
  wait+=w
  if a['Kind']=='walk': walk+=dur
  elif a['New']>0: ride+=dur
  else: dead+=dur
  rows.append((w,dur,a['Kind'],a['Route'],a['From'],a['To'],a['New'],a['T0']))
  prev=s+dur
print('ride-new %.2fh dead %.2fh walk %.2fh wait %.2fh'%(ride/3600,dead/3600,walk/3600,wait/3600))
if len(sys.argv)>2:
  for r in sorted(rows,reverse=True)[:15]: print('wait %4.1f min before %s %s %s->%s'%(r[0]/60,r[7],r[3] or 'walk',r[4],r[5]))
