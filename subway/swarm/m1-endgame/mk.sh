#!/bin/bash
# mk.sh name : builds name.txt = pre.txt + name.ev, decodes, shows tail
cat pre.txt $1.ev > $1.txt
python3 ../../plan.py $1.txt | sed -n '/17:23:00/,$p'
