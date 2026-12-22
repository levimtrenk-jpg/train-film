#!/bin/bash
cd /home/claude/train
while pgrep -f "stylize2.py" >/dev/null; do sleep 5; done
for L in feature spider clay woodblock glass lowpoly; do E2=""; [ $L = feature ] && E2="EXPO2=-1.8"; [ $L = clay ] && E2="EXPO2=-1.8"; env $E2 timeout 1200 python3 stylize2.py r10_s4/scene.blend /home/claude/train/q_sty6 $L > q_sty6_$L.log 2>&1; echo "DONE6 $L $(date -u +%H:%M) $(grep -a SAVED q_sty6_$L.log)" >> q.log; done
