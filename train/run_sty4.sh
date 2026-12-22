#!/bin/bash
cd /home/claude/train
for L in water pencil paper noir; do timeout 1200 python3 stylize2.py r10_s4/scene.blend /home/claude/train/q_sty4 $L > q_sty4_$L.log 2>&1; echo "DONE $L $(date -u +%H:%M) $(grep -a SAVED q_sty4_$L.log)" >> q.log; done
