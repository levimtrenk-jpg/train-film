#!/bin/bash
cd /home/claude/train
E="STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64 SAVE=1"
run(){ n=$1; shift; echo "START $n $(date -u +%H:%M)" >> r8.log; env $E "$@" timeout 2700 python3 ${SCRIPT} > r8_$n.log 2>&1; echo "END $n $(date -u +%H:%M) $(grep -a 'PRECHECK' r8_$n.log | tail -1)" >> r8.log; }
SCRIPT=scene.py run s23 CLOTH=1 SCR=0.095 WLOOP=0.08 SHOTS=2,3 OUT=/home/claude/train/r8_s23
SCRIPT=scene.py run s4 CLOTH=1 SCR=0.095 WLOOP=0.08 NEXT=1 SHOTS=4 OUT=/home/claude/train/r8_s4
echo ALLDONE8 >> r8.log
