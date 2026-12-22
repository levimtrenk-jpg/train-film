import bpy, sys
from mathutils import Vector
for r in [o for o in bpy.data.objects if o.type=="ARMATURE"]:
    for bn in ("pelvis","thigh_l","calf_l","foot_l","spine_03","neck_01","head"):
        pb=r.pose.bones[bn]; print("PP",r.name,bn,[round(v,3) for v in r.matrix_world@pb.head],[round(v,3) for v in r.matrix_world@pb.tail])
