#!/bin/bash
cd /home/claude/train
for L in anime water noir pencil paper; do timeout 1200 python3 stylize2.py r10_s4/scene.blend /home/claude/train/q_sty5 $L > q_sty5_$L.log 2>&1; echo "DONE5 $L $(date -u +%H:%M) $(grep -a SAVED q_sty5_$L.log)" >> q.log; done
