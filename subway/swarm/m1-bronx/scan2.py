import subprocess,sys
tail=open(sys.argv[1]).read()
for t in sys.argv[2:]:
    open('/private/tmp/claude-501/s/992272185261/scratchpad/tt.txt','w').write("T0 "+t+"\n"+tail)
    o=subprocess.run(['python3','../../plan.py','/private/tmp/claude-501/s/992272185261/scratchpad/tt.txt'],capture_output=True,text=True).stdout
    L=o.splitlines()
    n=[l for l in L if 'Astoria-Ditmars Blvd  ' in l and 'ride N' in l]
    end=[l for l in L if l.startswith('covered')][0]
    print(t,"N:",n[0][:20] if n else '-',end.split('now')[1][:14])
