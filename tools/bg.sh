#!/bin/bash
# run a job detached with a log, so a slow render never blocks: tools/bg.sh <log> <command...>
L=$1;shift;setsid "$@" >"$L" 2>&1 </dev/null &
