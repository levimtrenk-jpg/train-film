#!/bin/bash
cd /home/claude/train
while ! grep -q ALLDONE2 r3.log; do sleep 20; done
E="STYLE=real EXPO=-1.3"
run(){ n=$1; shift; echo "START $n $(date -u +%H:%M)" >> r3.log; env $E "$@" timeout 2400 python3 ${SCRIPT} > r3_$n.log 2>&1; echo "END $n $(date -u +%H:%M)" >> r3.log; }
SCRIPT=still_wedding.py run s7t1 W=640 H=360 SMP=12 TURN=0.9 NOLOOKHER=1 HERROT=70 CAM=1.3,-4.6,1.65 LENS=35 OUT=/home/claude/train/r3_s7t1
SCRIPT=still_wedding.py run s7t2 W=640 H=360 SMP=12 TURN=-1.6 NOLOOKHER=1 HERROT=70 CAM=1.3,-4.6,1.65 LENS=35 OUT=/home/claude/train/r3_s7t2
echo ALLDONE3 >> r3.log
