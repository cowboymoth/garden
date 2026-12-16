import subprocess
H="N | [R01] | [R24]\n"
T={
 'ALL_base':"N | [R24] | [R36]\nD | [R36] | [D43]\nN | [D43] | [R39]\nR | [R39] | [R45]\n",
 'BR_b1':"N | [R24] | [D43]\nD | [D43] | [B12]\n",
 'BR_b2':"N | [R24] | [R41]\nR | [R41] | [R36]\nD | [R36] | [D43]\nN | [D43] | [N02]\n",
 'BR_b3':"N | [R24] | [R41]\nN | [R41] | [D43]\nD | [D43] | [B12]\n",
 'WE_w1':"N | [R24] | [D43]\nN | [D43] | [R41]\nR | [R41] | [R45]\n",
 'WE_w2':"N | [R24] | [R41]\nR | [R41] | [R45]\nN | [N02] | [N10]\n",
 'WE_w3':"N | [R24] | [R41]\nR | [R41] | [R45]\nR | [R45] | [R41]\nN | [R41] | [N10]\n",
 'SB_s1':"N | [R24] | [R41]\nR | [R41] | [R45]\nR | [R45] | [R36]\nD | [R36] | [B23]\n",
 'SB_s2':"N | [R24] | [R36]\nD | [R36] | [B23]\nD | [B23] | [R36]\nR | [R36] | [R45]\n",
 'SB_s3':"N | [R24] | [R41]\nR | [R41] | [R45]\nD | [B12] | [B23]\n",
}
for dep in ["22:58","23:10","23:22","23:34"]:
  for k,v in T.items():
    fn=f"tl/{k}_{dep.replace(':','')}.txt"; open(fn,'w').write(f"T0 {dep}\n"+H+v)
    o=subprocess.run(["python3","../../plan.py",fn],capture_output=True,text=True).stdout.splitlines()
    rides=[l for l in o if ' ride ' in l or ' walk ' in l]
    print(dep,k,rides[-1][:20] if rides else o[-3:])
