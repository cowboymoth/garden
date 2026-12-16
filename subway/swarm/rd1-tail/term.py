# term.py H0 H1 ST1,ST2..: per day, for each station: #trips ending there / #trips starting there in window
import pickle,os,sys
S='/Users/arakelian/Desktop/garden/subway'
days=[l.split()[0] for w in ('train','test') for l in open(f'{S}/realday/days_{w}.txt') if l.strip() and not l.startswith('#')]
h0=float(sys.argv[1])*3600; h1=float(sys.argv[2])*3600; sts=sys.argv[3].split(',')
print('day  ', ' '.join(f'{s:>7s}' for s in sts))
for day in days:
    wk,trips=pickle.load(open(f'/private/tmp/claude-501/s/992272185261/scratchpad/rsvc_{day}.pkl','rb'))
    e={s:0 for s in sts}; b={s:0 for s in sts}
    for v in trips.values():
        if v[-1][1] in e and h0<=v[-1][2]<h1: e[v[-1][1]]+=1
        if v[0][1] in b and h0<=v[0][2]<h1: b[v[0][1]]+=1
    print(day[5:], ' '.join(f'{e[s]:3d}/{b[s]:<3d}' for s in sts))
