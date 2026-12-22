# Clear "acting" on top of mocap: pointing with the index finger, a big startle, holding a prop.
# Coordinates are in the character's own space: x = its left(+)/right(-), y = forward is -Y, z = up; scaled by its height.
import bpy, math
from mathutils import Vector, Quaternion, Matrix

def env(f, a, b, c, d):
    if f <= a or f >= d: return 0.0
    if f < b: t = (f - a) / max(1, b - a); return t * t * (3 - 2 * t)
    if f <= c: return 1.0
    t = (d - f) / max(1, d - c); return t * t * (3 - 2 * t)

def height(rig):
    return max((rig.matrix_world @ rig.data.bones[n].tail_local).z for n in ("head", "Head") if n in rig.data.bones)

def _empty(rig, name, local):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e)
    e.empty_display_size = 0.03; e.parent = rig; e.location = Vector(local) * (height(rig) / 1.75)
    return e

def _key_influence(con, keys):
    for fr, v in keys:
        con.influence = v; con.keyframe_insert("influence", frame=fr)

def aim_arm(rig, side, elbow, hand, a, b, c, d, tag="act"):
    """Upper arm aims at the elbow point, forearm at the hand point (rig-local, metres for a 1.75 m person)."""
    s = side
    eo = _empty(rig, "%s_%s_elbow_%s" % (rig.name, tag, s), elbow)
    ho = _empty(rig, "%s_%s_hand_%s" % (rig.name, tag, s), hand)
    for bn, tgt in (("upperarm_" + s, eo), ("lowerarm_" + s, ho)):
        con = rig.pose.bones[bn].constraints.new('DAMPED_TRACK'); con.target = tgt; con.track_axis = 'TRACK_Y'
        con.name = tag + "_aim"
        _key_influence(con, [(a, 0.0), (b, 1.0), (c, 1.0), (d, 0.0)])
    return eo, ho

