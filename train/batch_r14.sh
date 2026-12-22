#!/bin/bash
cd /home/claude/train
while ! grep -q ALLDONE13 r13.log 2>/dev/null; do sleep 20; done
E="STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64 HIMHAIR=new"
run(){ n=$1; s=$2; shift 2; echo "START $n $(date -u +%H:%M)" >> r14.log; env $E "$@" timeout 2700 python3 $s > r14_$n.log 2>&1; echo "END $n $(date -u +%H:%M) $(grep -a 'PRECHECK' r14_$n.log | tail -1)" >> r14.log; }
run s6 still_bench2.py SCF=90 SEATZ=0.47 CAM=-2.9,-0.45,-0.45 LENS=35 OUT=/home/claude/train/r14_s6
run s10 still_old.py HDRI=dresden_station_night FB=0.5 LEAN=17 HIMBEARD=1 OUT=/home/claude/train/r14_s10
run s5 still_street2.py HDRI=snowy_park_01 HS=0.5 OUT=/home/claude/train/r14_s5
echo ALLDONE14 >> r14.log
