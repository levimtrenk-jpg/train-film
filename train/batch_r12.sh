#!/bin/bash
cd /home/claude/train
while ! grep -q ALLDONE11 r11.log 2>/dev/null; do sleep 20; done
E="STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64 HIMHAIR=new"
echo "START s12q $(date -u +%H:%M)" >> r12.log
env $E CLOTH=0 HIDEHER=1 EXTRA=0 DIM=1 CONDUCTOR=1 SHOTS=12 C12=-1.15,-1.05,0.02 CHAND=0.0,0.0,0.015 SKBUMP=0.16 CLEAN=6 OUT=/home/claude/train/r12_s12q timeout 2400 python3 scene.py > r12_s12q.log 2>&1
echo "END s12q $(date -u +%H:%M) $(grep -a 'PRECHECK' r12_s12q.log | tail -1)" >> r12.log
echo ALLDONE12 >> r12.log
