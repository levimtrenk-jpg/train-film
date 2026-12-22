#!/bin/bash
cd /home/claude/train
BLEND=r9_s23/scene.blend OUT=rb_s23 timeout 1800 python3 rebag_auto.py 2 > rb_s23.log 2>&1; echo "RB s23 $(date -u +%H:%M) $(grep -a CAM_DONE rb_s23.log|tail -1)" >> rb2.log
BLEND=r9_s4/scene.blend OUT=rb_s4 timeout 1800 python3 rebag_auto.py 4 > rb_s4.log 2>&1; echo "RB s4 $(date -u +%H:%M) $(grep -a CAM_DONE rb_s4.log|tail -1)" >> rb2.log
echo RBDONE >> rb2.log
