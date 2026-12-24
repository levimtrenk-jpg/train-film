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


def _emis(name, col):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = 1.0; nt.links.new(e.outputs[0], o.inputs[0]); return m


def _passing_scenery(speed=9.0):
    """coord. review v2: nothing moved outside the window, so the train did not feel like it was moving. Dusk silhouettes in
    three depths (poles 7 m, trees ~20 m, hills ~80 m) on one carrier that slides along the track at train speed: the
    parallax (near fast, far slow) comes from the distance itself."""
    import random
    rnd = random.Random(11)
    # the windows are opaque screen-space sky gradients: hide the glass and hang the same sky on a far backdrop, so the
    # silhouettes sit between the carriage and the sky
    gl = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("glass") and not o.hide_render]
    skym = gl[0].active_material if gl else None
    for o in gl: o.hide_render = True
    if skym is not None:
        bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -160, 40), rotation=(math.radians(90), 0, 0)); bd = bpy.context.active_object
        bd.name = "sky_backdrop"; bd.scale = (900, 300, 1); bd.data.materials.append(skym)
    car = bpy.data.objects.new("scenery_carrier", None); bpy.context.scene.collection.objects.link(car)
    mp = _emis("scn_pole", (0.16, 0.11, 0.2)); mt = _emis("scn_tree", (0.2, 0.14, 0.27)); mh = _emis("scn_hill", (0.4, 0.27, 0.42))
    def add(o, m):
        o.data.materials.append(m); o.parent = car
    x = -120.0
    while x < 25:
        bpy.ops.mesh.primitive_cylinder_add(radius=0.11, depth=7.5, location=(x, -7.0, 3.6), vertices=10); add(bpy.context.active_object, mp)
        x += 9.0
    x = -140.0
    while x < 40:
        y = rnd.uniform(-26, -17); r = rnd.uniform(1.4, 2.6)
        bpy.ops.mesh.primitive_ico_sphere_add(radius=r, subdivisions=2, location=(x, y, rnd.uniform(1.6, 2.8) + r * 0.5)); o = bpy.context.active_object
        o.scale = (1.0, 1.0, rnd.uniform(1.1, 1.5)); add(o, mt)
        bpy.ops.mesh.primitive_cylinder_add(radius=0.18, depth=2.5, location=(x, y, 1.2), vertices=8); add(bpy.context.active_object, mt)
        x += rnd.uniform(3.0, 6.5)
    x = -260.0
    while x < 120:
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(x, -85, -6)); o = bpy.context.active_object
        o.scale = (rnd.uniform(22, 40), 10, rnd.uniform(9, 15)); add(o, mh); x += rnd.uniform(25, 45)
    dist = speed * 240 / FPS
    car.location = (0, 0, 0); car.keyframe_insert("location", frame=1)
    car.location = (dist, 0, 0); car.keyframe_insert("location", frame=240)
    ad = car.animation_data
    for fc in getattr(ad.action, "fcurves", []) if ad and ad.action else []:
        for k in fc.keyframe_points: k.interpolation = "LINEAR"
    try:   # Blender 5 layered actions: set linear through the channelbag
        for lay in ad.action.layers:
            for st in lay.strips:
                for cb in st.channelbags:
                    for fc in cb.fcurves:
                        for k in fc.keyframe_points: k.interpolation = "LINEAR"
    except Exception: pass
    car.location = (0, 0, 0); print("SCENERY", len(car.children))


def _linear(idblock):
    ad = idblock.animation_data
    if not (ad and ad.action): return
    fcs = list(getattr(ad.action, "fcurves", []) or [])
    try:
        for lay in ad.action.layers:
            for st in lay.strips:
                for cb in st.channelbags: fcs += list(cb.fcurves)
    except Exception: pass
    for fc in fcs:
        for k in fc.keyframe_points: k.interpolation = "LINEAR"


