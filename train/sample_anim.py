"""10 s sample animation laid onto a built still (story-v3 dream language: the camera starts to move, slow dolly; life in the faces).
Shot 04: they sit side by side on the train. Beats (24 fps, 240 frames):
  1-70    she reads (head down to her book), he glances at her; slow dolly in all along
  70-96   she lifts her head and turns to him
  96-240  they hold the look; she smiles a little (sculpted smile eases in), blinks, his small nod
Head aims are computed from the eyes, so no axis guessing (sign-safe)."""
import bpy, os, math
from mathutils import Vector, Matrix

FPS = 24


def _eyes(rn):
    e = [o for o in bpy.data.objects if o.name.startswith(rn + "_eyeball")]
    if len(e) < 2: return None
    return (e[0].matrix_world.translation + e[1].matrix_world.translation) / 2


def _aim(rig, bone, target, amount=1.0):
    """rotate `bone` (pose) so the eye line points toward target; returns nothing, sets pb.matrix."""
    bpy.context.view_layer.update()
    pb = rig.pose.bones[bone]; ec = _eyes(rig.name)
    if ec is None: return
    piv = rig.matrix_world @ pb.head
    cur = (ec - piv).normalized(); want = (Vector(target) - piv).normalized()
    q = cur.rotation_difference(want)
    q = Matrix.Identity(3).to_quaternion().slerp(q, amount)
    Mi = rig.matrix_world.inverted(); R = (Mi.to_3x3() @ q.to_matrix() @ rig.matrix_world.to_3x3()).to_4x4()
    h = pb.head.copy(); pb.matrix = Matrix.Translation(h) @ R @ Matrix.Translation(-h) @ pb.matrix


def _key_head(rig, frames_targets, bone="head", amount=0.8):
    # the stills aim heads with DAMPED_TRACK constraints at a shared empty (dreamlib.look): animate that empty when present
    # (r43 sample: rotation keys under the constraint did nothing, she never looked down at her book)
    cons = [c for b in ("head", "neck_01", "spine_03") if b in rig.pose.bones for c in rig.pose.bones[b].constraints if c.type == "DAMPED_TRACK" and c.target]
    if cons:
        t = cons[0].target; p0 = t.location.copy()
        for fr, tgt in frames_targets:
            t.location = Vector(tgt) if tgt is not None else p0; t.keyframe_insert("location", frame=fr)
        t.location = p0; _ease(t); print("LOOKANIM", rig.name, t.name, len(frames_targets)); return
    pb = rig.pose.bones[bone]; pb.rotation_mode = "QUATERNION"
    base = pb.rotation_quaternion.copy()
    for fr, tgt in frames_targets:
        pb.rotation_quaternion = base; bpy.context.view_layer.update()
        if tgt is not None: _aim(rig, bone, tgt, amount)
        pb.keyframe_insert("rotation_quaternion", frame=fr)
    pb.rotation_quaternion = base


def _ease(action_owner):
    ad = action_owner.animation_data
    if not ad or not ad.action: return
    for fc in getattr(ad.action, "fcurves", []):
        for k in fc.keyframe_points: k.interpolation = "BEZIER"; k.easing = "AUTO"


def _blinks(body, frames):
    kb = body.data.shape_keys.key_blocks if body and body.data.shape_keys else None
    if not kb: return
    for nm in ("eyeBlinkLeft", "eyeBlinkRight"):
        if nm not in kb: continue
        k = kb[nm]; v0 = k.value
        for f in frames:   # a real blink: ~4 frames closing, ~5 opening (refs: 100-150 ms down, a little slower up)
            for df, v in ((-1, v0), (2, 1.0), (3, 1.0), (7, v0)):
                k.value = v; k.keyframe_insert("value", frame=f + df)
        k.value = v0


