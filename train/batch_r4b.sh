#!/bin/bash
cd /home/claude/train
E="STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64"
while pgrep -f "python3 scene.py" >/dev/null; do sleep 10; done; echo "END s12 $(date -u +%H:%M) $(grep -a PRECHECK r4_s12.log|tail -1)" >> r4.log
run(){ n=$1; shift; echo "START $n $(date -u +%H:%M)" >> r4.log; env $E "$@" timeout 2700 python3 ${SCRIPT} > r4_$n.log 2>&1; echo "END $n $(date -u +%H:%M) $(grep -a 'PRECHECK' r4_$n.log | tail -1)" >> r4.log; }
SCRIPT=still_wedding.py run s7 HIMROT=90 HERROT=-40 SKZ=0.1 CAM=-1.7,-4.1,1.6 LENS=40 OUT=/home/claude/train/r4_s7
SCRIPT=still_child.py run k9 MODE=mark HERUNDER=0.05,0.06,0.1 OUT=/home/claude/train/r4_k9
SCRIPT=still_child.py run k8 MODE=steps HERUNDER=0.05,0.06,0.1 OUT=/home/claude/train/r4_k8
echo ALLDONE_B >> r4.log
