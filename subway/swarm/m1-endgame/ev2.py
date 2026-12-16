# ev.py name1 name2 ... : for each name.ev, build name.txt = pre2.txt + name.ev, decode, print summary
import subprocess, sys, re
pre = open('pre2.txt').read()
for n in sys.argv[1:]:
    open(n + '.txt', 'w').write(pre + open(n + '.ev').read())
    out = subprocess.run(['python3', '../../plan.py', n + '.txt'], capture_output=True, text=True).stdout
    cov = [l for l in out.splitlines() if l.startswith('covered')]
    mis = [l for l in out.splitlines() if l.startswith('MISSING')]
    dit = [l for l in out.splitlines() if 'Astoria-Ditmars Blvd           -> Coney' in l or 'ride N   Astoria-Ditmars' in l]
    print(f"{n:8s} {cov[0] if cov else out[-300:]}")
    if dit: print("         ", dit[0][:40])
    if mis: print("         ", re.sub(r'\[[^\]]*\]', '', mis[0])[:300])
