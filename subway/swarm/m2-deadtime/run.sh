#!/bin/bash
# usage: run.sh file.txt  -> prints last lines (elapsed + missing)
python3 /Users/arakelian/Desktop/garden/subway/plan.py "$1" 2>&1 | tail -2
