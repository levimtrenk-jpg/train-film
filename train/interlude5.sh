#!/bin/bash
cd /home/claude/train
while ! grep -q "START k8 " r3.log; do sleep 5; done
P=$(pgrep -f batch_r3i.sh); kill -STOP $P
while pgrep -f "python3 still_child.py" >/dev/null; do sleep 5; done
echo "START s13e $(date -u +%H:%M)" >> r3.log
STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64 CLOTH=0 HIDEHER=1 EXTRA=0 DIM=1 SHOTS=13 OUT=/home/claude/train/r3_s13e timeout 2400 python3 scene.py > r3_s13e.log 2>&1
echo "END s13e $(date -u +%H:%M)" >> r3.log
echo "START k9b $(date -u +%H:%M)" >> r3.log
STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64 MODE=mark OUT=/home/claude/train/r3_k9b timeout 2400 python3 still_child.py > r3_k9b.log 2>&1
echo "END k9b $(date -u +%H:%M)" >> r3.log
echo "START s7k $(date -u +%H:%M)" >> r3.log
STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64 HERROT=-40 SKZ=0.1 CAM=-1.7,-4.1,1.6 LENS=40 OUT=/home/claude/train/r3_s7k timeout 2400 python3 still_wedding.py > r3_s7k.log 2>&1
echo "END s7k $(date -u +%H:%M)" >> r3.log
kill -CONT $P
