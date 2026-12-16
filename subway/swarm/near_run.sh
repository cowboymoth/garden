#!/bin/zsh
# fixed route tuned jointly on near-miss days (fast runner, blend rule). usage: <seed.legs> <outdir> <secs> <seed> <T0> <fitdays> [valdays]
cd /Users/arakelian/Desktop/garden/subway; mkdir -p $2
export BLEND_WAIT=7200 WALK_OVR=swarm/calib/percepta_walks_fast.json RSA_LNS=${LNS:-0} RSA_KICK=4 RSA_STUCK=90 RSA_T0=$5 RSA_SECS=$3 RSA_SEED=$4 RSA_OUT=$2 PLAN=1 COMPLETE=1 GOMAXPROCS=1
if [ -n "$7" ]; then export RSA_DAYS=$6,$7 RSA_VAL=$7; else export RSA_DAYS=$6; fi
nice ./${RSA_BIN:-solver_rsa8} -chg 30 -mps 4.2 -legs $1 2>&1 | grep --line-buffered -E "RSA|val|NEW BEST|tried" > $2/run.log
