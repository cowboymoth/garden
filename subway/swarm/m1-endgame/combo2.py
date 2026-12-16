# combo.py: evaluate combinations of evening blocks after pre.txt
import subprocess, itertools, re, sys
pre = open('pre.txt').read()
HEAD = ["F | [F01] | [G08]"]
A = {  # Manhattan-ish start
 'Mbl': ["M | [G08] | [D21]", "F | [D21] | [D43]"],
 'Mgr': ["M | [G08] | [M18]", "D | [D22] | [D21]", "F | [D21] | [D43]"],
}
B = {  # Brooklyn cluster ending at G -> Court Sq
 'x1': ["Q | [D43] | [Q01]", "D | [D22] | [R31]", "2 | [235] | [247]", "2 | [247] | [239]", "FS | [S04] | [S01]", "G | [G36] | [G22]"],
 'x2': ["Q | [D43] | [Q01]", "B | [D22] | [D24]", "2 | [235] | [247]", "2 | [247] | [239]", "FS | [S04] | [S01]", "G | [G36] | [G22]"],
 'x3': ["Q | [D43] | [Q01]", "D | [D22] | [R31]", "5 | [235] | [247]", "5 | [247] | [423]", "G | [A42] | [G22]"],
 'x4': ["Q | [D43] | [D24]", "4 | [235] | [423]", "4 | [423] | [239]", "2 | [239] | [247]", "2 | [247] | [239]", "FS | [S04] | [S01]", "G | [G36] | [G22]"],
 'x5': ["Q | [D43] | [D24]", "2 | [235] | [247]", "2 | [247] | [239]", "FS | [S04] | [S01]", "A | [A45] | [A41]", "4 | [423] | [235]", "G | [G36] | [G22]"],
 'b1': ["Q | [D43] | [D24]", "2 | [235] | [247]", "2 | [247] | [239]", "FS | [S04] | [S01]", "G | [G36] | [G22]"],
 'b2': ["Q | [D43] | [D26]", "FS | [D26] | [S04]", "5 | [239] | [247]", "5 | [247] | [423]", "G | [A42] | [G22]"],
 'b3': ["Q | [D43] | [D26]", "FS | [D26] | [S01]", "FS | [S01] | [S04]", "5 | [239] | [247]", "5 | [247] | [423]", "G | [A42] | [G22]"],
 'b4': ["Q | [D43] | [D24]", "2 | [235] | [247]", "5 | [247] | [239]", "FS | [S04] | [S01]", "FS | [S01] | [S04]", "4 | [239] | [423]", "G | [A42] | [G22]"],
 'b5': ["Q | [D43] | [D24]", "5 | [235] | [247]", "5 | [247] | [423]", "G | [A42] | [G22]"],
}
C = {
 'c1': ["E | [G21] | [D14]", "Q | [R14] | [Q05]", "Q | [Q05] | [R16]", "GS | [902] | [901]", "7 | [723] | [726]", "7 | [726] | [701]", "7 | [701] | [718]"],
}
D = {
 'dA': ["N | [R09] | [R01]", "N | [R01] | [D43]", "D | [D43] | [B12]", "R | [R36] | [R45]"],
}
sel = sys.argv[1:] 
res = []
for (a, av), (b, bv), (c, cv), (d, dv) in itertools.product(A.items(), B.items(), C.items(), D.items()):
    n = f"cb_{a}_{b}_{c}_{d}"
    if sel and not any(s in n for s in sel): continue
    open(n + '.txt', 'w').write(pre + "\n".join(HEAD + av + bv + cv + dv) + "\n")
    out = subprocess.run(['python3', '../../plan.py', n + '.txt'], capture_output=True, text=True).stdout
    cov = [l for l in out.splitlines() if l.startswith('covered')][0]
    mis = re.sub(r'\[[^\]]*\]', '', [l for l in out.splitlines() if l.startswith('MISSING')][0])
    g = [l for l in out.splitlines() if 'ride G ' in l]
    dit = [l for l in out.splitlines() if 'ride N   Astoria-Ditmars' in l]
    print(n, cov.split(',')[0], cov.split(',')[-1], '| G', g[0][:8] if g else '-', '| Nloc', dit[0][:12] if dit else '-', '|', mis[:120])
