import sys, os
os.environ["HUMANS"]="/home/claude/b3d/humans"
sys.path.insert(0,"/home/claude/anim-engine/films/violin")
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
import people
for who in ("man","woman"):
    rig=people.person(who, loc=(0,0,0), yaw=0, pose="sit", suffix=who)
    bpy.context.view_layer.update()
    for b in ("pelvis","head","hand_l","hand_r","thigh_l","calf_l","foot_l","neck_01","spine_03"):
        if b in rig.pose.bones:
            pb=rig.pose.bones[b]; print(who,b,[round(v,3) for v in rig.matrix_world@pb.head],[round(v,3) for v in rig.matrix_world@pb.tail])
    print(who, [o.name for o in rig.children][:20])
    rig.location.x += 3
