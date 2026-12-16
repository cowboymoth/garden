#!/bin/bash
# Final table: 3 routes x (11 val days + 11-17 + 09-04), one process per (route, day), at most 6 at once,
# a new one is started only if the 1-minute load is under 14. Forecast = live window (H=25 min) + timetable.
# usage: bash swarm/rp2/runall.sh OUTDIR [VAR=val ...]
cd /Users/arakelian/Desktop/garden/subway
od=$1; shift; mkdir -p $od
days="$(grep -v '^#' realday/days_cleanval.txt) 2026-11-17 2026-09-04"
for r in m1-bronx/best_224300 struct/best_243153 s2-robust/best_real_242449; do
  for d in $days; do
    while [ $(pgrep -f rp2/solver | wc -l) -ge 6 ] || [ $(sysctl -n vm.loadavg | awk '{print int($2)}') -ge 14 ]; do sleep 10; done
    n=$(basename $r)
    [ -s $od/${n}_$d.txt ] && grep -q '^DAY' $od/${n}_$d.txt && continue
    nohup swarm/rp2/run1.sh $od/${n}_$d.txt swarm/$r.legs $d "" LIVE_K=0 "$@" >/dev/null 2>&1 &
    sleep 3
  done
done
wait
