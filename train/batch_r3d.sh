#!/bin/bash
cd /home/claude/train
while ! grep -q ALLDONE3 r3.log; do sleep 20; done
E="STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64"
run(){ n=$1; shift; echo "START $n $(date -u +%H:%M)" >> r3.log; env $E "$@" timeout 2400 python3 ${SCRIPT} > r3_$n.log 2>&1; echo "END $n $(date -u +%H:%M)" >> r3.log; }
SCRIPT=still_child.py run k8t MODE=steps W=960 H=540 SMP=24 OUT=/home/claude/train/r3_k8t
SCRIPT=still_child.py run k9t MODE=mark W=960 H=540 SMP=24 OUT=/home/claude/train/r3_k9t
SCRIPT=still_street2.py run s5c HDRI=snowy_park_01 HS=0.5 OUT=/home/claude/train/r3_s5c
SCRIPT=still_bench2.py run s6c SCF=90 SEATZ=0.47 CAM=-2.9,-0.45,-0.45 LENS=35 OUT=/home/claude/train/r3_s6c
echo ALLDONE4 >> r3.log
