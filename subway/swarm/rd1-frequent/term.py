# term.py: how often do real trips that reach the penultimate station also record the terminal?
# (the realtime feed often drops the final arrival; legs ending at a terminal then wait for a trip that recorded it)
import csv, sys, collections
R='/Users/arakelian/Desktop/garden/subway/realday'
days=[l.split()[0] for l in open(f'{R}/days_train.txt') if l.strip() and not l.startswith('#')][::3]
pairs={ # terminal: penultimate (platform ids)
 '101N':'103N','301N':'302N','201N':'204N','247S':'246S','257S':'256S','L29S':'L28S','G08N':'G09N','F01N':'F02N',
 'M01S':'M04S','D43S':'D42S','R45S':'R44S','D01N':'D03N','701N':'702N','R01N':'R03N','H11S':'H10S','A02N':'A03N','A65S':'A64S','501N':'502N','601N':'602N','D40S':'D39S','G05N':'G06N','E01S':'A34S','A55S':'A57S'}
for d in days:
    trips=collections.defaultdict(list)
    for r in csv.DictReader(open(f'{R}/{d}/stop_times.txt')): trips[r['trip_id']].append((r['arrival_time'],r['stop_id']))
    out=[]
    for term,pen in pairs.items():
        n=k=0
        for t,v in trips.items():
            ss=[s for _,s in v]
            if pen in ss:
                # only count trips whose penultimate is truly near the end (not passing through)
                if ss[-1]==pen or ss[-1]==term: n+=1; k+= ss[-1]==term
        out.append(f'{term}:{k}/{n}')
    print(d,' '.join(out))
