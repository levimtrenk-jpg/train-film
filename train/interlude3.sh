#!/bin/bash
cd /home/claude/train
while ! grep -q "START s12c" r3.log; do sleep 5; done
P=$(pgrep -f batch_r3i.sh); kill -STOP $P
while pgrep -f "python3 scene.py" >/dev/null; do sleep 5; done
echo "START s13d $(date -u +%H:%M)" >> r3.log
STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64 CLOTH=0 HIDEHER=1 EXTRA=0 DIM=1 SHOTS=13 OUT=/home/claude/train/r3_s13d timeout 2400 python3 scene.py > r3_s13d.log 2>&1
echo "END s13d $(date -u +%H:%M)" >> r3.log
kill -CONT $P
