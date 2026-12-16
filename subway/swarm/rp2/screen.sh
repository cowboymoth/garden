#!/bin/bash
# robust-scoring screen: 2 routes x 5 days, max 6 processes, load check
cd /Users/arakelian/Desktop/garden/subway
for r in m1-bronx/best_224300 struct/best_243153; do n=$(basename $r)
for d in 2026-09-21 2026-10-30 2026-12-09 2026-11-25 2026-10-14; do
  while [ $(pgrep -f rp2/solver | wc -l) -ge 6 ] || [ $(sysctl -n vm.loadavg | awk '{print int($2)}') -ge 14 ]; do sleep 10; done
  nohup swarm/rp2/run1.sh swarm/rp2/rob/${n}_$d.txt swarm/$r.legs $d "" LIVE_K=0 RS_NPERT=4 RS_SD=50 RS_DELAY=240 RS_ADOPT=300 RS_MS=8000 RS_MAX=12 >/dev/null 2>&1 &
  sleep 3
done; done; wait
