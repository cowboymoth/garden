#!/bin/zsh
# usage: hd_run3.sh <day> <seed.legs> <tag> <secs> <rngseed> <T0>  -- single real day, real day as MAIN world (verified-consistent scoring)
cd /Users/arakelian/Desktop/garden/subway
o=swarm/hd3/$1_$3; mkdir -p $o
GTFS_DIR=realday/$1 NOCOPY=1 RSA_T0=$6 RSA_DAYS=$1 RSA_SECS=$4 RSA_SEED=$5 RSA_OUT=$o PLAN=1 COMPLETE=1 GOMAXPROCS=1 nice ./solver_rsa3 -legs $2 2>&1 | grep --line-buffered -E "RSA|NEW BEST|tried" > $o/run.log
