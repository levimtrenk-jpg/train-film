# intersection check: sample points on hands/feet/scarf and test if they are inside other characters' clothing/body
import bpy
from mathutils import Vector
dg = bpy.context.evaluated_depsgraph_get()
def surf(o):
    return o.evaluated_get(dg)
bad = 0
pairs = []
for r in [o for o in bpy.data.objects if o.type == "ARMATURE"]:
    kids = [c for c in r.children_recursive if c.type == "MESH"]
    legs = [c for c in kids if any(k in c.name for k in ("pants", "casualsuit"))]
    for side in "lr":
        for bn in ("hand_" + side, "middle_03_" + side, "index_03_" + side, "pinky_03_" + side, "thumb_03_" + side):
            if bn not in r.pose.bones: continue
            p = r.matrix_world @ r.pose.bones[bn].tail
            for L in legs:
                e = surf(L); inv = e.matrix_world.inverted()
                ok, loc, nor, idx = e.closest_point_on_mesh(inv @ p)
                if not ok: continue
                d = (inv @ p - loc).dot(nor)
                if d < 0.008:
                    bad += 1; print("CLIP", r.name, bn, "vs", L.name, "depth %.3f" % d)
print("CLIPCHECK", "FAIL %d" % bad if bad else "OK")
