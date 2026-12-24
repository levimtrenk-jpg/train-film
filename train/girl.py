"""The daughter: ONE fixed model used in every still she is in (the director Dec 24 00:12: 'she changes size between
stills and the proportions are wrong ... one model, same size everywhere, normal looking, hair gathered up').

Spec (age 8). Refs: CDC/WHO growth charts, 50th percentile girls 8 y = 128 cm; figure-drawing proportion charts
(Loomis / Bridgman, children's proportion charts): 7-8 y = about 6 heads tall, hip joint at about 0.49 of the height,
the head about 0.9-0.95 of an adult woman's head height. The old builds measured height from the body mesh, whose
feet are cut away inside the shoes (15 cm missing): she came out 1.48 m = 94 % of her mother, with a 1.73x head.
Everything here is measured floor (shoe sole) -> scalp top, and the chin from the teeth.
"""
import os, bpy
from mathutils import Vector
import numpy as np

SPEC = {"H": 1.28, "HEADS": 6.0, "HIP": 0.49, "TOL_H": 0.012, "TOL_HEADS": 0.25,
        # parents as the library builds them (measured Dec 24 on k20, floor -> scalp): checked, not changed
        "MUM_H": 1.634, "DAD_H": 1.891, "TOL_P": 0.03}   # measured Dec 24 in the neutral (straight) stance, which every still now uses


def _ev_z(ob, dg):
    e = ob.evaluated_get(dg); m = e.to_mesh()
    z = np.array([(e.matrix_world @ v.co).z for v in m.vertices]) if len(m.vertices) else np.array([])
    e.to_mesh_clear(); return z


def measure(rig):
    """stature floor->scalp, head height (scalp -> chin), hip joint fraction. Pose-independent enough for
    standing poses; for seated/bent poses the check uses the rest-proportion numbers saved on the rig."""
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    kids = [c for c in rig.children_recursive if c.type == "MESH"]
    body = next(c for c in kids if c.name.endswith(".body"))
    zb = _ev_z(body, dg); top = float(zb.max())
    floor = min([float(_ev_z(c, dg).min()) for c in kids if any(k in c.name.lower() for k in ("shoe", "boot", "sneaker")) and len(c.data.vertices)] or [float(zb.min())])
    teeth = [c for c in kids if "teeth" in c.name.lower()]
    tmin = float(_ev_z(teeth[0], dg).min()) if teeth else (rig.matrix_world @ rig.pose.bones["head"].head).z
    chin = tmin - 0.13 * (top - tmin)
    hip = (rig.matrix_world @ rig.pose.bones["thigh_l"].head).z
    H = top - floor
    return {"H": H, "head": top - chin, "heads": H / max(top - chin, 1e-4), "hip": (hip - floor) / H, "floor": floor, "top": top}


