#!/bin/bash
cd /home/claude/train
E="STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64"
run(){ n=$1; shift; echo "START $n $(date -u +%H:%M)" >> r4.log; env $E "$@" timeout 2700 python3 ${SCRIPT} > r4_$n.log 2>&1; echo "END $n $(date -u +%H:%M) $(grep -a 'PRECHECK' r4_$n.log | tail -1)" >> r4.log; }
SCRIPT=still_child.py run k9d MODE=mark HERUNDER=off SWOUT=0.7 OUT=/home/claude/train/r4_k9d
SCRIPT=still_child.py run k8d MODE=steps HERUNDER=off SWOUT=0.7 OUT=/home/claude/train/r4_k8d
echo ALLDONE_D >> r4.log
