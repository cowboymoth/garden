#!/bin/bash
# dd.sh plan.txt DAY  -> real-day timeline (DAY=TT for timetable)
S=/Users/arakelian/Desktop/garden/subway
p=$1; python3 $S/plan.py $p >/dev/null 2>&1
if [ "$2" = TT ]; then NOCOPY=1 PLAN=1 COMPLETE=1 GOMAXPROCS=1 $S/solver -legs ${p%.txt}.legs
else GTFS_DIR=$S/realday/$2 NOCOPY=1 PLAN=1 COMPLETE=1 GOMAXPROCS=1 $S/solver -legs ${p%.txt}.legs; fi
