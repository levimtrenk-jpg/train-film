import bpy, sys, os
from mathutils import Vector
from bpy_extras.view3d_utils import region_2d_to_vector_3d
bpy.ops.wm.open_mainfile(filepath="/home/claude/train/r10_s23/scene.blend")
sc = bpy.context.scene
cam = [o for o in bpy.data.objects if o.type == "CAMERA" and int(round(o.data.lens)) == 52][0]
sc.camera = cam
dg = bpy.context.evaluated_depsgraph_get()
fr = cam.data.view_frame(scene=sc)  # 4 corners in camera space: tr, br, bl, tl
for (u, v) in ((0.489, 0.701), (0.487, 0.695), (0.491, 0.708)):
    tl, tr, br, bl = fr[3], fr[0], fr[1], fr[2]
    top = tl.lerp(tr, u); bot = bl.lerp(br, u); p = top.lerp(bot, v)
    d = (cam.matrix_world.to_3x3() @ p).normalized(); o = cam.matrix_world.translation
    hit, loc, nrm, idx, ob, mat = sc.ray_cast(dg, o, d)
    print("SPOT", u, v, hit, ob.name if hit else None, tuple(round(c, 3) for c in loc) if hit else None)
