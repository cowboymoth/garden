import ev,itertools,sys
t0,L=ev.parse(open(sys.argv[1]).read())
i=L.index(('A','A55','A36')); S=L[i:]
pool=[('A','H11','H06'),('H','H15','H04'),('H','H04','H15'),('A','H04','A61'),('A','H04','H11'),('A','A65','A55'),('A','A61','A65'),('A','H11','A61'),('A','H11','A55'),('A','A61','H04')]
best=None; n=0
for k in range(3,5):
    for seq in itertools.permutations(pool,k):
        for T in range(120*60,210*60,20*60):
            s=ev.score(T,list(seq)+S); n+=1
            if s[1]==475 and (best is None or s[2]<best[0]):
                best=(s[2],T,seq); print(ev.hms(s[2]),T//60,seq,flush=True)
print('done',n)