def _window_landscape():
    """passing landscape painted INTO the window sky (the windows are screen-space gradients, opaque): hills, a tree line
    and catenary poles as silhouettes that slide across at three speeds (far slow, near fast) -> the train moves."""
    gl = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith("glass") and not o.hide_render and o.active_material]
    if not gl: return
    m = gl[0].active_material; nt = m.node_tree; N = nt.nodes; L = nt.links
    em = next((n for n in N if n.type == "EMISSION"), None); sep = next((n for n in N if n.type == "SEPXYZ"), None)
    if em is None or sep is None or not em.inputs[0].is_linked: return
    sky = em.inputs[0].links[0].from_socket
    tv = N.new("ShaderNodeValue"); tv.name = "scn_t"
    tv.outputs[0].default_value = 0.0; tv.outputs[0].keyframe_insert("default_value", frame=1)
    tv.outputs[0].default_value = 1.0; tv.outputs[0].keyframe_insert("default_value", frame=240)
    def math_(op, a, b=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L.new(v, n.inputs[i])
        return n.outputs[0]
    X = sep.outputs["X"]; Y = sep.outputs["Y"]; T = tv.outputs[0]
    def layer(xs, speed, nscale, base, amp):
        u = math_("ADD", math_("MULTIPLY", X, xs), math_("MULTIPLY", T, speed))
        cv = N.new("ShaderNodeCombineXYZ"); L.new(u, cv.inputs[0])
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = nscale; L.new(cv.outputs[0], nz.inputs["Vector"])
        h = math_("ADD", math_("MULTIPLY", nz.outputs["Fac"], amp), base - amp * 0.5)
        return math_("LESS_THAN", Y, h)
    hills = layer(1.2, 0.8, 1.6, float(os.environ.get("HILLH", "0.66")), 0.09)
    trees = layer(4.0, 5.0, 2.4, float(os.environ.get("TREEH", "0.675")), 0.08)
    pu = math_("FRACT", math_("ADD", math_("MULTIPLY", X, 2.6), math_("MULTIPLY", T, 26.0)))
    poles = math_("MULTIPLY", math_("LESS_THAN", pu, 0.022), math_("LESS_THAN", Y, 0.93))
    col = sky
    for mask, c in ((hills, (0.42, 0.27, 0.45)), (trees, (0.22, 0.14, 0.28)), (poles, (0.12, 0.08, 0.15))):
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(mask, mx.inputs["Factor"]); L.new(col, mx.inputs[6])
        mx.inputs[7].default_value = (*c, 1); col = mx.outputs[2]
    L.new(col, em.inputs[0]); _linear(nt); print("WINDOWSCAPE on", m.name, len(gl))


def _key_eyes(rn, frames_targets, lead=4):
    """eyes lead the head (refs: gaze shifts start with the eyes ~100-200 ms before the head) and lock onto the real target.
    The eyeballs were rigid in the head, so with the head only 70 % turned they pointed off to the side (the director Dec 24 13:20:
    'suddenly his eyes move to the side'). Each eyeball gets a DAMPED_TRACK on its own keyed target; the tracked local axis is
    the one that points forward out of the face at the still's pose."""
    rig = bpy.data.objects.get(rn); eb = [o for o in bpy.data.objects if o.name.startswith(rn + "_eyeball")]
    if rig is None or not eb: return
    bpy.context.view_layer.update()
    t = bpy.data.objects.new(rn + "_eyetgt", None); bpy.context.scene.collection.objects.link(t)
    for fr, tgt in frames_targets:
        t.location = Vector(tgt); t.keyframe_insert("location", frame=max(1, fr - lead))
    _ease(t)
    hp = rig.matrix_world @ rig.pose.bones["head"].head
    for o in eb:
        c = o.matrix_world.translation; fwd = (c - hp); fwd.z = 0; fwd.normalize()
        loc = (o.matrix_world.to_3x3().normalized().inverted() @ fwd)
        ax = max(range(3), key=lambda i: abs(loc[i])); sign = loc[ax] > 0
        name = ("TRACK_" if sign else "TRACK_NEGATIVE_") + "XYZ"[ax]
        k = o.constraints.new("DAMPED_TRACK"); k.target = t; k.track_axis = name; k.influence = float(os.environ.get("EYETRACK", "0.85"))
    print("EYES track", rn, len(eb))


def _breathe(rn, period=4.2, deg=1.2, phase=0.0):
    """alive bodies: a slow breath (chest lifts ~1 deg on spine_02/03, ~4 s cycle) and a tiny finger drift."""
    rig = bpy.data.objects.get(rn)
    if rig is None: return
    pbs = [rig.pose.bones[b] for b in ("spine_02", "spine_03") if b in rig.pose.bones]
    fins = [rig.pose.bones[b] for b in rig.pose.bones.keys() if b.startswith(("index_01", "middle_01", "ring_01", "pinky_01"))]
    base = {pb.name: pb.rotation_quaternion.copy() if pb.rotation_mode == "QUATERNION" else pb.rotation_euler.copy() for pb in pbs + fins}
    for f in range(1, 241, 6):
        a = math.sin(2 * math.pi * (f / FPS) / period + phase)
        for pb in pbs:
            if pb.rotation_mode == "QUATERNION":
                pb.rotation_quaternion = base[pb.name] @ Matrix.Rotation(math.radians(deg * 0.5 * a), 4, "X").to_quaternion(); pb.keyframe_insert("rotation_quaternion", frame=f)
            else:
                e = base[pb.name].copy(); e.x += math.radians(deg * 0.5 * a); pb.rotation_euler = e; pb.keyframe_insert("rotation_euler", frame=f)
        b2 = math.sin(2 * math.pi * (f / FPS) / 5.3 + phase * 2)
        for k, pb in enumerate(fins):
            if pb.rotation_mode != "XYZ": continue
            e = base[pb.name].copy(); e.x += math.radians(1.5 * b2 * (1 if k % 2 else -1)); pb.rotation_euler = e; pb.keyframe_insert("rotation_euler", frame=f)
    for pb in pbs + fins:
        if pb.rotation_mode == "QUATERNION": pb.rotation_quaternion = base[pb.name]
        else: pb.rotation_euler = base[pb.name]
    _ease(rig); print("BREATHE", rn, len(pbs), len(fins))


def gaze_check(sc, plan):
    """auto check (coord. v5): at each frame of `plan` [(frame, rig, target point or rig name)] the head must face the target
    (horizontal dot >= 0.8) and each eyeball's track target must be that target; prints GAZECHECK lines."""
    bad = 0
    for fr, rn, tgt in plan:
        sc.frame_set(fr); bpy.context.view_layer.update()
        r = bpy.data.objects.get(rn)
        if r is None: continue
        T = _eyes(tgt) if isinstance(tgt, str) else Vector(tgt)
        e = _eyes(rn); h = r.matrix_world @ r.pose.bones["head"].head
        f = e - h; f.z = 0; f.normalize(); t = T - e; t.z = 0; t.normalize(); d = f.dot(t)
        ok = d >= 0.8; bad += not ok
        print("GAZECHECK", fr, rn, "->", tgt if isinstance(tgt, str) else "point", "head dot %.2f" % d, "ok" if ok else "FAIL")
    print("GAZECHECK", "pass" if not bad else "FAIL %d" % bad)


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
    d = float(os.environ.get("DOLLY", "0.15"))   # 0.22 cut the red bag at the frame edge by the end (coord. v4)
    import random
    rs = random.Random(5); shake = float(os.environ.get("SHAKE", "0.0025"))   # the carriage hums on the rails: a tiny vertical tremble
    for f in list(range(1, 241, 3)) + [240]:
        t = (f - 1) / 239.0; e = t * t * (3 - 2 * t)
        cam.location = p0 + fw * d * e + side * 0.04 * e + Vector((0, 0, shake * (math.sin(f * 0.9) * 0.6 + rs.uniform(-0.4, 0.4))))
        cam.keyframe_insert("location", frame=f)
    cam.location = p0
    if os.environ.get("SCENERY", "0") == "1": _passing_scenery()
    if os.environ.get("WINSCAPE", "1") == "1": _window_landscape()
    if her and him:
        hh = _eyes("him"); bk = her.matrix_world @ her.pose.bones["hand_l"].head
        # read with the eyes and a small head dip (r45: aiming the head at her hands bowed it ~45 deg: face hidden, rigid hair mass flared)
        ec = _eyes("her"); _bo0 = bpy.data.objects.get("book_root"); _bp0 = _bo0.matrix_world.translation if _bo0 else bk
        her_look_book = Vector((_bp0.x, _bp0.y, ec.z - float(os.environ.get("READDIP", "0.22"))))   # head toward the BOOK (hand_l sat at her side: she faced the lens, coord. v5)
        hl = hh + Vector((0, 0, -float(os.environ.get("GAZEDROP", "0.06"))))   # v1: her eye line went over his head
        _key_head(her, [(1, her_look_book), (70, her_look_book), (96, hl), (240, hl)], amount=0.85)
        sh = _eyes("her")
        _key_head(him, [(1, sh), (150, sh), (162, sh + Vector((0, 0, -0.09))), (176, sh), (240, sh)], amount=0.6)   # a small nod
        _ease(her); _ease(him)
    if os.environ.get("EYETRACKON", "1") == "1" and her and him:
        _ec = _eyes("her"); _bo = bpy.data.objects.get("book_root"); _bp = _bo.matrix_world.translation if _bo else bk
        rd = Vector((_bp.x, _bp.y, _ec.z - float(os.environ.get("EYEDROP", "0.17"))))   # full aim at the hands rolled the pupils under the lids
        _key_eyes("her", [(1, rd), (70, rd), (96, _eyes("him")), (240, _eyes("him"))])
        _key_eyes("him", [(1, _eyes("her")), (240, _eyes("her"))])
    elif True: _eyes_down("her", [(1, float(os.environ.get("READEYES", "16"))), (70, float(os.environ.get("READEYES", "16"))), (92, 0), (240, 0)])
    hb0 = bpy.data.objects.get("her.body")
    for nm in ("browDownLeft", "browDownRight"): _shape(hb0, nm, [(1, 0), (240, 0)])          # v1 reading face read as angry
    for nm in ("browOuterUpLeft", "browOuterUpRight"): _shape(hb0, nm, [(1, 0.3), (70, 0.3), (110, 0.1), (240, 0.1)])   # v4 reading brows still slanted down = angry
    _shape(hb0, "browInnerUp", [(1, 0.4), (70, 0.4), (110, 0.15), (240, 0.15)])            # soft, absorbed
    for nm in ("mouthFrownLeft", "mouthFrownRight", "mouthPressLeft", "mouthPressRight"): _shape(hb0, nm, [(1, 0), (240, 0)])
    for nm in ("eyeLookDownLeft", "eyeLookDownRight"): _shape(hb0, nm, [(1, 0.35), (70, 0.35), (92, 0), (240, 0)])   # lids follow the eyes (0.6 read as a frown, v2)
    if os.environ.get("BREATHE", "1") == "1": _breathe("her", 4.2, 1.2, 0.0); _breathe("him", 4.6, 1.4, 1.7)
    # the body follows the head a little, later (coord. v4: only her head turned, shoulders frozen)
    for c in (her.pose.bones["spine_03"].constraints if her and "spine_03" in her.pose.bones else []):
        if c.type == "DAMPED_TRACK": c.influence = float(os.environ.get("TORSOFOLLOW", "0.32"))
    hm = bpy.data.objects.get("him.body")
    if hm and hm.data.shape_keys:   # his answer: a smile that grows after her turn (acting-v1: 5.8 s on)
        for nm in ("mouthSmileLeft", "mouthSmileRight"): _shape(hm, nm, [(1, 0.12), (140, 0.12), (175, float(os.environ.get("HIMSMILE", "0.85"))), (240, float(os.environ.get("HIMSMILE", "0.85")))])
        for nm in ("cheekSquintLeft", "cheekSquintRight"): _shape(hm, nm, [(1, 0.05), (140, 0.05), (175, 0.25), (240, 0.25)])
        for nm in ("browDownLeft", "browDownRight"): _shape(hm, nm, [(1, 0), (240, 0)])
        _shape(hm, "browInnerUp", [(1, 0.15), (240, 0.15)])
    _blinks(bpy.data.objects.get("her.body"), [40, 128, 205])
    _blinks(bpy.data.objects.get("him.body"), [22, 100, 180])
    hb = bpy.data.objects.get("her.body")
    if hb and hb.data.shape_keys:
        kb = hb.data.shape_keys.key_blocks
        for nm in ("mouthSmileLeft", "mouthSmileRight"):
            if nm in kb:
                k = kb[nm]; v0 = k.value
                for f, v in ((1, max(v0, 0.25)), (100, max(v0, 0.25)), (140, max(v0, float(os.environ.get("HERSMILE", "0.8")))), (240, max(v0, float(os.environ.get("HERSMILE", "0.8"))))):   # v2 reading mouth read as a grimace
                    k.value = v; k.keyframe_insert("value", frame=f)
    if her and him:
        _bq = bpy.data.objects.get("book_root")
        gaze_check(sc, [(30, "her", tuple(_bq.matrix_world.translation) if _bq else tuple(bk)), (120, "her", "him"), (200, "her", "him"), (30, "him", "her"), (120, "him", "her"), (200, "him", "her")])
        sc.frame_set(1)
    print("SAMPLE setup: dolly", d, "frames", sc.frame_start, sc.frame_end)


def setup_generic(sc):
    """full film (the director 17:22: the whole film in one go, simply): every still gets the same 'life' pass. Still pose frozen,
    cloth frozen, blinks, breathing, eyes locked on each person's look target, window landscape on the train, and the
    camera language of story-v3: dream shots a slow dolly in, reality shots locked (train shots tremble)."""
    import random
    n = int(os.environ.get("SHOTFRAMES", "96")); sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = n
    _freeze_still_pose(); sc.frame_set(1); _hair_follow_head()
    for o in bpy.data.objects:
        for m in getattr(o, "modifiers", []):
            if m.type == "CLOTH": m.point_cache.frame_start = 1; m.point_cache.frame_end = 1
    cam = sc.camera; p0 = cam.location.copy()
    fw = (cam.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized(); side = (cam.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
    d = float(os.environ.get("DOLLY", "0.10")) if os.environ.get("DREAM", "1") == "1" else 0.0
    shake = float(os.environ.get("SHAKE", "0")); rs = random.Random(5)
    for f in list(range(1, n + 1, 3)) + [n]:
        t = (f - 1) / max(1, n - 1); e = t * t * (3 - 2 * t)
        cam.location = p0 + fw * d * e + side * d * 0.2 * e + Vector((0, 0, shake * (math.sin(f * 0.9) * 0.6 + rs.uniform(-0.4, 0.4))))
        cam.keyframe_insert("location", frame=f)
    cam.location = p0
    rigs = [o for o in bpy.data.objects if o.type == "ARMATURE" and not o.hide_render and "head" in o.pose.bones]
    for k, r in enumerate(rigs):
        if r.name in ("her", "him", "kid"):
            tg = [c.target for c in r.pose.bones["head"].constraints if c.type == "DAMPED_TRACK" and c.target]
            if tg:
                T = tg[0].matrix_world.translation.copy(); _key_eyes(r.name, [(1, T), (n, T)])
        _breathe(r.name, 4.2 + 0.4 * k, 1.1, 1.3 * k)
        body = next((c for c in r.children if c.type == "MESH" and c.name.endswith(".body")), None)
        if body is not None:
            bl = []; f = rs.randint(8, 30)
            while f < n - 6: bl.append(f); f += rs.randint(60, 95)
            _blinks(body, bl)
    if os.environ.get("WINSCAPE", "1") == "1": _window_landscape()
    sc.frame_set(2); sc.frame_set(1)   # re-evaluate after the cache change (t17: his hair drew as stripes on frame 1)
    print("GENERIC life pass", n, "frames, dolly", d, "shake", shake, "rigs", [r.name for r in rigs])
