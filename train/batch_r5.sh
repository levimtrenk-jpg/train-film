#!/bin/bash
cd /home/claude/train
E="STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64"
run(){ n=$1; shift; echo "START $n $(date -u +%H:%M)" >> r5.log; env $E "$@" timeout 2700 python3 ${SCRIPT} > r5_$n.log 2>&1; echo "END $n $(date -u +%H:%M) $(grep -a 'PRECHECK' r5_$n.log | tail -1)" >> r5.log; }
SCRIPT=scene.py run s23 CLOTH=1 SCR=0.095 WLOOP=0.08 SHOTS=2,3 OUT=/home/claude/train/r5_s23
SCRIPT=scene.py run s4 CLOTH=1 SCR=0.095 WLOOP=0.08 NEXT=1 SHOTS=4 OUT=/home/claude/train/r5_s4
echo ALLDONE5 >> r5.log