def _hair_follow_head():
    """the anime hair masses are baked meshes parented to the rig object, so a head turn left the hair behind. For a moving
    shot every hair piece (mass, locks, scalp cap, tails, ties) rides on the head bone, world placement kept."""
    bpy.context.view_layer.update(); n = 0
    for o in list(bpy.data.objects):
        nm = o.name
        rn = "her" if nm.startswith("her") else "him" if nm.startswith("him") else "kid" if nm.startswith("kid") else None
        if rn is None or o.type not in ("MESH", "CURVES"): continue
        if not any(k in nm.lower() for k in ("_mass", "_locks", "toddler_hair", "pony", "pig", "tie", "bang", "hair")): continue
        rig = bpy.data.objects.get(rn)
        if rig is None or "head" not in rig.pose.bones or o.parent_type == "BONE": continue
        if any(m.type == "ARMATURE" for m in getattr(o, "modifiers", [])): continue   # skinned meshes already follow the bones
        if o.type == "CURVES": continue   # strand hair is hidden in anime and follows the scalp itself
        mw = o.matrix_world.copy(); o.parent = rig; o.parent_type = "BONE"; o.parent_bone = "head"
        bpy.context.view_layer.update(); o.matrix_world = mw; n += 1
    print("HAIRFOLLOW", n)


def _freeze_still_pose():
    """v1: the rigs still carried their old actions (mocap clip, pose keys), so moving the frame replayed them: fingers
    opening by themselves, arms drifting away from the book (book is parented to the rig object), brows/mouth keys moving.
    Capture the pose exactly as the still built it, drop every action on rigs and face shape keys, and hold that pose;
    only what this module keys afterwards moves."""
    sc = bpy.context.scene; f0 = sc.frame_current
    sc.frame_set(f0); bpy.context.view_layer.update(); n = 0   # evaluate the still's frame (hand/wrist poses are keyed at it)
    print("FREEZE at still frame", f0)
    for o in bpy.data.objects:   # IK/rotation targets (empties, props) with their own keys: hold them where the still had them
        if o.type == "ARMATURE" or o == sc.camera or not (o.animation_data and o.animation_data.action): continue
        mb = o.matrix_basis.copy(); o.animation_data.action = None; o.matrix_basis = mb
    for rig in [o for o in bpy.data.objects if o.type == "ARMATURE"]:
        snap = {pb.name: pb.matrix_basis.copy() for pb in rig.pose.bones}
        if rig.animation_data: rig.animation_data.action = None
        for pb in rig.pose.bones:
            pb.matrix_basis = snap[pb.name]; n += 1
    for o in bpy.data.objects:
        sk = o.data.shape_keys if o.type == "MESH" and o.data and o.data.shape_keys else None
        if sk is None: continue
        vals = {k.name: k.value for k in sk.key_blocks}
        if sk.animation_data: sk.animation_data.action = None
        for k in sk.key_blocks: k.value = vals[k.name]
    bpy.context.view_layer.update(); print("FREEZE bones", n)


def _eyes_down(rn, keys):
    """reading: the eyeballs (origin = centre, parented to the head bone) turn down toward the book; v1 looked sideways at camera."""
    eb = [o for o in bpy.data.objects if o.name.startswith(rn + "_eyeball")]
    rig = bpy.data.objects.get(rn)
    if not eb or rig is None: return
    bpy.context.view_layer.update()
    hp = rig.matrix_world @ rig.pose.bones["head"].head
    for o in eb:
        o.rotation_mode = "XYZ"; base = o.matrix_basis.copy(); c = o.matrix_world.translation.copy()
        fwd = (c - hp); fwd.z = 0; fwd.normalize(); ax = fwd.cross(Vector((0, 0, 1))).normalized()
        for fr, deg in keys:
            o.matrix_basis = base; bpy.context.view_layer.update()
            mw = o.matrix_world.copy()
            o.matrix_world = Matrix.Translation(c) @ Matrix.Rotation(math.radians(-deg), 4, ax) @ Matrix.Translation(-c) @ mw
            o.keyframe_insert("rotation_euler", frame=fr); o.keyframe_insert("location", frame=fr)
        o.matrix_basis = base; _ease(o)


def _shape(body, name, keys):
    # the eyebrow / lash meshes carry the same face keys as the body: key them together or the brows stay put
    rn = body.name.split(".")[0] if body else None
    for o in [x for x in bpy.data.objects if rn and x.type == "MESH" and x.name.startswith(rn + ".")]:
        kb = o.data.shape_keys.key_blocks if o.data.shape_keys else None
        if not kb or name not in kb: continue
        k = kb[name]
        for fr, v in keys: k.value = v; k.keyframe_insert("value", frame=fr)


