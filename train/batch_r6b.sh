#!/bin/bash
cd /home/claude/train
while [ -d /proc/10067 ]; do sleep 5; done
echo "END s23 $(date -u +%H:%M) $(grep -a 'PRECHECK' r6_s23.log | tail -1)" >> r6.log
E="STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64"
run(){ n=$1; shift; echo "START $n $(date -u +%H:%M)" >> r6.log; env $E "$@" timeout 2700 python3 ${SCRIPT} > r6_$n.log 2>&1; echo "END $n $(date -u +%H:%M) $(grep -a 'PRECHECK' r6_$n.log | tail -1)" >> r6.log; }
SCRIPT=scene.py run s4 CLOTH=1 SCR=0.095 WLOOP=0.08 NEXT=1 SHOTS=4 OUT=/home/claude/train/r6_s4
echo ALLDONE6 >> r6.log
