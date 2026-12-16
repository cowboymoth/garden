import sys, itertools
sys.path.insert(0, "/Users/arakelian/Desktop/garden/subway/swarm/percepta")
import dl
d=dl.Dec()
for base in ['k5','e7']:
  t0, legs = dl.parse_lines(open(base+'.txt').read().splitlines())
  iq1=[i for i,l in enumerate(legs) if l==("Q","Coney Island-Stillwell Av","Prospect Park")][0]
  iq2=[i for i,l in enumerate(legs) if l[0]=="Q" and l[1]=="Newkirk Plaza"][0]
  for q1end in ["Prospect Park","7 Av","Atlantic Av-Barclays Ctr","DeKalb Av"]:
    for q2st in ["Newkirk Plaza","Atlantic Av-Barclays Ctr","DeKalb Av","Canal St","Lexington Av/63 St","57 St-7 Av"]:
      nl=list(legs); nl[iq1]=("Q","Coney Island-Stillwell Av",q1end); nl[iq2]=("Q",q2st,"96 St")
      r=d.ev(t0,nl)
      if r: print(base,q1end,"|",q2st,len(r["miss"]),dl.fmt(r["end"]-r["first"]),r["miss"][:4])
