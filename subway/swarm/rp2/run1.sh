#!/bin/bash
# usage: run1.sh OUT ROUTE.legs DAYS(comma) POOL(comma) [extra VAR=val ...]
# One replay process: rigid (old executor), rigidX (explicit legs), resolve. GOMAXPROCS=1, nice.
cd /Users/arakelian/Desktop/garden/subway
out=$1; legs=$2; days=$3; pool=$4; shift 4
first=${days%%,*}
export LIVE=1 PLAN=1 COMPLETE=1 NOCOPY=1 GOMAXPROCS=1 LIVE_MODES=resolve LIVE_K=3
export WALK_OVR=swarm/calib/percepta_walks.json GTFS_DIR=realday/$first
export LIVE_TESTS=$days LIVE_POOL=$pool
for kv in "$@"; do export "$kv"; done
exec nice ./swarm/rp2/solver -chg 30 -legs "$legs" > "$out" 2>&1
