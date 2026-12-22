# Drop a finished character into any scene.
#   import sys; sys.path.insert(0, "<repo>/humans"); import hload, hmotion
#   rig = hload.load_character("man", lib="<dir with man.blend>", location=(0, 0, 0), yaw=0)
#   end = hmotion.apply_bvh(rig, "<repo>/humans/mocap/16_15.bvh", frame_start=1, src_start=12, src_end=412)
import bpy, os, math
from mathutils import Matrix

def load_character(name, lib, location=(0, 0, 0), yaw=0.0, scale=1.0, suffix=None):
    path = os.path.join(lib, name + ".blend")
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.objects = [n for n in src.objects]
    rig = None
    col = bpy.data.collections.new((suffix or name) + "_char")
    bpy.context.scene.collection.children.link(col)
    for o in dst.objects:
        if o is None: continue
        col.objects.link(o)
        if o.type == 'ARMATURE': rig = o
        if suffix: o.name = o.name.replace(name, suffix, 1)
    rig.location = location
    rig.rotation_euler = (0, 0, math.radians(yaw))
    rig.scale = (scale, scale, scale)
    if rig.animation_data: rig.animation_data.action = None
    for pb in rig.pose.bones: pb.matrix_basis = Matrix()
    # brand logos printed on some MakeHuman clothes textures: swap in the cleaned copies from humans/tex
    tex = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tex")
    for o in col.objects:
        for ms in getattr(o, "material_slots", []):
            m = ms.material
            if not m or not m.node_tree: continue
            for nd in m.node_tree.nodes:
                if nd.type == 'TEX_IMAGE' and nd.image:
                    base = nd.image.name.split(".png")[0]
                    clean = os.path.join(tex, base + "_clean.png")
                    if os.path.exists(clean): nd.image = bpy.data.images.load(clean, check_existing=True)
    bpy.context.view_layer.update()
    return rig

def hold(rig, bvh, src_frame, frame=1):
    """A still pose taken from one mocap frame (skip frames < 10: CMU frame 0 is a T-pose)."""
    import hmotion
    return hmotion.hold_pose(rig, bvh, src_frame, frame)
