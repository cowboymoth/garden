#!/bin/zsh
cd /Users/arakelian/Desktop/garden/subway
for d in 2026-05-26 2026-07-09 2026-08-04 2026-06-24 2026-06-03 2026-06-16 2026-07-21 2026-06-09; do
  [ -f realday/$d/stop_times.txt ] || nice python3 realday/build_day.py $d > swarm/calib/build_$d.log 2>&1
  echo "$d $(tail -1 swarm/calib/build_$d.log 2>/dev/null | cut -c1-120)"
done
echo BUILT