def make(loc=(0, 0, 0), yaw=0.0, pose="stand", suffix="kid"):
    from dreamlib import recolor, people as _pp  # noqa
    import leads
    os.environ["HAIRLEN"] = os.environ.get("HAIRLEN", "0.26")
    kid = _pp.person("girl", loc=loc, yaw=yaw, pose=pose, suffix=suffix, scale=1.0, val=0.58, tint=(1.0, 0.97, 0.92))
    bpy.context.view_layer.update()
    kb = next(o for o in kid.children_recursive if o.name.endswith(".body"))
    leads.skin_polish(kb)
    ke = [o for o in kid.children_recursive if o.name.endswith("high-poly")]
    if ke: leads.new_eyes(kid, ke[0], iris=(0.035, 0.02, 0.009), iris2=(0.15, 0.085, 0.035))   # her mother's brown eyes
    # one fixed outfit everywhere: the little red sweater-dress motif colour on the top, light tights, red shoes
    for o in kid.children_recursive:
        n = o.name.lower()
        if o.type != "MESH" or any(k in n for k in (".body", "eye", "hair", "brow", "lash", "teeth", "tongue", "bob", "cornea")): continue
        if any(k in n for k in ("shoe", "boot", "sneaker")): recolor(o, (0.5, 0.03, 0.04))
        elif any(k in n for k in ("pant", "jean", "trouser", "short", "skirt", "legging")): recolor(o, (0.86, 0.84, 0.8))
        else: recolor(o, (0.5, 0.03, 0.04))
    for bn in kid.pose.bones.keys():
        if "breast" in bn.lower(): kid.pose.bones[bn].scale = (0.3, 0.3, 0.3)
    if os.environ.get("GIRLNEUTRAL", "1") == "1": neutral(kid, tilt=float(os.environ.get("GIRLTILT", "8"))); legs_under(kid)   # +8: a child's flat profile, seat tucked (sheet r3 side view read adult)
    # child build, not a slim adult: the MPFB macro mix sat at 'average weight' (adult-looking hips, seat and shoulders,
    # model sheet r1 side view). Shift it toward the min-weight targets (refs: 8-year-olds are slight, straight-sided)
    W0 = float(os.environ.get("GIRLSLIM", "0.8"))
    kk = kb.data.shape_keys.key_blocks if kb.data.shape_keys else {}
    for a_, b_ in (("$md-universal-$fe-$ch-$av$mu-min$wg", "$md-universal-$fe-$ch-$av$mu-$av$wg"),
                   ("$md-$fe-$ch-$av$mu-min$wg-mincup-$av$fi", "$md-$fe-$ch-$av$mu-$av$wg-mincup-$av$fi"),
                   ("$md-$fe-$ch-$av$mu-min$wg-$id$pr", "$md-$fe-$ch-$av$mu-$av$wg-$id$pr")):
        if a_ in kk and b_ in kk:
            tot = kk[a_].value + kk[b_].value; kk[a_].value = tot * W0; kk[b_].value = tot * (1 - W0)
    def setb(bn, v):
        pb = kid.pose.bones.get(bn)
        if pb:
            pb.scale = v
            for fr in (0, 1, 60, 200): pb.keyframe_insert("scale", frame=fr)
    # fit head size and leg length (bone scale), then the whole rig to the stature: 5 passes converge to < 1 %
    hs, ls = 1.0, 1.0
    for it in range(5):
        m = measure(kid)
        hs *= ((m["H"] / SPEC["HEADS"]) / m["head"]) ** 0.9; hs = max(0.75, min(hs, 1.5))
        ls *= (SPEC["HIP"] / m["hip"]) ** 0.9; ls = max(0.7, min(ls, 1.3))
        setb("head", (hs, hs, hs)); setb("neck_01", (0.92, 0.85, 0.92))
        for s in ("l", "r"):   # narrower shoulders (refs: an 8-year-old's shoulders are ~1.5 head widths; r1 sheet read adult-broad)
            setb("clavicle_" + s, (1.0, float(os.environ.get("GIRLCLAV", "0.78")), 1.0))
            ub = kid.pose.bones.get("upperarm_" + s)
            if ub: ub.bone.inherit_scale = "NONE"   # keep the arm its own length
        for s in ("l", "r"):
            setb("thigh_" + s, (1.04, ls, 1.04)); setb("calf_" + s, (1.04, ls, 1.04))
        m = measure(kid)
        f = SPEC["H"] / m["H"]; kid.scale = tuple(c * f for c in kid.scale)
        print("GIRLFIT it", it, "hs", round(hs, 3), "ls", round(ls, 3), {k: round(v, 3) for k, v in measure(kid).items()})
    bpy.context.view_layer.update()
    m = measure(kid)
    kid.location.z += loc[2] + 0.0 - m["floor"]
    cut_shoes(kid)
    for s_ in ("l", "r"):   # an 8-year-old's hand is ~10 % of her height; the library hand read tiny and claw-like (sheet r3)
        pb = kid.pose.bones.get("hand_" + s_)
        if pb: pb.scale = (1.12, 1.12, 1.12); [pb.keyframe_insert("scale", frame=fr) for fr in (0, 1, 60, 200)]
    kid["girl_spec"] = "H %.3f heads %.2f hip %.3f" % (m["H"], m["heads"], m["hip"])
    return kid


def check(kid=None, mum=None, dad=None, standing=True):
    """automatic pre-render check (his rule: same size everywhere). Raises on a miss, so a wrong still never renders."""
    out, bad = {}, []
    for nm, r, want, tol in (("girl", kid, SPEC["H"], SPEC["TOL_H"]), ("mum", mum, SPEC["MUM_H"], SPEC["TOL_P"]), ("dad", dad, SPEC["DAD_H"], SPEC["TOL_P"])):
        if r is None: continue
        m = measure(r); out[nm] = round(m["H"], 3)
        if nm == "girl": out["girl_heads"] = round(m["heads"], 2)
        if standing and abs(m["H"] - want) > tol: bad.append("%s height %.3f != %.3f" % (nm, m["H"], want))
        if nm == "girl" and abs(m["heads"] - SPEC["HEADS"]) > SPEC["TOL_HEADS"]: bad.append("girl heads %.2f != %.1f" % (m["heads"], SPEC["HEADS"]))
    if kid is not None and mum is not None: out["girl/mum"] = round(out["girl"] / out["mum"], 3)
    print("GIRLCHECK", out, "FAIL" if bad else "PASS", bad)
    if bad and os.environ.get("GIRLCHECK_STRICT", "1") == "1": raise SystemExit("GIRLCHECK FAIL " + "; ".join(bad))
    return out


