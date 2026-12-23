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
        "MUM_H": 1.58, "DAD_H": 1.82, "TOL_P": 0.03}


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
    if os.environ.get("GIRLNEUTRAL", "1") == "1":
        # the 'stand' mocap clip is an adult woman's sway: hips pushed back, knees bent, chest forward (side view, sheet r1).
        # A child stands straight and loose: zero the trunk and legs (rest = straight), keep a tiny knee give.
        from mathutils import Quaternion, Euler
        import math as _m
        for bn in ("pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "thigh_l", "thigh_r", "calf_l", "calf_r", "foot_l", "foot_r", "neck_01"):
            pb = kid.pose.bones.get(bn)
            if not pb: continue
            q = Quaternion((1, 0, 0, 0))
            if bn.startswith("calf"): q = Euler((_m.radians(3), 0, 0)).to_quaternion()
            pb.rotation_mode = "QUATERNION"; pb.rotation_quaternion = q
            for fr in (0, 1, 60, 200): pb.keyframe_insert("rotation_quaternion", frame=fr)
        bpy.context.scene.frame_set(1)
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
        setb("head", (hs, hs, hs)); setb("neck_01", (1.0, 0.85, 1.0))
        for s in ("l", "r"):
            setb("thigh_" + s, (1.04, ls, 1.04)); setb("calf_" + s, (1.04, ls, 1.04))
        m = measure(kid)
        f = SPEC["H"] / m["H"]; kid.scale = tuple(c * f for c in kid.scale)
        print("GIRLFIT it", it, "hs", round(hs, 3), "ls", round(ls, 3), {k: round(v, 3) for k, v in measure(kid).items()})
    bpy.context.view_layer.update()
    m = measure(kid)
    kid.location.z += loc[2] + 0.0 - m["floor"]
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
