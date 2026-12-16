#!/bin/bash
# usage: try.sh file.txt  -> decode and print end summary
python3 /Users/arakelian/Desktop/garden/subway/plan.py "$1" > "${1%.txt}.out"; tail -2 "${1%.txt}.out" | tr '\n' ' ' | cut -c1-250; echo
