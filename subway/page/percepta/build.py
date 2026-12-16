# Builds index.html: a viewer for the route data Percepta embedded in their public blog page
# (window.SUBWAY_DATA on subway-challenge-stack.html). Data is copied as-is (minus two unused arrays).
import json
src = '/Users/arakelian/Desktop/garden/subway/swarm/mo/percepta_subway_data.json'
d = json.load(open(src))
keep = {k: d[k] for k in ('record', 'n_platforms', 'n_trips', 'n_hops', 'stations', 'lines', 'routes', 'land', 'best', 'pace', 'days')}
# our walking-model check (computed in this session from d['best']['walks'] + d['pace']['walks'])
tpl = open('/Users/arakelian/Desktop/garden/subway/page/percepta/template.html').read()
open('/Users/arakelian/Desktop/garden/subway/page/percepta/index.html', 'w').write(tpl.replace('/*DATA*/null', json.dumps(keep, separators=(',', ':'))))
print('ok')
