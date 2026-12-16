#!/bin/bash
# run1.sh TAG DAY [extra env assignments...]  -> prints "TAG DAY elapsed replans maxRSS_MB"
# Runs ONE solver replay of the plan on a recorded day, niced, with memory measurement.
cd /Users/arakelian/Desktop/garden/subway/swarm/s2-replan
TAG=$1; DAY=$2; shift 2
LEGS=${LEGS:-../rd1-upside/best_real_260138.legs}
OUT=logs/$TAG.$DAY
env "$@" GTFS_DIR=../../realday/$DAY NOCOPY=1 PLAN=1 COMPLETE=1 GOMAXPROCS=1 /usr/bin/time -l nice ./solver -legs $LEGS > $OUT.out 2> $OUT.err
EL=$(grep -o "elapsed [0-9:]*" $OUT.out | awk '{print $2}')
RP=$(grep -o "replans: [0-9]*" $OUT.out | awk '{print $2}')
RSS=$(grep "maximum resident" $OUT.err | awk '{printf "%d", $1/1048576}')
TO=$(grep -c TIMEOUT $OUT.out)
echo "$TAG $DAY ${EL:-FAIL} ${RP:--} ${RSS}MB $( [ "$TO" != 0 ] && echo TIMEOUT)"
