#!/bin/zsh
# usage: replan_cmp.sh plan.legs daysfile  -> per-day rigid vs guarded-replan elapsed
cd /Users/arakelian/Desktop/garden/subway
POOL=$(grep -v '^#' realday/days_fit.txt | paste -sd, -)
for d in $(grep -v '^#' $2); do
  r=$(GTFS_DIR=realday/$d NOCOPY=1 PLAN=1 COMPLETE=1 GOMAXPROCS=1 nice ./solver -legs $1 2>&1 | grep -E -o "covered [0-9]+/[0-9]+|elapsed [0-9:]+" | tr '\n' ' ')
  g=$(REPLAN=1 REPLAN_POOL=$POOL GTFS_DIR=realday/$d NOCOPY=1 PLAN=1 COMPLETE=1 GOMAXPROCS=1 nice ./solver -legs $1 2>&1 | grep -E -o "adopted [0-9]+|covered [0-9]+/[0-9]+|elapsed [0-9:]+" | tr '\n' ' ')
  echo "$d | rigid: $r | replan: $g"
done
