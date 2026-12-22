#!/bin/bash
cd /home/claude/train
E="STYLE=real EXPO=-1.3 W=1920 H=1080 SMP=64"
run(){ n=$1; shift; echo "START $n $(date -u +%H:%M)" >> r4.log; env $E "$@" timeout 2700 python3 ${SCRIPT} > r4_$n.log 2>&1; echo "END $n $(date -u +%H:%M) $(grep -a 'PRECHECK' r4_$n.log | tail -1)" >> r4.log; }
SCRIPT=scene.py run s23 CLOTH=1 SCR=0.095 WLOOP=0.1 SHOTS=2,3 OUT=/home/claude/train/r4_s23
SCRIPT=scene.py run s12 CLOTH=0 HIDEHER=1 EXTRA=0 DIM=1 CONDUCTOR=1 SHOTS=12 C12=-1.15,-1.05,0.02 CDX=0.22 CDY=0.48 CHAND=0.0,0.0,0.06 OUT=/home/claude/train/r4_s12
SCRIPT=scene.py run s4 CLOTH=1 SCR=0.095 WLOOP=0.1 NEXT=1 SHOTS=4 OUT=/home/claude/train/r4_s4
SCRIPT=still_street2.py run s5 HDRI=snowy_park_01 HS=0.5 OUT=/home/claude/train/r4_s5
SCRIPT=still_wedding.py run s7 HIMROT=90 HERROT=-40 SKZ=0.1 CAM=-1.7,-4.1,1.6 LENS=40 OUT=/home/claude/train/r4_s7
SCRIPT=still_child.py run k9 MODE=mark HERUNDER=0.05,0.06,0.1 OUT=/home/claude/train/r4_k9
SCRIPT=still_child.py run k8 MODE=steps HERUNDER=0.05,0.06,0.1 OUT=/home/claude/train/r4_k8
SCRIPT=still_bench2.py run s6 SCF=90 SEATZ=0.47 CAM=-2.9,-0.45,-0.45 LENS=35 OUT=/home/claude/train/r4_s6
SCRIPT=still_old.py run s10 HDRI=dresden_station_night FB=0.5 LEAN=17 HIMBEARD=1 OUT=/home/claude/train/r4_s10
SCRIPT=scene.py run s13 CLOTH=0 HIDEHER=1 EXTRA=0 DIM=1 SHOTS=13 OUT=/home/claude/train/r4_s13
SCRIPT=still_platform.py run s14 END=1 OUT=/home/claude/train/r4_s14
echo ALLDONE >> r4.log
