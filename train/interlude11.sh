#!/bin/bash
cd /home/claude/train
P=$(pgrep -f batch_r3i.sh)
while pgrep -f "python3 still_" >/dev/null; do sleep 5; done
echo "END s7n $(date -u +%H:%M)" >> r3.log
r(){ n=$1; shift; s=$1; shift; echo "START $n $(date -u +%H:%M)" >> r3.log; env STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64 "$@" OUT=/home/claude/train/r3_$n timeout 2400 python3 $s > r3_$n.log 2>&1; echo "END $n $(date -u +%H:%M)" >> r3.log; }
r k9g still_child.py MODE=mark HERUNDER=0.4,0.38,0.35
r k8c still_child.py MODE=steps HERUNDER=0.4,0.38,0.35
kill -CONT $P
