import subprocess,sys
tail=open(sys.argv[1]).read()
for t in sys.argv[2:]:
    open('/private/tmp/claude-501/s/992272185261/scratchpad/tt.txt','w').write("T0 "+t+"\n"+tail)
    o=subprocess.run(['python3','../../plan.py','/private/tmp/claude-501/s/992272185261/scratchpad/tt.txt'],capture_output=True,text=True).stdout
    L=o.splitlines()
    six=[l for l in L if 'ride 6' in l]; six=six[0][:8] if six else '-'
    e=[l for l in L if 'ride E' in l]; e=e[-1][:8] if e else '-'
    end=[l for l in L if l.startswith('covered')][0]
    print(t,"6:",six,"E:",e,end.split('now')[1][:14], [l for l in L if l.startswith('MISSING')][0][:60])
