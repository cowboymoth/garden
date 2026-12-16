#!/bin/bash
# diag.sh plan.legs [daysfile]  -> dumps each day's timeline to out_<day>.txt in scratch
S=/Users/arakelian/Desktop/garden/subway; L=$1; W=${2:-quick}; O=/private/tmp/claude-501/s/992272185261/scratchpad
for d in $(grep -v '^#' $S/realday/days_$W.txt | awk '{print $1}'); do
  (GTFS_DIR=$S/realday/$d NOCOPY=1 PLAN=1 COMPLETE=1 GOMAXPROCS=1 $S/solver -legs $L > $O/out_$d.txt 2>&1) &
done; wait
