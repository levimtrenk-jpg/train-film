"""Realistic people from the approved humans library (bunker3d humans/: MakeHuman CC0 + CMU mocap).
Clothes are toned down to period-looking dark wool (desaturated, darker, rougher). Hands can be
placed with IK targets (e.g. on a violin neck and a bow)."""
import os, sys, math, bpy
from mathutils import Vector
HUM = os.environ.get("HUMANS", "/home/claude/b3d/humans")
sys.path.insert(0, HUM)
from lib import link
POSES = {"stand": ("82_08.bvh", 30), "wait": ("40_10.bvh", 200), "sad": ("79_71.bvh", 200),
         "walk": ("16_15.bvh", 60), "walk2": ("16_15.bvh", 160), "sit": ("13_01.bvh", 1900)}
# animated versions (v2): clip, first source frame, playback speed (1 = real time; walks a bit slow, documentary)
ANIM = {"stand": ("82_08.bvh", 30), "wait": ("40_10.bvh", 200), "sad": ("79_71.bvh", 200),
        "walk": ("16_15.bvh", 12), "walk2": ("16_15.bvh", 12)}
NFR = int(round(float(os.environ.get("DUR", "0")) * int(os.environ.get("FPS", "30"))))
OK = os.path.exists(os.path.join(HUM, "lib", "man.blend"))


def _h(s):
    return sum((i + 1) * ord(c) for i, c in enumerate(s))


def have(who):
    return os.path.exists(os.path.join(HUM, "lib", who + ".blend"))


CLOTH_KEYS = ("suit", "sweater", "jeans", "shirt", "tshirt", "dress", "pants", "short", "casual", "skirt", "jacket",
              "worksuit", "top", "trouser")


def _swap_clothes(rig, mat):
    for o in rig.children_recursive:
        if o.type != "MESH":
            continue
        for slot in o.material_slots:
            n = (slot.material.name if slot.material else "").lower()
            if any(k in n for k in CLOTH_KEYS) and "shoe" not in n:
                slot.material = mat


