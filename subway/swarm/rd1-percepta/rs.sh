#!/bin/bash
# rs.sh plan.txt [quick|train] -> compact one-line per-day summary (saved to plan.q / plan.train)
S=/Users/arakelian/Desktop/garden/subway; W=${2:-quick}
python3 $S/realday/realscore.py $1 $W > ${1%.txt}.$W 2>&1
echo "$(basename $1) $(grep -E '^20' ${1%.txt}.$W | awk '{print substr($1,6), ($2=="FAILED"?"FAIL":$2)}' | tr '\n' ' ')"
grep -E 'RECORD SCORE|REAL-DAY' ${1%.txt}.$W | sed 's/(25th.*in 4)//'
