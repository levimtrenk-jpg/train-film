# Retarget CMU BVH (humans/mocap, free incl. commercial use) onto an MPFB cmu_mb rig.
# apply_bvh(rig, path, frame_start=1, fps=30, src_start=0, src_end=None, in_place=False) -> last target frame
import bpy, math
from mathutils import Matrix, Vector
NAME = {"LeftHandIndex1": "LeftHandFinger1", "RightHandIndex1": "RightHandFinger1"}
# CMU bvh bone -> MPFB game_engine rig bone (has fingers, better deformation)
GE = {"Hips": "pelvis", "LowerBack": "spine_01", "Spine": "spine_02", "Spine1": "spine_03", "Neck": "neck_01", "Head": "head",
      "LeftShoulder": "clavicle_l", "LeftArm": "upperarm_l", "LeftForeArm": "lowerarm_l", "LeftHand": "hand_l",
      "RightShoulder": "clavicle_r", "RightArm": "upperarm_r", "RightForeArm": "lowerarm_r", "RightHand": "hand_r",
      "LeftUpLeg": "thigh_l", "LeftLeg": "calf_l", "LeftFoot": "foot_l", "LeftToeBase": "ball_l",
      "RightUpLeg": "thigh_r", "RightLeg": "calf_r", "RightFoot": "foot_r", "RightToeBase": "ball_r"}
GE_ALIGN = ("thigh_l", "calf_l", "foot_l", "ball_l", "thigh_r", "calf_r", "foot_r", "ball_r", "upperarm_l", "lowerarm_l", "upperarm_r", "lowerarm_r")

def is_ge(rig):
    return "pelvis" in rig.data.bones

import os as _os
def drop_shoulders(rig, frame_start, frame_end, ang=None, axis=None):
    """Mocap arms hang lower than the rig's rest, which pushes the shoulder mesh up; rotate the clavicles down a little."""
    import math as _m
    ang = float(_os.environ.get("CLAV_ANG", "12")) if ang is None else ang
    axis = _os.environ.get("CLAV_AXIS", "-z") if axis is None else axis
    for side, sg in (("l", 1), ("r", -1)):
        b = "clavicle_" + side
        if b not in rig.pose.bones: continue
        pb = rig.pose.bones[b]; pb.rotation_mode = 'QUATERNION'
        from mathutils import Quaternion as _Q, Vector as _V
        ax = {"x": _V((1, 0, 0)), "y": _V((0, 1, 0)), "z": _V((0, 0, 1))}[axis[-1]] * (-1 if axis.startswith("-") else 1)
        q = _Q(ax, _m.radians(ang) * sg)
        for fr in range(frame_start, frame_end + 1):
            bpy.context.scene.frame_set(fr)
            pb.rotation_quaternion = pb.rotation_quaternion @ q
            pb.keyframe_insert("rotation_quaternion", frame=fr)

def relax_fingers(rig, frame_start, frame_end, curl=1.0, grip=0.0):
    """Natural resting curl for fingers (constant over the clip). grip 0..1 closes the hand (holding an object)."""
    import math as _m
    if not is_ge(rig): return
    base = {"index": (10, 14, 10), "middle": (13, 17, 12), "ring": (16, 20, 14), "pinky": (20, 24, 16)}
    for fn, angs in base.items():
        for side in ("l", "r"):
            for i, a in enumerate(angs):
                b = "%s_%02d_%s" % (fn, i + 1, side)
                if b not in rig.pose.bones: continue
                pb = rig.pose.bones[b]; pb.rotation_mode = 'XYZ'
                ang = a * curl + grip * (55 if i == 0 else 70)
                pb.rotation_euler = (_m.radians(ang), 0, 0)
                for fr in (frame_start, frame_end): pb.keyframe_insert("rotation_euler", frame=fr)
    for side in ("l", "r"):
        for i, a in enumerate((8, 10, 8)):
            b = "thumb_%02d_%s" % (i + 1, side)
            if b in rig.pose.bones:
                pb = rig.pose.bones[b]; pb.rotation_mode = 'XYZ'; pb.rotation_euler = (_m.radians(a * curl + grip * 25), 0, 0)
                for fr in (frame_start, frame_end): pb.keyframe_insert("rotation_euler", frame=fr)

