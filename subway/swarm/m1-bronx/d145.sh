#!/bin/bash
# prints arrival at 145 St D (walk end) and final end for a plan
f=$1; python3 /Users/arakelian/Desktop/garden/subway/plan.py $f > ${f%.txt}.out; grep -E "walk .*-> 145 St  " ${f%.txt}.out | head -1 | cut -c1-20; grep -E "ride 6 " ${f%.txt}.out | head -1 | cut -c1-20; grep covered ${f%.txt}.out | cut -c1-200; grep MISSING ${f%.txt}.out | cut -c1-150
