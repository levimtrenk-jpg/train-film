#!/bin/bash
cd /home/claude/train
while ! grep -q ALLDONE6 r3.log; do sleep 15; done
E="STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64"
run(){ n=$1; shift; echo "START $n $(date -u +%H:%M)" >> r3.log; env $E "$@" timeout 2400 python3 ${SCRIPT} > r3_$n.log 2>&1; echo "END $n $(date -u +%H:%M)" >> r3.log; }
SCRIPT=still_wedding.py run s7h HERROT=-40 CAM=-1.7,-4.1,1.6 LENS=40 OUT=/home/claude/train/r3_s7h
SCRIPT=scene.py run s13c CLOTH=0 HIDEHER=1 EXTRA=0 DIM=1 SHOTS=13 OUT=/home/claude/train/r3_s13c
SCRIPT=scene.py run s12c CLOTH=0 HIDEHER=1 EXTRA=0 DIM=1 CONDUCTOR=1 SHOTS=12 C12=-1.15,-1.05,0.02 CDX=0.45 CDY=0.4 CHAND=0.0,0.0,0.06 OUT=/home/claude/train/r3_s12c
SCRIPT=still_child.py run k9 MODE=mark OUT=/home/claude/train/r3_k9
SCRIPT=still_child.py run k8 MODE=steps OUT=/home/claude/train/r3_k8
SCRIPT=scene.py run s23c CLOTH=1 SCR=0.095 WLOOP=0.1 SHOTS=2,3 OUT=/home/claude/train/r3_s23c
SCRIPT=scene.py run s4c CLOTH=1 SCR=0.095 WLOOP=0.1 NEXT=1 SHOTS=4 OUT=/home/claude/train/r3_s4c
echo ALLDONE7 >> r3.log
