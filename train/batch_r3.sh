#!/bin/bash
cd /home/claude/train
E="STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64"
run(){ n=$1; shift; echo "START $n $(date -u +%H:%M)" >> r3.log; env $E "$@" timeout 2400 python3 ${SCRIPT} > r3_$n.log 2>&1; echo "END $n $(date -u +%H:%M)" >> r3.log; }
SCRIPT=scene.py run s23 CLOTH=1 SHOTS=2,3 OUT=/home/claude/train/r3_s23
SCRIPT=scene.py run s4 CLOTH=1 NEXT=1 SHOTS=4 OUT=/home/claude/train/r3_s4
SCRIPT=scene.py run s13 CLOTH=1 HIDEHER=1 EXTRA=0 DIM=1 SHOTS=13 OUT=/home/claude/train/r3_s13
SCRIPT=scene.py run s12 CLOTH=0 HIDEHER=1 EXTRA=0 DIM=1 CONDUCTOR=1 SHOTS=12 C12=-1.15,-1.05,0.02 CDX=0.18 CDY=0.36 CHAND=0.0,0.0,0.06 OUT=/home/claude/train/r3_s12
SCRIPT=still_platform.py run s1 OUT=/home/claude/train/r3_s1
SCRIPT=still_platform.py run s14 END=1 OUT=/home/claude/train/r3_s14
SCRIPT=still_street2.py run s5 HDRI=snowy_park_01 HS=0.5 OUT=/home/claude/train/r3_s5
SCRIPT=still_bench2.py run s6 SEATZ=0.47 CAM=-2.9,-0.45,-0.45 LENS=35 OUT=/home/claude/train/r3_s6
SCRIPT=still_wedding.py run s7 TURN=-0.75 NOLOOKHER=1 HERROT=70 CAM=1.3,-4.6,1.65 LENS=35 OUT=/home/claude/train/r3_s7
echo ALLDONE >> r3.log