def look_at(rig, at, a, b, c, d, amount=0.9, tag="look"):
    """Turn the head (face) toward a rig-local point, blended in and out; keeps the face readable over mocap."""
    hb = "head" if "head" in rig.pose.bones else "Head"
    sc = bpy.context.scene; sc.frame_set(a)
    m = (rig.matrix_world @ rig.pose.bones[hb].matrix).to_3x3()
    fwd = (rig.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
    best = max((("TRACK_X", m.col[0]), ("TRACK_NEGATIVE_X", -m.col[0]), ("TRACK_Z", m.col[2]),
                ("TRACK_NEGATIVE_Z", -m.col[2])), key=lambda t: t[1].normalized().dot(fwd))[0]
    t = _empty(rig, "%s_%s_target" % (rig.name, tag), at)
    con = rig.pose.bones[hb].constraints.new('DAMPED_TRACK'); con.target = t; con.track_axis = best; con.name = tag
    _key_influence(con, [(a, 0.0), (b, amount), (c, amount), (d, 0.0)])
    return con

FING = ("index", "middle", "ring", "pinky")

def fingers(rig, side, shape, a, b, c, d):
    """shape: 'point' (index straight, others in a fist), 'open' (spread, palms out), 'grip' (around an object)."""
    curl = {"point": {"index": 0, "middle": 85, "ring": 90, "pinky": 95, "thumb": 35},
            "open": {"index": -5, "middle": -3, "ring": 0, "pinky": 3, "thumb": 0},
            "grip": {"index": 55, "middle": 60, "ring": 62, "pinky": 65, "thumb": 30}}[shape]
    for fn in FING + ("thumb",):
        for i in range(1, 4):
            bn = "%s_%02d_%s" % (fn, i, side)
            if bn not in rig.pose.bones: continue
            pb = rig.pose.bones[bn]; pb.rotation_mode = 'XYZ'
            fc = rig.animation_data.action.fcurves.find('pose.bones["%s"].rotation_euler' % bn, index=0) if hasattr(rig.animation_data.action, "fcurves") else None
            base = fc.evaluate(a) if fc else pb.rotation_euler.x
            tgt = math.radians(curl[fn] * (0.6 if (fn == "thumb" and i == 1) else 1.0))
            for fr, w in ((a, 0), (b, 1), (c, 1), (d, 0)):
                pb.rotation_euler = (base + (tgt - base) * w, 0, 0); pb.keyframe_insert("rotation_euler", frame=fr)

def add_rot(rig, bone, axis, deg, a, b, c, d, f0, f1):
    """Add a rotation (bone-local axis) on top of the baked mocap, faded in/out."""
    pb = rig.pose.bones[bone]
    ax = Vector({"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis[-1]]) * (-1 if axis.startswith("-") else 1)
    sc = bpy.context.scene
    for fr in range(f0, f1 + 1):
        w = env(fr, a, b, c, d)
        if w <= 0: continue
        sc.frame_set(fr)
        pb.rotation_quaternion = pb.rotation_quaternion @ Quaternion(ax, math.radians(deg) * w)
        pb.keyframe_insert("rotation_quaternion", frame=fr)

def shift_body(rig, offset, a, b, c, d, f0, f1):
    """Move the whole body (pelvis) by a rig-local offset, faded in/out (a jump back, a duck)."""
    pel = "pelvis" if "pelvis" in rig.pose.bones else "Hips"
    pb = rig.pose.bones[pel]; sc = bpy.context.scene
    off = rig.matrix_world.to_3x3() @ (Vector(offset) * (height(rig) / 1.75))
    inv = rig.matrix_world.inverted()
    for fr in range(f0, f1 + 1):
        w = env(fr, a, b, c, d)
        if w <= 0: continue
        sc.frame_set(fr)
        m = rig.matrix_world @ pb.matrix; m.translation += off * w
        pb.matrix = inv @ m; pb.keyframe_insert("location", frame=fr)

# ---------- ready-made acts ----------
def point(rig, a, b, c, d, side="r", at=(-0.55, -0.75, 1.42)):
    """Point with the index finger at a spot (rig-local; default: forward and to the character's right, at eye level)."""
    sh = rig.matrix_world.inverted() @ (rig.matrix_world @ rig.pose.bones["upperarm_" + side].head)
    tgt = Vector(at) * (height(rig) / 1.75)
    dirv = (tgt - sh).normalized()
    elbow = (sh + dirv * 0.28 * (height(rig) / 1.75)) * (1.75 / height(rig))
    aim_arm(rig, side, elbow, at, a, b, c, d, tag="point")
    fingers(rig, side, "point", a, b, c, d)
    add_rot(rig, "head", "z" if side == "r" else "-z", 10, a, b, c, d, a, d)

def startle(rig, a, b, c, d, f0, f1):
    """Big, readable fright: jump back and down, hands fly up in front of the face palms out, head and chest pull back."""
    shift_body(rig, (0, 0.12, -0.06), a, b, c, d, f0, f1)
    for s, x in (("l", 0.22), ("r", -0.22)):
        aim_arm(rig, s, (x * 1.5, -0.05, 1.18), (x * 0.9, -0.32, 1.55), a, b, c, d, tag="startle")
        fingers(rig, s, "open", a, b, c, d)
    add_rot(rig, "spine_03", "x", 10, a, b, c, d, f0, f1)
    add_rot(rig, "head", "x", 8, a, b, c, d, f0, f1)
    look_at(rig, (0, -2.0, 1.55), a, b, c, d, tag="startle_look")

def hold_object(rig, obj, side, grab_frame, release_frame=None):
    """From grab_frame the object rides in the hand (Child Of on the hand bone), fingers close around it."""
    sc = bpy.context.scene
    hn = "hand_" + side
    con = obj.constraints.new('CHILD_OF'); con.target = rig; con.subtarget = hn
    sc.frame_set(grab_frame)
    con.inverse_matrix = (rig.matrix_world @ rig.pose.bones[hn].matrix).inverted()
    con.influence = 0.0; con.keyframe_insert("influence", frame=grab_frame - 1)
    con.influence = 1.0; con.keyframe_insert("influence", frame=grab_frame)
    end = release_frame or sc.frame_end
    if release_frame:
        con.keyframe_insert("influence", frame=release_frame - 1)
        con.influence = 0.0; con.keyframe_insert("influence", frame=release_frame)
    fingers(rig, side, "grip", grab_frame - 5, grab_frame, end, end + 6)
    return con

def auto_pickup(rig, size=0.16, side="r", f0=None, f1=None):
    """Find when the hand reaches lowest, put a box (on a small table if the hand stops above the floor)
    exactly under the palm at that moment, and make the hand carry it from then on."""
    sc = bpy.context.scene
    f0 = f0 or sc.frame_start; f1 = f1 or sc.frame_end
    hn = "hand_" + side
    zs = []
    for f in range(f0, f1 + 1):
        sc.frame_set(f); zs.append((f, (rig.matrix_world @ rig.pose.bones[hn].tail).z))
    zmin = min(z for _, z in zs)
    gf = next(f for f, z in zs if z < zmin + 0.03)
    sc.frame_set(gf)
    pb = rig.pose.bones[hn]
    palm = rig.matrix_world @ (pb.head * 0.35 + pb.tail * 0.65)
    c = Vector((palm.x, palm.y, palm.z - size * 0.5 - 0.01))
    bpy.ops.mesh.primitive_cube_add(size=size, location=c); box = bpy.context.object; box.name = "pickup_box"
    bv = box.modifiers.new("bev", 'BEVEL'); bv.width = 0.006; bv.segments = 2
    cm = bpy.data.materials.new("cardboard"); cm.use_nodes = True
    b = cm.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0.55, 0.38, 0.2, 1); b.inputs["Roughness"].default_value = 0.85
    nz = cm.node_tree.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60
    bp = cm.node_tree.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.15
    cm.node_tree.links.new(nz.outputs[0], bp.inputs["Height"]); cm.node_tree.links.new(bp.outputs[0], b.inputs["Normal"])
    box.data.materials.append(cm)
    tz = c.z - size / 2
    if tz > 0.05:
        bpy.ops.mesh.primitive_cube_add(size=1, location=(c.x, c.y, tz / 2)); tb = bpy.context.object; tb.name = "pickup_table"
        tb.scale = (0.5, 0.4, tz); bpy.ops.object.transform_apply(scale=True)
        bv = tb.modifiers.new("bev", 'BEVEL'); bv.width = 0.01; bv.segments = 3
        tm = bpy.data.materials.new("table"); tm.use_nodes = True
        tm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.3, 0.17, 0.08, 1)
        tm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.45
        tb.data.materials.append(tm)
    hold_object(rig, box, side, gf)
    return box, gf
