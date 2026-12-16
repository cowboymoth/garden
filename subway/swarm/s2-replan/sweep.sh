#!/bin/bash
# sweep.sh TAG DAYSFILE [env...]  -> runs all days (2 at a time), REPLAN_DAYS auto-chosen per day (never the replayed day)
cd /Users/arakelian/Desktop/garden/subway/swarm/s2-replan
TAG=$1; DF=$2; shift 2
K=${K:-8}
for d in $(grep -h "^2026" $DF); do echo "$TAG $d $* REPLAN_DAYS=$(./pool.sh $d $K)"; done | xargs -P 2 -L 1 ./run1.sh | sort -k2 > res_$TAG.tsv
cat res_$TAG.tsv
