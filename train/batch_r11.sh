#!/bin/bash
cd /home/claude/train
while ! grep -q ALLDONE10 r10.log; do sleep 20; done
E="STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64 HERUNDER=off HIMHAIR=new"
run(){ n=$1; s=$2; shift 2; echo "START $n $(date -u +%H:%M)" >> r11.log; env $E "$@" timeout 2700 python3 $s > r11_$n.log 2>&1; echo "END $n $(date -u +%H:%M) $(grep -a 'PRECHECK' r11_$n.log | tail -1)" >> r11.log; }
run k9q still_child.py MODE=mark DADARM=r OUT=/home/claude/train/r11_k9q
run k8q still_child.py MODE=steps OUT=/home/claude/train/r11_k8q
run wed still_wedding.py SMP=48 HIMROT=90 HERROT=-40 SKZ=0.1 CAM=-1.7,-4.1,1.6 LENS=40 GUESTN=2 OUT=/home/claude/train/r11_wed
echo ALLDONE11 >> r11.log
