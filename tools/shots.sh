#!/bin/bash
# background render with progress: tools/shots.sh <seconds to wait> <shot.mjs arguments...>
W=$1;shift;L=/home/user/scratch/s.log;: >$L;cd /home/user/ranbagh;setsid timeout 900 node tools/shot.mjs "$@" >$L 2>&1 </dev/null &
P=$!;for i in $(seq $((W/3)));do sleep 3;kill -0 $P 2>/dev/null||break;done;grep -v 'pid=\|launch' /home/user/scratch/s.log|cut -c1-700|head -40;kill -0 $P 2>/dev/null&&echo "still running"
