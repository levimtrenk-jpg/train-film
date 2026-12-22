#!/bin/bash
cd /home/claude/train
while ! grep -q "END s7f" r3.log; do sleep 15; done
E="STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64"
run(){ n=$1; shift; echo "START $n $(date -u +%H:%M)" >> r3.log; env $E "$@" timeout 2400 python3 ${SCRIPT} > r3_$n.log 2>&1; echo "END $n $(date -u +%H:%M)" >> r3.log; }
SCRIPT=scene.py run s2t CLOTH=1 SCR=0.078 SHOTS=2 W=960 H=540 SMP=24 OUT=/home/claude/train/r3_s2t
SCRIPT=scene.py run s13b CLOTH=1 CLOTH_FR=90 SCB2=3 HIDEHER=1 EXTRA=0 DIM=1 SHOTS=13 OUT=/home/claude/train/r3_s13b
SCRIPT=scene.py run s12b CLOTH=0 HIDEHER=1 EXTRA=0 DIM=1 CONDUCTOR=1 SHOTS=12 C12=-1.15,-1.05,0.02 CDX=0.1 CDY=0.3 CHAND=0.0,0.03,0.1 OUT=/home/claude/train/r3_s12b
SCRIPT=still_platform.py run s1b OUT=/home/claude/train/r3_s1b
SCRIPT=still_platform.py run s14b END=1 OUT=/home/claude/train/r3_s14b
echo ALLDONE6 >> r3.log
