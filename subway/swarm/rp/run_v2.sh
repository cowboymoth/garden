#!/bin/bash
# v2 settings: proactive + reactive vs rigid, one process per route, all val days in that process.
# usage: bash swarm/rp/run_v2.sh   (from the subway root)
cd /Users/arakelian/Desktop/garden/subway
V=$(grep -v '^#' realday/days_cleanval.txt | paste -sd, -)
export LIVE=1 LIVE_K=6 LIVE_NMOVES=8 LIVE_AGREE=67 LIVE_MARGIN=240 LIVE_MS=1500 LIVE_ITERS=600 NOCOPY=1 PLAN=1 COMPLETE=1 GOMAXPROCS=1
for r in m1-bronx/best_224300 rd1-november/best_real_274137 s2-robust/best_real_242449; do
  n=$(basename $r)
  LIVE_POOL=realday/days_cleanfit.txt LIVE_TESTS=$V GTFS_DIR=realday/2026-09-09 nice /usr/bin/time -l ./swarm/rp/solver -legs swarm/$r.legs > swarm/rp/val2_$n.txt 2>&1 &
done
wait
