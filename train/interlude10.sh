#!/bin/bash
cd /home/claude/train
P=$(pgrep -f batch_r3i.sh)
while pgrep -f "python3 still_" >/dev/null; do sleep 5; done
r(){ n=$1; shift; s=$1; shift; echo "START $n $(date -u +%H:%M)" >> r3.log; env STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64 "$@" OUT=/home/claude/train/r3_$n timeout 2400 python3 $s > r3_$n.log 2>&1; echo "END $n $(date -u +%H:%M)" >> r3.log; }
r k9f still_child.py MODE=mark
r s7n still_wedding.py HERUNDER=0.88,0.85,0.79 HERROT=-40 SKZ=0.1 CAM=-1.7,-4.1,1.6 LENS=40
r k8c still_child.py MODE=steps
kill -CONT $P
