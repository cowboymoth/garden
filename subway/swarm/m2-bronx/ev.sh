#!/bin/bash
# usage: ev.sh file.txt [more...] -> prints elapsed + missing summary for each
for f in "$@"; do
  out=$(python3 /Users/arakelian/Desktop/garden/subway/plan.py "$f" 2>&1)
  el=$(echo "$out" | grep -o "elapsed [0-9:]*" | tail -1)
  cov=$(echo "$out" | grep -o "covered [0-9/]*" | tail -1)
  mis=$(echo "$out" | grep "^MISSING" | cut -c1-200)
  echo "$f | $cov | $el | $mis"
done
