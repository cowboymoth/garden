import json,sys
D="/Users/arakelian/Desktop/garden/subway/"
C=json.load(open(D+".served.json"));N=C["name"]
d=json.load(open(sys.argv[1]));seen=set()
for a in d["actions"]:
    if a["Kind"]!="ride": continue
    new=[s for s in a["Stops"] if s not in seen]
    # stops list includes passed stops? only count served
    seen|=set(a["Stops"])
    print(f'{a["T0"]}-{a["T1"]} {a["Route"]:3} {a["From"][:22]:22}->{a["To"][:22]:22} +{len(new)}: '+", ".join(N.get(s,s)[:14]+"["+s+"]" for s in new))
