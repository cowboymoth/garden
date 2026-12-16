#!/bin/bash
# run.sh plan.txt : decode, print timeline + rem summary
f=$1; b=${f%.txt}
python3 /Users/arakelian/Desktop/garden/subway/plan.py $f > $b.out
grep -v "^MISSING" $b.out
python3 /Users/arakelian/Desktop/garden/subway/swarm/tob/rem.py $b.json
