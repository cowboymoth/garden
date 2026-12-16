#!/bin/bash
# r.sh plan.txt [--complete] : decode; print timeline (no comment lines) and missing summary (truncated)
f=$1; shift
python3 /Users/arakelian/Desktop/garden/subway/plan.py $f "$@" > ${f%.txt}.out
grep -v "^MISSING" ${f%.txt}.out | grep -v "^ *#"
m=$(grep "^MISSING" ${f%.txt}.out | cut -c1-1500)
echo "$m"
