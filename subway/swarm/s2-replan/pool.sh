#!/bin/bash
# pool.sh DAY [K] -> comma list of K forecast days from the pool, never including DAY
POOL="2026-11-03 2026-11-06 2026-11-10 2026-11-13 2026-11-17 2026-11-20 2026-12-01 2026-12-03 2026-11-11"
K=${2:-8}
for d in $POOL; do [ "$d" != "$1" ] && echo $d; done | head -$K | paste -sd, -
