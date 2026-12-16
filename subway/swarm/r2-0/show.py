# decode plan and list new stations per action
import json, subprocess, sys
D="/Users/arakelian/Desktop/garden/subway/"
C=json.load(open(D+".served.json")); N=C["name"]
f=sys.argv[1]; args=sys.argv[2:]
out=subprocess.run(["python3",D+"plan.py",f]+[a for a in args if a.startswith("--")],capture_output=True,text=True).stdout
j=json.load(open(f.rsplit(".",1)[0]+".json"))
seen=set()
for a in j["actions"]:
    st=a.get("Stops") or [a.get("FromID"),a.get("ToID")]
    new=[s for s in st if s and s not in seen]
    for s in st:
        if s: seen.add(s)
    if a["Kind"]=="ride" or new:
        print(f'{a["T0"]}-{a["T1"]} {a["Kind"]:4} {a["Route"]:3} {a["From"][:22]:22} -> {a["To"][:22]:22} +{len(new):2} {len(seen)}', ("  "+", ".join(N.get(s,s)[:14] for s in new)) if "-v" in args else "")
print("\n".join(l for l in out.splitlines() if l.startswith("covered") or l.startswith("MISSING") or l.startswith("UNRES")))
