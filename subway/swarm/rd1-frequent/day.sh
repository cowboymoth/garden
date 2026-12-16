#!/bin/bash
# usage: day.sh plan.legs YYYY-MM-DD  -> real-day timeline
GTFS_DIR=/Users/arakelian/Desktop/garden/subway/realday/$2 NOCOPY=1 PLAN=1 COMPLETE=1 GOMAXPROCS=1 /Users/arakelian/Desktop/garden/subway/solver -legs $1 | grep -v ^loaded
