#!/bin/bash
cd /home/claude/train
E="STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64"
run(){ n=$1; shift; echo "START $n $(date -u +%H:%M)" >> r3.log; env $E "$@" timeout 2400 python3 ${SCRIPT} > r3_$n.log 2>&1; echo "END $n $(date -u +%H:%M)" >> r3.log; }
SCRIPT=scene.py run s23d CLOTH=1 SCR=0.095 WLOOP=0.1 SHOTS=2,3 OUT=/home/claude/train/r3_s23d
SCRIPT=scene.py run s4d CLOTH=1 SCR=0.095 WLOOP=0.1 NEXT=1 SHOTS=4 OUT=/home/claude/train/r3_s4d
echo ALLDONE8 >> r3.log
