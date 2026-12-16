#!/bin/zsh
# search a route on a planned-service day folder (calibrated model). usage: <dayfolder> <seed.legs> <tag> <secs> <seed> <T0>
cd /Users/arakelian/Desktop/garden/subway; o=live/search/$3; mkdir -p $o
WALK_OVR=swarm/calib/percepta_walks.json GTFS_DIR=$1 NOCOPY=1 RSA_LNS=10 RSA_KICK=6 RSA_STUCK=60 RSA_T0=$6 RSA_DAYS=$1 RSA_SECS=$4 RSA_SEED=$5 RSA_OUT=$o PLAN=1 COMPLETE=1 GOMAXPROCS=1 nice ./solver_rsa7 -chg 30 -legs $2 2>&1 | grep --line-buffered -E "RSA|NEW BEST|tried" > $o/run.log
