#!/bin/bash
cd /home/claude/train
while ! grep -q "START s2t" r3.log; do sleep 5; done
P=$(pgrep -f batch_r3g.sh); kill -STOP $P
while pgrep -f "python3 scene.py" >/dev/null; do sleep 5; done
for m in steps mark; do echo "START kt3_$m $(date -u +%H:%M)" >> r3.log; STYLE=real EXPO=-1.3 MODE=$m W=960 H=540 SMP=24 OUT=/home/claude/train/r3_kt3_$m timeout 900 python3 still_child.py > r3_kt3_$m.log 2>&1; echo "END kt3_$m $(date -u +%H:%M)" >> r3.log; done
echo "START s7g $(date -u +%H:%M)" >> r3.log; STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64 HERROT=-40 CAM=1.3,-4.6,1.65 LENS=35 OUT=/home/claude/train/r3_s7g timeout 2400 python3 still_wedding.py > r3_s7g.log 2>&1; echo "END s7g $(date -u +%H:%M)" >> r3.log
kill -CONT $P
