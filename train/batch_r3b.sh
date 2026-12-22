#!/bin/bash
cd /home/claude/train
while ! grep -q ALLDONE r3.log; do sleep 20; done
E="STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64"
run(){ n=$1; shift; echo "START $n $(date -u +%H:%M)" >> r3.log; env $E "$@" timeout 2400 python3 ${SCRIPT} > r3_$n.log 2>&1; echo "END $n $(date -u +%H:%M)" >> r3.log; }
SCRIPT=still_street2.py run s5b HDRI=snowy_park_01 HS=0.5 OUT=/home/claude/train/r3_s5b
SCRIPT=still_bench2.py run s6b SEATZ=0.47 CAM=-2.9,-0.45,-0.45 LENS=35 OUT=/home/claude/train/r3_s6b
SCRIPT=scene.py run s23b CLOTH=1 SHOTS=2,3 OUT=/home/claude/train/r3_s23b
SCRIPT=scene.py run s4b CLOTH=1 NEXT=1 SHOTS=4 OUT=/home/claude/train/r3_s4b
SCRIPT=scene.py run s13b CLOTH=1 CLOTH_FR=90 SCB2=3 HIDEHER=1 EXTRA=0 DIM=1 SHOTS=13 OUT=/home/claude/train/r3_s13b
SCRIPT=scene.py run s12b CLOTH=0 HIDEHER=1 EXTRA=0 DIM=1 CONDUCTOR=1 SHOTS=12 C12=-1.15,-1.05,0.02 CDX=0.1 CDY=0.3 CHAND=0.0,0.03,0.1 OUT=/home/claude/train/r3_s12b
SCRIPT=still_platform.py run s1b OUT=/home/claude/train/r3_s1b
SCRIPT=still_platform.py run s14b END=1 OUT=/home/claude/train/r3_s14b
echo ALLDONE2 >> r3.log
