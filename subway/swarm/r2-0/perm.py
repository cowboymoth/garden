import sys, itertools
sys.path.insert(0, "/Users/arakelian/Desktop/garden/subway/swarm/percepta")
import dl
d=dl.Dec()
t0, legs = dl.parse_lines(open('e7.txt').read().splitlines())
i0=[i for i,l in enumerate(legs) if l==("Q","Coney Island-Stillwell Av","Prospect Park")][0]
i1=[i for i,l in enumerate(legs) if l[0]=="Q" and l[1]=="Newkirk Plaza"][0]
pre, post = legs[:i0], legs[i1+1:]
Bri=[[("Q","Coney Island-Stillwell Av","Prospect Park")],[("Q","Coney Island-Stillwell Av","Newkirk Plaza"),("Q","Newkirk Plaza","Prospect Park")]]
FS=[[("FS","Prospect Park","Franklin Av"),("FS","Franklin Av","Botanic Garden")],[("FS","Botanic Garden","Franklin Av"),("FS","Franklin Av","Prospect Park")],[("FS","Prospect Park","Franklin Av")],[("FS","Franklin Av","Prospect Park")]]
NOS=[[("2","Franklin Av-Medgar Evers College","Flatbush Av-Brooklyn College")],[("2","Flatbush Av-Brooklyn College","Franklin Av-Medgar Evers College")],[("5","Flatbush Av-Brooklyn College","Franklin Av-Medgar Evers College")]]
QM=[[("Q","Newkirk Plaza","96 St")],[("Q","Prospect Park","96 St")],[("Q","Atlantic Av-Barclays Ctr","96 St")],[("Q","Canal St","96 St")],[("Q","57 St-7 Av","96 St")]]
res=[]
for b in Bri:
  for f in FS:
    for n in NOS:
      for q in QM:
        for order in itertools.permutations([f,n]):
          nl=pre+b+order[0]+order[1]+q+post
          r=d.ev(t0,nl)
          if r: res.append((len(r["miss"]),r["end"]-r["first"],b,order,q,r["miss"][:3]))
res.sort(key=lambda x:(x[0],x[1]))
for x in res[:10]: print(x[0],dl.fmt(x[1]),x[2],x[3],x[4],x[5])
