# analyze: which stations of plan A (json) are not in tail set; time profile
import json,sys
D="/Users/arakelian/Desktop/garden/subway/"
C=json.load(open(D+".served.json")); N=C["name"]
tail=json.load(open(sys.argv[2]))
T=set()
for a in tail["actions"]:
    for s in (a.get("Stops") or []): T.add(s)
j=json.load(open(sys.argv[1]))
seen=set(); cut=sys.argv[3] if len(sys.argv)>3 else "20:36:00"
late=[]
for a in j["actions"]:
    st=a.get("Stops") or [a.get("FromID"),a.get("ToID")]
    for s in st:
        if s and s not in seen:
            seen.add(s)
            if s not in T and (a["T1s"]+86400*a.get("DayOffset",0))>=0: late.append((a["T0"],a["DayOffset"],s,N.get(s,s),a["Route"]))
print("tail size",len(T))
c=sum(1 for x in late)
print("nontail total",c)
for x in late: print(x)
