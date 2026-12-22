#!/bin/bash
cd /home/claude/train
while ! grep -q ALLDONE12 r12.log 2>/dev/null; do sleep 20; done
echo "START s14d $(date -u +%H:%M)" >> r13.log
env STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64 HIMHAIR=new END=1 OUT=/home/claude/train/r13_s14d timeout 2400 python3 still_platform.py > r13_s14d.log 2>&1
echo "END s14d $(date -u +%H:%M)" >> r13.log; echo ALLDONE13 >> r13.log
