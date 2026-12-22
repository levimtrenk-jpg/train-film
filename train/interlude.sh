#!/bin/bash
cd /home/claude/train
P=$(pgrep -f batch_r3e.sh); kill -STOP $P
while pgrep -f "python3 scene.py" >/dev/null; do sleep 5; done
for m in steps mark; do echo "START kt2_$m $(date -u +%H:%M)" >> r3.log; STYLE=real EXPO=-1.3 MODE=$m W=960 H=540 SMP=24 OUT=/home/claude/train/r3_kt2_$m timeout 900 python3 still_child.py > r3_kt2_$m.log 2>&1; echo "END kt2_$m $(date -u +%H:%M)" >> r3.log; done
echo "START s7f $(date -u +%H:%M)" >> r3.log
STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64 TURN=0.9 NOLOOKHER=1 HERROT=70 CAM=1.3,-4.6,1.65 LENS=35 OUT=/home/claude/train/r3_s7f timeout 2400 python3 still_wedding.py > r3_s7f.log 2>&1
echo "END s7f $(date -u +%H:%M)" >> r3.log
kill -CONT $P
