#!/bin/bash
# Progress stream v3 (every 2 min): real-day record-score leaders, active agents, luck scan, timetable best.
cd /Users/arakelian/Desktop/garden/subway
last=""; n=99
while true; do
  top=$(ls swarm/*/best_real_*.txt 2>/dev/null | sed -E 's#.*/swarm/([^/]*)/best_real_([0-9]+)\.txt#\2 \1#' | sort -n | head -3 | awk '{printf "%s:%s:%s (%s)  ", substr($1,1,length($1)-4), substr($1,length($1)-3,2), substr($1,length($1)-1,2), $2}')
  lead=$(echo "$top" | awk '{print $1}')
  act=$(for d in swarm/rd*/; do [ -n "$(find $d -mmin -3 -type f 2>/dev/null | head -1)" ] && echo x; done | wc -l | tr -d ' ')
  fresh=$(find swarm/rd* -name '*.legs' -mmin -2 2>/dev/null | wc -l | tr -d ' ')
  luck=$(grep -h "LUCKIEST" realday/luck_best224300.log 2>/dev/null | sed 's/LUCKIEST-START SCORE (train): //')
  [ -z "$luck" ] && luck="running ($(grep -c 'best start\|no complete' realday/luck_best224300.log 2>/dev/null)/23 days)"
  if [ -n "$lead" ] && [ "$lead" != "$last" ]; then
    echo "$(date +%H:%M) NEW REAL-DAY LEADER  record score (25th pct): $top| agents active: $act | luck scan: $luck"
    last=$lead; n=0
  elif [ $n -ge 2 ]; then
    echo "$(date +%H:%M) real-day leaders: ${top:-none yet (baseline 29:29)} | agents active: $act/11 | plans tried 2 min: $fresh | luck scan: $luck | load $(sysctl -n vm.loadavg | awk '{print $2}')"
    n=0
  fi
  n=$((n+1)); sleep 60
done
