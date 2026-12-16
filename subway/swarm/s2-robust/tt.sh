#!/bin/sh
# timetable decode of a legs file: prints covered/elapsed line. usage: tt.sh FILE [outfile]
F="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
cd /Users/arakelian/Desktop/garden/subway && PLAN=1 GOMAXPROCS=1 nice ./solver -legs "$F" > /private/tmp/claude-501/s/992272185261/scratchpad/tt.last 2>&1
grep -E 'covered|BAD' /private/tmp/claude-501/s/992272185261/scratchpad/tt.last
[ -n "$2" ] && cp /private/tmp/claude-501/s/992272185261/scratchpad/tt.last "$2"
exit 0
