#!/bin/bash
# q.sh plan.txt [quick|train|test]: timetable verify + real-day score, compact
S=/Users/arakelian/Desktop/garden/subway
p=$1; w=${2:-quick}
python3 $S/plan.py $p > ${p%.txt}.tt
tt=$(python3 $S/verify.py ${p%.txt}.json | grep elapsed | sed 's/.*: //')
miss=$(grep MISSING ${p%.txt}.tt | cut -c1-80)
python3 $S/realday/realscore.py $p $w > ${p%.txt}.$w
echo "$p TT=$tt $miss"
awk '/^2026/{printf "%s=%s ", substr($1,6), $2} END{print ""}' ${p%.txt}.$w
grep -E "RECORD SCORE|SPREAD" ${p%.txt}.$w
