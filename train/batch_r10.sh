#!/bin/bash
cd /home/claude/train
E="STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64 HIMHAIR=new SAVE=1"
run(){ n=$1; shift; echo "START $n $(date -u +%H:%M)" >> r10.log; env $E "$@" timeout 2700 python3 scene.py > r10_$n.log 2>&1; echo "END $n $(date -u +%H:%M) $(grep -a 'PRECHECK' r10_$n.log | tail -1)" >> r10.log; }
run s23 CLOTH=1 SHOTS=2,3 OUT=/home/claude/train/r10_s23
run s4 CLOTH=1 NEXT=1 SHOTS=4 OUT=/home/claude/train/r10_s4
echo ALLDONE10 >> r10.log
