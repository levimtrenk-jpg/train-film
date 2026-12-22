#!/bin/bash
cd /home/claude/train
E="STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64 SAVE=1"
run(){ n=$1; shift; echo "START $n $(date -u +%H:%M)" >> r9.log; env $E "$@" timeout 2700 python3 ${SCRIPT} > r9_$n.log 2>&1; echo "END $n $(date -u +%H:%M) $(grep -a 'PRECHECK' r9_$n.log | tail -1)" >> r9.log; }
SCRIPT=scene.py run s13 CLOTH=0 HIDEHER=1 EXTRA=0 DIM=1 SHOTS=13 OUT=/home/claude/train/r9_s13
SCRIPT=scene.py run s23 CLOTH=1 SHOTS=2,3 OUT=/home/claude/train/r9_s23
SCRIPT=scene.py run s4 CLOTH=1 NEXT=1 SHOTS=4 OUT=/home/claude/train/r9_s4
echo ALLDONE9 >> r9.log
