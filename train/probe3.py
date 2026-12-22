import os, sys, math
os.environ["HUMANS"]="/home/claude/b3d/humans"
sys.path.insert(0,"/home/claude/anim-engine/films/violin")
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
sys.path.insert(0, os.environ["HUMANS"])
import hload, hmotion
rig=hload.load_character("woman", lib="/home/claude/b3d/humans/lib", location=(0,0,0))
for fr in range(1700, 3400, 100):
    hload.hold(rig, "/home/claude/b3d/humans/mocap/13_01.bvh", fr)
    bpy.context.scene.frame_set(1); bpy.context.view_layer.update()
    P=lambda b,t=False: rig.matrix_world @ (rig.pose.bones[b].tail if t else rig.pose.bones[b].head)
    ul,ur=P("upperarm_l"),P("upperarm_r"); pel=P("pelvis"); sp=P("spine_03",True); hd=P("head"); ht=P("head",True)
    tilt=math.degrees(math.atan2(math.hypot(sp.x-pel.x, sp.y-pel.y), sp.z-pel.z))
    sh=(ul.z-ur.z)*100
    yaw=math.degrees(math.atan2(ul.y-ur.y, ul.x-ur.x))
    hp=math.degrees(math.atan2(ht.y-hd.y, ht.z-hd.z))
    print(fr, "pelz %.2f"%pel.z, "spine_tilt %.0f"%tilt, "shoulder_dz_cm %.1f"%sh, "shoulder_yaw %.0f"%yaw, "head_pitch %.0f"%hp, "knee_y %.2f"%P("calf_l").y)