def _rot(m):
    return m.to_3x3().normalized().to_4x4()

def apply_bvh(rig, path, frame_start=1, fps=30, src_start=0, src_end=None, in_place=False, yaw=0.0, offset=(0, 0, 0), smooth=1):
    sc = bpy.context.scene
    before = set(bpy.data.objects)
    bpy.ops.import_anim.bvh(filepath=path, global_scale=1.0, frame_start=0, use_fps_scale=False,
                            update_scene_fps=False, update_scene_duration=False, rotate_mode='NATIVE',
                            axis_forward='-Z', axis_up='Y')
    src = [o for o in bpy.data.objects if o not in before][0]
    ft = 1 / 120.0
    for l in open(path):
        if l.startswith("Frame Time"):
            ft = float(l.split(":")[1]); break
    act = src.animation_data.action
    nsrc = int(max(fc.range()[1] for fc in act.fcurves)) if hasattr(act, "fcurves") and act.fcurves else int(act.frame_range[1])
    step = (1.0 / fps) / ft
    end = nsrc if src_end is None else min(src_end, nsrc)
    # scale from hip height at rest
    def leg(arm, mw, getp):
        return (getp(arm, "LeftUpLeg") - getp(arm, "LeftLeg")).length + (getp(arm, "LeftLeg") - getp(arm, "LeftFoot")).length
    TN = (lambda n: GE.get(n, n)) if is_ge(rig) else (lambda n: n)
    S = leg(rig, None, lambda a, n: rig.matrix_world @ a.data.bones[TN(n)].head_local) / max(1e-6, leg(src, None, lambda a, n: src.matrix_world @ a.data.bones[n].head_local))
    pairs = []
    ge = is_ge(rig)
    inv_map = {v: k for k, v in (GE.items() if ge else NAME.items())}
    for b in rig.data.bones:  # parents before children
        n = b.name
        sn = inv_map.get(n, None if ge else n)
        if sn and sn in src.data.bones:
            pairs.append((b, sn))
    srest = {sn: _rot(src.matrix_world @ src.data.bones[sn].matrix_local) for _, sn in pairs}
    # target 'rest' = the cmu_mb rig posed into the BVH T-pose (MPFB data/poses/cmu_mb_fk/t-pose.json)
    import json, os, addon_utils
    tp = None
    for m in addon_utils.modules():
        if m.__name__.endswith("mpfb"):
            tp = os.path.join(os.path.dirname(m.__file__), "data", "poses", "game_engine_fk" if ge else "cmu_mb_fk", "t-pose.json")
    rots = json.load(open(tp))["bone_rotations"] if tp and os.path.exists(tp) else {}
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix()
        if pb.name in rots:
            pb.rotation_mode = 'XYZ'; pb.rotation_euler = rots[pb.name]
    bpy.context.view_layer.update()
    trest = {b.name: rig.matrix_world @ rig.pose.bones[b.name].matrix for b, _ in pairs}
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix()
    bpy.context.view_layer.update()
    USE_ALIGN = True
    ALIGN = GE_ALIGN if ge else tuple(p + n for p in ('Left', 'Right') for n in ('UpLeg', 'Leg', 'Foot', 'ToeBase', 'Arm', 'ForeArm'))
    NOALIGN = ('Hips', 'LeftHand', 'RightHand', 'LeftFingerBase', 'RightFingerBase', 'LeftHandFinger1', 'RightHandFinger1', 'LThumb', 'RThumb')
    # align each target rest bone onto the source rest bone direction (MPFB rest is not the BVH T-pose)
    align = {}
    for b, sn in pairs:
        td = _rot(trest[b.name]).to_3x3().col[1]; sd = srest[sn].to_3x3().col[1]
        align[b.name] = td.rotation_difference(sd).to_matrix().to_4x4() if USE_ALIGN and b.name in ALIGN else Matrix()
    # auto facing: hip line of the first source frame -> hip line of the target rest
    sc.frame_set(int(src_start))
    sl = (src.matrix_world @ src.pose.bones["LeftUpLeg"].head) - (src.matrix_world @ src.pose.bones["RightUpLeg"].head)
    tl = (rig.matrix_world @ rig.data.bones[TN("LeftUpLeg")].head_local) - (rig.matrix_world @ rig.data.bones[TN("RightUpLeg")].head_local)
    auto = math.degrees(math.atan2(tl.y, tl.x) - math.atan2(sl.y, sl.x))
    rinv = rig.matrix_world.inverted()
    Y = Matrix.Rotation(math.radians(yaw + auto), 4, 'Z')
    hip0 = None
    f = frame_start; t = float(src_start)
    for pb in rig.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    f0 = frame_start
    import math as _m
    from mathutils import Quaternion as _Q
    _ang = float(_os.environ.get("CLAV_ANG", "15"))
    CLAV_DROP = {"clavicle_l": _Q((0, 0, 1), _m.radians(-_ang)).to_matrix().to_4x4(),
                 "clavicle_r": _Q((0, 0, 1), _m.radians(_ang)).to_matrix().to_4x4()} if ge else {}
    while t <= end:
        sc.frame_set(int(round(t)))
        world = {}
        for b, sn in pairs:
            spw = _rot(src.matrix_world @ src.pose.bones[sn].matrix)
            R = Y @ spw @ srest[sn].inverted() @ align[b.name] @ _rot(trest[b.name])
            if b.parent and b.parent.name in world:
                pw = world[b.parent.name]
                head = pw @ trest[b.parent.name].inverted() @ trest[b.name].translation
            else:
                hp = src.matrix_world @ src.pose.bones[sn].head
                if hip0 is None: hip0 = hp.copy()
                d = (hp - hip0) * S
                if in_place: d.x = d.y = 0
                head = (rig.matrix_world @ b.matrix_local).translation + (Y @ d.to_4x4() if False else (Y.to_3x3() @ d)) + Vector(offset)
                head.z = hp.z * S
            M = R.copy(); M.translation = head
            if b.name in CLAV_DROP:
                M = M @ CLAV_DROP[b.name]
            world[b.name] = M
            pb = rig.pose.bones[b.name]
            Ma = rinv @ M
            if b.parent:
                Pa = (rinv @ world[b.parent.name]) if b.parent.name in world else b.parent.matrix_local.copy()
                basis = b.matrix_local.inverted() @ b.parent.matrix_local @ Pa.inverted() @ Ma
            else:
                basis = b.matrix_local.inverted() @ Ma
            pb.matrix_basis = basis
            pb.keyframe_insert("rotation_quaternion", frame=f)
            if not b.parent or b.parent.name not in world:
                pb.keyframe_insert("location", frame=f)
        f += 1; t += step
    bpy.data.objects.remove(src, do_unlink=True)
    # ground: lowest toe over the clip sits where the rest toe sits
    lo = 1e9
    for fr in range(frame_start, f):
        sc.frame_set(fr)
        for n in ("LeftToeBase", "RightToeBase", "LeftFoot", "RightFoot"):
            if TN(n) in rig.pose.bones:
                lo = min(lo, (rig.matrix_world @ rig.pose.bones[TN(n)].head).z)
    rest_lo = min((rig.matrix_world @ rig.data.bones[TN(n)].head_local).z for n in ("LeftToeBase", "RightToeBase") if TN(n) in rig.data.bones)
    dz = rest_lo - lo
    hp = rig.pose.bones[TN("Hips")]
    fcs = rig.animation_data.action.fcurves if hasattr(rig.animation_data.action, "fcurves") else None
    for fr in range(frame_start, f):
        sc.frame_set(fr)
        m = hp.matrix.copy(); m.translation.z += dz / rig.matrix_world.to_scale().z; hp.matrix = m
        hp.keyframe_insert("location", frame=fr)
    relax_fingers(rig, f0, f - 1)
    return f - 1

def hold_pose(rig, path, src_frame, frame=1):
    """Single still pose from one BVH frame (e.g. a relaxed stand)."""
    return apply_bvh(rig, path, frame_start=frame, src_start=src_frame, src_end=src_frame, in_place=True)
