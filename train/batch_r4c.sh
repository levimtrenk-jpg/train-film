#!/bin/bash
cd /home/claude/train
E="STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64"
run(){ n=$1; shift; echo "START $n $(date -u +%H:%M)" >> r4.log; env $E "$@" timeout 2700 python3 ${SCRIPT} > r4_$n.log 2>&1; echo "END $n $(date -u +%H:%M) $(grep -a 'PRECHECK' r4_$n.log | tail -1)" >> r4.log; }
SCRIPT=still_child.py run k9b MODE=mark HERUNDER=0.05,0.06,0.1 OUT=/home/claude/train/r4_k9b
SCRIPT=still_child.py run k8b MODE=steps HERUNDER=0.05,0.06,0.1 OUT=/home/claude/train/r4_k8b
echo ALLDONE_C >> r4.log
