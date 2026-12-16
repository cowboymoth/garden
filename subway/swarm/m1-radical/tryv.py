import sys; sys.path.insert(0,'.')
from lsearch import ev, load
hdr,legs=load(sys.argv[1])
def rep(lg,old,new):
    i=lg.index(old); return lg[:i]+new+lg[i+1:]
V={}
V['base']=legs
V['M4 noVC215']=rep(legs,'1 | [101] | [107]',[])
V['M2 FSfirst']=rep(rep(rep(legs,'FS | [S01] | [S04]',[]),'2 | [239] | [247]',['FS | [S04] | [S01]','FS | [S01] | [S04]','2 | [239] | [247]']),'2 | [247] | [239]',['2 | [247] | [239]'])
V['M8 no2Av_then']=rep(legs,'Q | [B08] | [Q05]',[])
V['M5 7TSQ']=rep(rep(legs,'GS | [902] | [901]',['7 | [725] | [726]','7 | [726] | [723]','GS | [901] | [902]']),'7 | [724] | [726]',[])
for k,lg in V.items():
    print(k, ev(hdr,lg,k.replace(' ','_')), flush=True)