def _tone_clothes(rig, sat=0.15, val=0.32, tint=(1.0, 0.95, 0.88)):
    seen = set()
    for o in rig.children_recursive:
        if o.type != "MESH":
            continue
        for slot in o.material_slots:
            m = slot.material
            if not m or m in seen or not m.use_nodes:
                continue
            seen.add(m)
            n = m.name.lower()
            if any(k in n for k in ("body", "eye", "teeth", "tongue", "hair", "brow", "lash", "high-poly")):
                continue
            nt = m.node_tree
            for b in [x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"]:
                inp = b.inputs["Base Color"]
                if inp.is_linked:
                    src = inp.links[0].from_socket
                    hs = nt.nodes.new("ShaderNodeHueSaturation")
                    hs.inputs["Saturation"].default_value = sat
                    hs.inputs["Value"].default_value = val
                    nt.links.new(src, hs.inputs["Color"])
                    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
                    mx.inputs[0].default_value = 1.0
                    nt.links.new(hs.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (*tint, 1)
                    nt.links.new(mx.outputs[2], inp)
                else:
                    c = inp.default_value
                    g = (c[0] + c[1] + c[2]) / 3
                    inp.default_value = (g * val * tint[0], g * val * tint[1], g * val * tint[2], 1)
                if not b.inputs["Roughness"].is_linked:
                    b.inputs["Roughness"].default_value = max(0.75, b.inputs["Roughness"].default_value)


def person(who="man", loc=(0, 0, 0), yaw=0.0, pose="stand", suffix=None, scale=1.0, tone=True, tint=(1.0, 0.95, 0.88),
           val=0.32, clothes=None, still=False, phase=0.0, speed=1.0):
    """Returns the rig, or None when the library is missing (caller falls back to a silhouette)."""
    if not have(who):
        who = "man" if have("man") else None
    if who is None:
        return None
    import hload
    # the mocap retarget orients the body in world space, so pose at the origin facing -y, then turn and move the rig
    rig = hload.load_character(who, lib=os.path.join(HUM, "lib"), location=(0, 0, 0), yaw=0.0, scale=scale,
                               suffix=suffix)
    f, src = POSES.get(pose, POSES["stand"])
    animated = NFR > 0 and pose in ANIM and not still
    if animated:
        import hmotion
        af, a0 = ANIM[pose]
        if pose.startswith("walk"):
            # the walk clip is 460 source frames; slow it (down to 0.72x) so it covers the whole shot
            fps = max(30.0, min(42.0, 30.0 * (NFR + 2) / 112.0)) * speed
            hmotion.apply_bvh(rig, os.path.join(HUM, "mocap", af), frame_start=0, fps=fps, src_start=a0,
                              src_end=470)
        else:
            fps = 30.0 / speed
            a0 = a0 + int(phase * 120)
            hmotion.apply_bvh(rig, os.path.join(HUM, "mocap", af), frame_start=0, fps=fps, src_start=a0,
                              src_end=a0 + int((NFR + 4) * 120 / fps) + 8)
    else:
        hload.hold(rig, os.path.join(HUM, "mocap", f), src)
    bpy.context.scene.frame_set(1)
    if rig.animation_data and rig.animation_data.action:
        for fc in list(rig.animation_data.action.fcurves) if hasattr(rig.animation_data.action, "fcurves") else []:
            if fc.data_path in ("location", "rotation_euler", "rotation_quaternion", "scale"):
                rig.animation_data.action.fcurves.remove(fc)
    rig.rotation_euler = (0, 0, yaw)
    rig.location = loc
    if tone:
        _tone_clothes(rig, val=val, tint=tint)
    if clothes is not None:
        _swap_clothes(rig, clothes)
    bpy.context.scene.frame_set(1)
    return rig


def reach(rig, bone, target, pole=None, chain=2, name=None):
    """IK: put the end of `bone` (e.g. lowerarm_l -> hand) at world point `target`."""
    e = link(bpy.data.objects.new(name or (rig.name + "_" + bone + "_t"), None))
    e.location = target
    c = rig.pose.bones[bone].constraints.new("IK")
    c.target = e
    c.chain_count = chain
    if pole is not None:
        p = link(bpy.data.objects.new((name or bone) + "_pole", None))
        p.location = pole
        c.pole_target = p
        c.pole_angle = math.radians(-90)
    return e


def turn_head(rig, pitch=0.0, yaw=0.0, roll=0.0):
    pb = rig.pose.bones["head"]
    pb.rotation_mode = "XYZ"
    pb.rotation_euler = (math.radians(pitch), math.radians(yaw), math.radians(roll))


def _rig_frame(rig):
    from mathutils import Matrix
    return Matrix.Rotation(rig.rotation_euler.z, 3, "Z")


def play_violin(rig, name="pv", vscale=1.0, roll=16.0, aim=42.0, lift=6.0, bow_at=0.58, chin=(0.085, -0.03, -0.13),
                bow_angle=0.0, head=(18, 10, 18), **vkw):
    """Put a violin under the left jaw of a standing/sitting rig, the bow on the strings and both hands on them (IK)."""
    from mathutils import Matrix, Vector
    from violin import make_violin, make_bow
    bpy.context.view_layer.update()
    R = _rig_frame(rig)
    def bw(b):
        return rig.matrix_world @ rig.pose.bones[b].head
    up = Vector((0, 0, 1))
    left = bw("upperarm_l") - bw("upperarm_r"); left.z = 0
    if left.length < 1e-4:
        left = R @ Vector((1, 0, 0))
    left.normalize()
    fwd = left.cross(up).normalized()      # the way the chest actually faces in this pose
    a, l = math.radians(aim), math.radians(lift)
    vy = (fwd * math.cos(a) + left * math.sin(a)) * math.cos(l) + up * math.sin(l)
    vy.normalize()
    vz = (up - vy * up.dot(vy)).normalized()
    vz = Matrix.Rotation(math.radians(roll), 3, vy) @ vz
    vx = vy.cross(vz).normalized()
    rot = Matrix((vx, vy, vz)).transposed()
    v = make_violin(name, **vkw)
    rib_h = 0.031
    chinrest = Vector((-0.040, -0.150, rib_h + 0.020)) * vscale
    hd = bw("head")
    target = hd + fwd * chin[1] * -1 + left * chin[0] + up * chin[2]
    loc = target - rot @ chinrest
    v.matrix_world = Matrix.Translation(loc) @ rot.to_4x4() @ Matrix.Scale(vscale, 4)
    # bow: its +y runs toward the violin's -x (frog on the player's right), hair on the strings
    b = make_bow(name + "_bow")
    rb = Matrix((Vector((0, 1, 0)), Vector((-1, 0, 0)), Vector((0, 0, 1)))).transposed()   # columns: vy, -vx, vz
    rb = Matrix.Rotation(math.radians(bow_angle), 3, "Z") @ rb
    contact = Vector((0.0, 0.012, rib_h + 0.043))
    pb = Vector((0.0, bow_at * 0.73, 0.004 + 0.012 * bow_at))
    b.parent = v
    b.matrix_basis = Matrix.Translation(contact - rb @ pb) @ rb.to_4x4()
    bpy.context.view_layer.update()
    sl, sr = bw("upperarm_l"), bw("upperarm_r")
    neck = v.matrix_world @ Vector((0.006, 0.265, 0.018))
    frog = b.matrix_world @ Vector((0.0, 0.06, 0.0))
    lt = reach(rig, "lowerarm_l", neck, pole=sl - up * 0.6 + fwd * 0.05 - left * 0.25, name=name + "_lt")
    rt = reach(rig, "lowerarm_r", frog, pole=sr - up * 0.45 - left * 0.45 + fwd * 0.05, name=name + "_rt")
    turn_head(rig, *head)
    hand_shape(rig, "l", 0.85)     # left hand closes round the neck, fingers over the strings
    hand_shape(rig, "r", 0.5)      # right hand: the soft round bow hold
    bpy.context.view_layer.update()
    if NFR > 0:
        # the violin rides on the player's neck, the hands ride on the violin and the bow, so a moving body stays one piece
        keep_world(lt, v); keep_world(rt, b)
        for c in rig.pose.bones["lowerarm_l"].constraints[-1:] + rig.pose.bones["lowerarm_r"].constraints[-1:]:
            if c.pole_target:
                keep_world(c.pole_target, rig)
        keep_world(v, rig, "neck_01" if "neck_01" in rig.pose.bones else None)
        bow_strokes(v, b, rb, period=2.4 + 0.5 * (_h(name) % 3), seed=_h(name) % 7)
        alive(rig, seed=_h(name) % 97, sway=1.3)
    return v, b


def alive(rig, seed=1, sway=1.0, blink=True, breathe=True):
    """Small life on a held pose (players, sitters): slow sway of the spine, breathing, blinks."""
    if NFR <= 0:
        return
    import random as _r
    from mathutils import Quaternion
    rr = _r.Random(seed)
    sc = bpy.context.scene
    ph = [rr.uniform(0, 6.28) for _ in range(4)]
    base = {}
    sc.frame_set(1)
    for bn in ("spine_02", "spine_03", "neck_01"):
        if bn in rig.pose.bones:
            pb = rig.pose.bones[bn]; pb.rotation_mode = "QUATERNION"
            base[bn] = pb.rotation_quaternion.copy()
    for fr in range(0, NFR + 1, 3):
        t = fr / 30.0
        for i, bn in enumerate(base):
            pb = rig.pose.bones[bn]
            k = (1.0, 0.8, 0.6)[i] * sway
            q = Quaternion((1, 0, 0), math.radians(k * (1.6 * math.sin(t * 1.25 + ph[0]) + (0.6 * math.sin(t * 2.6) if breathe else 0))))
            q = Quaternion((0, 0, 1), math.radians(k * 2.4 * math.sin(t * 0.7 + ph[1]))) @ q
            q = Quaternion((0, 1, 0), math.radians(k * 1.2 * math.sin(t * 0.9 + ph[2]))) @ q
            pb.rotation_quaternion = base[bn] @ q
            pb.keyframe_insert("rotation_quaternion", frame=fr)
    if blink:
        blinks(rig, seed)


def blinks(rig, seed=1):
    if NFR <= 0:
        return
    try:
        import hface
        if hface.meshes(rig):
            hface.blinks(rig, 0, NFR, seed=seed)
    except Exception as e:
        print("blinks skipped", e)


def bow_strokes(v, b, rb, period=2.6, amp=(-0.22, 0.18), seed=0):
    """Real bowing: the bow slides along its own axis on the strings (down-bow, up-bow), easing at each turn."""
    if NFR <= 0:
        return
    from mathutils import Vector
    ax = rb @ Vector((0, 1, 0))
    base = b.location.copy()
    lo, hi = amp
    for fr in range(0, NFR + 1, 2):
        t = fr / 30.0 + seed * 0.37
        u = 0.5 - 0.5 * math.cos(2 * math.pi * t / period)       # 0..1..0, slows at the turns like a real bow change
        b.location = base + ax * (lo + (hi - lo) * u)
        b.keyframe_insert("location", frame=fr)


def keep_world(o, parent, bone=None):
    mw = o.matrix_world.copy()
    o.parent = parent
    if bone:
        o.parent_type = "BONE"; o.parent_bone = bone
    bpy.context.view_layer.update()
    o.matrix_world = mw


def hand_shape(rig, side, grip):
    """Curl one hand's fingers (0 relaxed .. 1 closed), held for the whole shot."""
    base = {"index": (10, 14, 10), "middle": (13, 17, 12), "ring": (16, 20, 14), "pinky": (20, 24, 16), "thumb": (8, 10, 8)}
    for fn, angs in base.items():
        for i, a in enumerate(angs):
            bn = "%s_%02d_%s" % (fn, i + 1, side)
            if bn not in rig.pose.bones:
                continue
            pb = rig.pose.bones[bn]; pb.rotation_mode = "XYZ"
            k = (25 if i == 0 else 35) if fn == "thumb" else (55 if i == 0 else 70)
            pb.rotation_euler = (math.radians(a + grip * k), 0, 0)
            for fr in sorted({0, 1, max(1, NFR)}):
                pb.keyframe_insert("rotation_euler", frame=fr)
