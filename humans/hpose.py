# Put a built character into one mocap frame (still) and save.  usage: python3 hpose.py IN.blend BVH FRAME OUT.blend
import sys, os, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hmotion
src, bvh, fr, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
bpy.ops.wm.open_mainfile(filepath=src)
rig = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
hmotion.hold_pose(rig, bvh, fr, 1)
bpy.context.scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=out)
