#!/bin/zsh
# usage: hd_run.sh <day> <seed.legs> <tag> <secs> <rngseed>   (route search on ONE real day: hindsight upside)
cd /Users/arakelian/Desktop/garden/subway
o=swarm/hd/$1_$3; mkdir -p $o
RSA_T0=${6:-120} RSA_DAYS=$1 RSA_SECS=$4 RSA_SEED=$5 RSA_OUT=$o PLAN=1 COMPLETE=1 GOMAXPROCS=1 nice ./solver_rsa2 -legs $2 2>&1 | grep --line-buffered -E "RSA|NEW BEST|tried" > $o/run.log
