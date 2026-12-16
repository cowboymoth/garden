# insert a leg at every position of a base plan; report Ditmars arrival + final elapsed
import subprocess, sys, re
base = open(sys.argv[1]).read().splitlines()
legs = sys.argv[2].split(';')
lo = int(sys.argv[3]) if len(sys.argv)>3 else 1
hi = int(sys.argv[4]) if len(sys.argv)>4 else len(base)
for i in range(lo, min(hi, len(base))):
    p = base[:i+1] + legs + base[i+1:]
    fn = f"ins/p{i}.txt"; open(fn,'w').write("\n".join(p)+"\n")
    out = subprocess.run(["python3","../../plan.py",fn],capture_output=True,text=True).stdout
    dit = [l for l in out.splitlines() if 'ride N' in l and 'Astoria-Ditmars Blvd           -> 36' in l]
    cov = [l for l in out.splitlines() if l.startswith('covered')]
    print(i, base[i], '|', dit[0][:8] if dit else '-', cov[0][8:16] if cov else '', cov[0].split('elapsed')[-1] if cov else '')
