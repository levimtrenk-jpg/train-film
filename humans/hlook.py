# Lookdev render of a character .blend.  usage: python3 hlook.py BLEND OUT.png MODE(full|face) RES SMP [ANGLE]
import sys, math, bpy
def HEAD(rig):
    return "head" if "head" in rig.data.bones else "Head"
from mathutils import Vector
blend, out, mode, res, smp = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
ang = float(sys.argv[6]) if len(sys.argv) > 6 else 20.0
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
body = [o for o in bpy.data.objects if o.name.endswith(".body")][0]
rig = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
# relaxed arms (cmu_mb rest is T-pose)
pb = rig.pose.bones
def rot(b, x=0, y=0, z=0):
    if b in pb:
        pb[b].rotation_mode = 'XYZ'; pb[b].rotation_euler = (math.radians(x), math.radians(y), math.radians(z))
import os
pose = os.environ.get("POSE", "relaxed")
# EXPR="jawOpen=0.5,eyeWideLeft=1" sets face shape keys (faceunits01) on every mesh that has them
for kv in filter(None, os.environ.get("EXPR", "").split(",")):
    k, v = kv.split("=")
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.data.shape_keys and k in o.data.shape_keys.key_blocks:
            o.data.shape_keys.key_blocks[k].value = float(v)
if pose == "relaxed":
    rot("LeftArm", 0, 0, -68); rot("RightArm", 0, 0, 68)
    rot("LeftForeArm", 0, 0, -12); rot("RightForeArm", 0, 0, 12)
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
ev = body.evaluated_get(dg)
zs = [(ev.matrix_world @ v.co).z for v in ev.data.vertices]
H = max(zs); print("HEIGHT", round(H, 3))
# backdrop
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
fl = bpy.context.object
bpy.ops.object.modifier_add(type='BEVEL')
m = bpy.data.materials.new("bg"); m.use_nodes = True
bs = m.node_tree.nodes["Principled BSDF"]; bs.inputs["Base Color"].default_value = (0.22, 0.21, 0.2, 1); bs.inputs["Roughness"].default_value = 0.8
fl.data.materials.append(m)
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 8, 10), rotation=(math.radians(90), 0, 0))
bpy.context.object.data.materials.append(m)
# lights: strong side key, top light, soft fill, rim, small eye catchlight near camera
def area(name, loc, en, size, col=(1, 1, 1), aim=None):
    l = bpy.data.lights.new(name, 'AREA'); l.energy = en; l.size = size; l.color = col
    o = bpy.data.objects.new(name, l); sc.collection.objects.link(o); o.location = loc
    d = (aim or Vector((0, 0, H * 0.6))) - Vector(loc); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return o
area("key", (-2.6, -1.6, H * 1.45), 420, 0.9, (1, 0.93, 0.84))
area("top", (0.3, 0.6, H * 2.3), 220, 1.2, (0.95, 0.97, 1.0))
area("fill", (3.2, -2.6, H * 0.8), 45, 3.5, (0.86, 0.92, 1.0))
area("rim", (1.8, 2.6, H * 1.5), 380, 0.7, (1, 0.96, 0.9))
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.03, 0.032, 0.036, 1)
# camera
cd = bpy.data.cameras.new("cam"); cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
a = math.radians(ang)
if mode == "face":
    hb = rig.matrix_world @ rig.pose.bones[HEAD(rig)].matrix
    hl = rig.pose.bones[HEAD(rig)].length
    tgt = hb @ Vector((0, hl * (0.45 if HEAD(rig) == "Head" else 0.42), 0)); tgt.y -= 0.02
    cd.lens = 85; dist = 1.0
    # face direction from the eyes (deformed eye meshes) to the head pivot
    eyes = [o for o in bpy.data.objects if o.parent == rig and ("high-poly" in o.name or "low-poly" in o.name)]
    dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for e in eyes:
        me_ = e.evaluated_get(dg).to_mesh(); pts += [e.matrix_world @ v.co for v in me_.vertices]; e.evaluated_get(dg).to_mesh_clear()
    npos = sum(pts, Vector()) / len(pts)
    fw = npos - hb.translation; fw.z = 0; fw.normalize()
    tgt = Vector((tgt.x, tgt.y, tgt.z))
    a = a + math.atan2(fw.x, -fw.y)
    a = a + math.atan2(-(hb.to_3x3().col[2]).x, -(hb.to_3x3().col[2]).y) * 0 
elif mode == "bust":
    hb = rig.matrix_world @ rig.pose.bones[HEAD(rig)].matrix
    cd.lens = 50; tgt = hb.translation - Vector((0, 0, 0.12)); dist = 1.5
else:
    cd.lens = 50; tgt = Vector((0, 0, H * 0.52)); dist = H * 2.15
cam.location = tgt + Vector((math.sin(a) * dist, -math.cos(a) * dist, (0.03 if mode == 'full' else 0.02) * dist))
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
if mode == "face":
    area("catch", tuple(cam.location + Vector((0.15, 0.05, 0.25))), 6, 0.25, (1, 1, 1), aim=tgt)
cd.dof.use_dof = True; cd.dof.focus_distance = dist; cd.dof.aperture_fstop = 2.8 if mode == "face" else 5.6
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = smp; sc.cycles.use_denoising = True
sc.render.resolution_x = res * 9 // 16 if mode == "full" else (res if mode == "bust" else res * 4 // 5); sc.render.resolution_y = res
sc.view_settings.view_transform = 'AgX'
sc.view_settings.exposure = -0.3
for lk in ('AgX - Medium High Contrast', 'AgX - Base Contrast', 'Medium High Contrast'):
    try:
        sc.view_settings.look = lk; break
    except Exception: pass
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
