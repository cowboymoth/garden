#!/bin/bash
# Progress stream: one line per new verified best, plus a heartbeat every 5 min.
cd /Users/arakelian/Desktop/garden/subway
last=""; n=0
while true; do
  top=$(python3 best.py 1 2>/dev/null | head -1)
  t=$(echo "$top" | awk '{print $1}'); who=$(echo "$top" | awk '{print $2}' | sed 's#.*/swarm/##')
  tob=$(grep -h "new best" tob/run_t*.log 2>/dev/null | awk '{print $NF}' | sort | head -1)
  folders=$(ls -d swarm/*/ | wc -l | tr -d ' ')
  fresh=$(find swarm -name '*.json' -mmin -5 | wc -l | tr -d ' ')
  if [ "$t" != "$last" ] && [ -n "$t" ]; then
    echo "$(date +%H:%M) NEW BEST $t by $who | agents' folders $folders | plans tried last 5 min: $fresh | ToB-reshuffle best $tob"
    last=$t; n=0
  elif [ $n -ge 5 ]; then
    echo "$(date +%H:%M) heartbeat: best $t ($who) | plans tried last 5 min: $fresh | folders $folders | ToB-reshuffle $tob | load $(sysctl -n vm.loadavg | awk '{print $2}')"
    n=0
  fi
  n=$((n+1)); sleep 60
done