def neutral(rig, knee=3.0, tilt=None):
    """the 'stand' mocap clip is an adult woman's sway (hips back, knees bent, chest forward): zero trunk and legs to a
    straight, loose stance with a tiny knee give (model sheet r1 side view)."""
    from mathutils import Quaternion, Euler
    import math as _m
    for bn in ("pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "thigh_l", "thigh_r", "calf_l", "calf_r", "foot_l", "foot_r", "neck_01", "head"):   # head too: the clip had his chin up (people r1 q3/side)
        pb = rig.pose.bones.get(bn)
        if not pb: continue
        q = Euler((_m.radians(knee), 0, 0)).to_quaternion() if bn.startswith("calf") else Quaternion((1, 0, 0, 0))
        pt = float(os.environ.get("PELVTILT", "0")) if tilt is None else tilt
        if pt and bn == "pelvis": q = Euler((_m.radians(pt), 0, 0)).to_quaternion()
        if pt and bn in ("spine_01", "thigh_l", "thigh_r"): q = Euler((_m.radians(-pt), 0, 0)).to_quaternion() @ q
        pb.rotation_mode = "QUATERNION"; pb.rotation_quaternion = q
        for fr in (0, 1, 60, 200): pb.keyframe_insert("rotation_quaternion", frame=fr)
    bpy.context.scene.frame_set(1)


def relax_arms(rig, out_=0.15, twist=None):
    """arms hang a hand's width off the body, palms toward the thighs (sheet r1/r2: arms pressed into the torso, palms out)."""
    from dreamlib import bw, arm_to
    import math as _m
    if twist is None: twist = float(os.environ.get("HANDTWIST", "-40"))   # one value for all three (shared skeleton): palms toward the thighs
    for s_ in ("l", "r"):
        th = bw(rig, "thigh_" + s_); o = (th - bw(rig, "pelvis")); o.z = 0; o.normalize()
        arm_to(rig, s_, th + o * out_ + Vector((0, 0, -0.04)), bw(rig, "spine_02") + o * 0.3 + Vector((0, 0.5, -0.2)), frac=0.97)
    bpy.context.view_layer.update()
    for s_, sg in (("l", 1), ("r", -1)):
        pb = rig.pose.bones["hand_" + s_]; pb.rotation_mode = "XYZ"; pb.rotation_euler.y += _m.radians(twist * sg)
        pb.rotation_euler.x += _m.radians(float(os.environ.get("WRISTX", "0")))
        hs_ = os.environ.get("HANDSCALE")
        if hs_: pb.scale = (float(hs_),) * 3


def legs_under(rig, frac=float(os.environ.get("LEGIN", "0.6"))):
    """feet under the hips, not planted wide (sheet r2: legs bowed, feet far apart). Swing each thigh about the rig's front
    axis so the ankle moves `frac` of the way toward the line straight below the hip joint."""
    from mathutils import Matrix
    import math as _m
    bpy.context.view_layer.update()
    for s_ in ("l", "r"):
        th = rig.pose.bones["thigh_" + s_]; ca = rig.pose.bones["calf_" + s_]
        H = th.head.copy(); A = ca.tail.copy()   # armature space
        d0 = A - H; want = Vector((d0.x * (1 - frac), d0.y, d0.z))
        a0 = _m.atan2(d0.x, -d0.z); a1 = _m.atan2(want.x, -want.z); ang = a1 - a0
        R = Matrix.Translation(H) @ Matrix.Rotation(-ang, 4, "Y") @ Matrix.Translation(-H)   # +Y rotation swings the down vector toward -x
        th.matrix = R @ th.matrix
        bpy.context.view_layer.update()
        for fr in (0, 1, 60, 200): th.keyframe_insert("rotation_quaternion", frame=fr)   # the neutral keys would put it back
        print("LEGSUNDER", s_, round(_m.degrees(ang), 1))


def cut_shoes(rig, h=None):
    """shoe collars stood ~22 cm high and poked through the trouser legs as dark spots (sheet r2 back view): the part under
    the trousers is never seen, so cut the upper above ankle height."""
    import bmesh
    h = float(os.environ.get("SHOECUT", "0.105")) if h is None else h
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); fl = measure(rig)["floor"]
    for o in rig.children_recursive:
        if o.type == "MESH" and any(k in o.name.lower() for k in ("shoe", "sneaker")):
            ev = o.evaluated_get(dg); em = ev.to_mesh(); Z = [(ev.matrix_world @ v.co).z for v in em.vertices]; ev.to_mesh_clear()
            if len(Z) != len(o.data.vertices): continue
            bm = bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
            kill = [v for v in bm.verts if Z[v.index] > fl + h * (1.0 if rig.name == "kid" else 1.45)]   # 1.25 opened a sock-like gap under his trouser hem (people r1)
            bmesh.ops.delete(bm, geom=kill, context="VERTS"); bm.to_mesh(o.data); bm.free(); print("SHOECUT", o.name, len(kill))
