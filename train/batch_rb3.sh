#!/bin/bash
cd /home/claude/train
while ! grep -q RBDONE rb2.log; do sleep 15; done
BLEND=r9_s23/scene.blend OUT=rb3_s23 timeout 1800 python3 rebag_auto.py 2 > rb3_s23.log 2>&1; echo "RB3 s23 $(date -u +%H:%M) $(grep -a CAM_DONE rb3_s23.log|tail -1)" >> rb3.log
BLEND=r9_s4/scene.blend OUT=rb3_s4 timeout 1800 python3 rebag_auto.py 4 > rb3_s4.log 2>&1; echo "RB3 s4 $(date -u +%H:%M) $(grep -a CAM_DONE rb3_s4.log|tail -1)" >> rb3.log
echo RB3DONE >> rb3.log