def setup(sc):
    sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = 240
    _freeze_still_pose()      # BEFORE any frame_set: the still's pose is the current state, not frame 1 of the old action
    sc.frame_set(1); _hair_follow_head()
    # cloth: a chunk that starts mid-shot (frame 41, 81 ...) re-simulated the sweater from nothing -> the giant red blob in r45 s02.
    # Freeze every cloth sim at its frame-1 drape (cache end = 1: later frames hold that state), same on every machine.
    for o in bpy.data.objects:
        for m in getattr(o, "modifiers", []):
            if m.type == "CLOTH": m.point_cache.frame_start = 1; m.point_cache.frame_end = 1
    cam = sc.camera
    him = bpy.data.objects.get("him"); her = bpy.data.objects.get("her")
    # camera: slow dolly in (~6 % closer) with a tiny drift, eased
    p0 = cam.location.copy(); fw = (cam.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized(); side = (cam.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
    d = float(os.environ.get("DOLLY", "0.22"))
    for f, t in ((1, 0.0), (240, 1.0)):
        cam.location = p0 + fw * d * t + side * 0.04 * t; cam.keyframe_insert("location", frame=f)
    cam.location = p0
    _ease(cam)
    if her and him:
        hh = _eyes("him"); bk = her.matrix_world @ her.pose.bones["hand_l"].head
        # read with the eyes and a small head dip (r45: aiming the head at her hands bowed it ~45 deg: face hidden, rigid hair mass flared)
        ec = _eyes("her"); her_look_book = Vector((bk.x, bk.y, ec.z - float(os.environ.get("READDIP", "0.22"))))
        hl = hh + Vector((0, 0, -float(os.environ.get("GAZEDROP", "0.06"))))   # v1: her eye line went over his head
        _key_head(her, [(1, her_look_book), (70, her_look_book), (96, hl), (240, hl)], amount=0.85)
        sh = _eyes("her")
        _key_head(him, [(1, sh), (150, sh), (162, sh + Vector((0, 0, -0.09))), (176, sh), (240, sh)], amount=0.6)   # a small nod
        _ease(her); _ease(him)
    _eyes_down("her", [(1, float(os.environ.get("READEYES", "16"))), (70, float(os.environ.get("READEYES", "16"))), (92, 0), (240, 0)])
    hb0 = bpy.data.objects.get("her.body")
    for nm in ("browDownLeft", "browDownRight"): _shape(hb0, nm, [(1, 0), (240, 0)])          # v1 reading face read as angry
    _shape(hb0, "browInnerUp", [(1, 0.4), (70, 0.4), (110, 0.15), (240, 0.15)])            # soft, absorbed
    for nm in ("mouthFrownLeft", "mouthFrownRight", "mouthPressLeft", "mouthPressRight"): _shape(hb0, nm, [(1, 0), (240, 0)])
    for nm in ("eyeLookDownLeft", "eyeLookDownRight"): _shape(hb0, nm, [(1, 0.35), (70, 0.35), (92, 0), (240, 0)])   # lids follow the eyes (0.6 read as a frown, v2)
    _blinks(bpy.data.objects.get("her.body"), [40, 128, 205])
    _blinks(bpy.data.objects.get("him.body"), [22, 100, 180])
    hb = bpy.data.objects.get("her.body")
    if hb and hb.data.shape_keys:
        kb = hb.data.shape_keys.key_blocks
        for nm in ("mouthSmileLeft", "mouthSmileRight"):
            if nm in kb:
                k = kb[nm]; v0 = k.value
                for f, v in ((1, max(v0, 0.25)), (100, max(v0, 0.25)), (140, max(v0, 0.65)), (240, max(v0, 0.65))):   # v2 reading mouth read as a grimace
                    k.value = v; k.keyframe_insert("value", frame=f)
    print("SAMPLE setup: dolly", d, "frames", sc.frame_start, sc.frame_end)
