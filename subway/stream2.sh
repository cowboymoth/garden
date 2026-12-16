#!/bin/bash
# Progress stream v2: real-day median leader (from agents' best_real_<HHMMSS>.txt files) + timetable best.
cd /Users/arakelian/Desktop/garden/subway
last=""; n=0
while true; do
  rb=$(ls swarm/*/best_real_*.txt 2>/dev/null | sed -E 's#.*/(rd[^/]*|[^/]*)/best_real_([0-9]+)\.txt#\2 \1#' | sort -n | head -1)
  tt=$(python3 best.py 1 2>/dev/null | awk '{print $1}')
  fresh=$(find swarm -name '*.json' -mmin -5 | wc -l | tr -d ' ')
  if [ -n "$rb" ] && [ "$rb" != "$last" ]; then
    echo "$(date +%H:%M) NEW REAL-DAY LEADER: record score (25th pct) $rb | timetable best $tt | plans tried last 5 min: $fresh"
    last=$rb; n=0
  elif [ $n -ge 5 ]; then
    echo "$(date +%H:%M) heartbeat: real-day median leader ${rb:-none yet (baseline ~29:29)} | timetable best $tt | plans tried last 5 min: $fresh | load $(sysctl -n vm.loadavg | awk '{print $2}')"
    n=0
  fi
  n=$((n+1)); sleep 60
done
