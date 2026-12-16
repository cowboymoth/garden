#!/bin/bash
# usage: sweep.sh base.txt tag [quick|train] T0...   -> scores each T0 variant, appends summary to sweep.log
b=$1; tag=$2; w=$3; shift 3
for t in "$@"; do
  f=${tag}_${t/:/}.txt
  sed "s/^T0 .*/T0 $t/" $b > $f
  r=$(python3 /Users/arakelian/Desktop/garden/subway/realday/realscore.py $f $w 2>&1)
  echo "$r" > ${f%.txt}.$w
  echo "$f $w $(echo "$r" | grep -o 'RECORD SCORE.*') || $(echo "$r" | grep -o 'MEDIAN.*')" >> sweep.log
done
