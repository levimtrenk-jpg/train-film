for st in anime clay diorama; do
  STYLE=$st EXPO=-1.3 W=1920 H=1080 SMP=64 OUT=/home/claude/train/v2_$st python3 scene.py > v2_$st.log 2>&1
done
echo ALLDONE > runall.done
