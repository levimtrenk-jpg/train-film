#!/bin/bash
cd /home/claude/train
while ! grep -q "START k9 " r3.log; do sleep 5; done
P=$(pgrep -f batch_r3i.sh); kill -STOP $P
while pgrep -f "python3 still_child.py" >/dev/null; do sleep 5; done
echo "START s7j $(date -u +%H:%M)" >> r3.log
STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64 HERROT=-40 SKZ=0.1 CAM=-1.7,-4.1,1.6 LENS=40 OUT=/home/claude/train/r3_s7j timeout 2400 python3 still_wedding.py > r3_s7j.log 2>&1
echo "END s7j $(date -u +%H:%M)" >> r3.log
echo "START s12d $(date -u +%H:%M)" >> r3.log
STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64 CLOTH=0 HIDEHER=1 EXTRA=0 DIM=1 CONDUCTOR=1 SHOTS=12 C12=-1.15,-1.05,0.02 CDX=0.22 CDY=0.48 CHAND=0.0,0.0,0.06 OUT=/home/claude/train/r3_s12d timeout 2400 python3 scene.py > r3_s12d.log 2>&1
echo "END s12d $(date -u +%H:%M)" >> r3.log
kill -CONT $P
