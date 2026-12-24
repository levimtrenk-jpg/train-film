"""Automatic pre-render checks for people (coord. review r50: cut heads, arms ending in stubs, hands lost in clothes).
Prints PRECHECK lines; with PRECHECK_STRICT=1 a failure stops the render."""
import bpy, os
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view


def _vis(sc, cam, p, margin=0.0):
    v = world_to_camera_view(sc, cam, p)
    return v.z > 0 and margin <= v.x <= 1 - margin and margin <= v.y <= 1 - margin, v


def run(sc):
    cam = sc.camera; dg = bpy.context.evaluated_depsgraph_get(); bad = []
    for rig in [o for o in bpy.data.objects if o.type == "ARMATURE" and o.name in ("him", "her", "kid") and not o.hide_render]:
        pb = rig.pose.bones
        if "head" not in pb: continue
        top = rig.matrix_world @ pb["head"].tail; chin = rig.matrix_world @ pb["head"].head
        it, vt = _vis(sc, cam, top); ic, vc = _vis(sc, cam, chin)
        if ic and not it and vt.y > 1: bad.append("HEADCUT %s (top of head above frame)" % rig.name)
        for s in ("l", "r"):
            fa = "lowerarm_" + s; hd = "hand_" + s
            if fa not in pb or hd not in pb: continue
            ef, _ = _vis(sc, cam, rig.matrix_world @ pb[fa].head, 0.02)
            hp = rig.matrix_world @ pb[hd].tail
            eh, vh = _vis(sc, cam, hp, 0.01)
            if ef and not eh: bad.append("HANDOUT %s %s (forearm in frame, hand outside)" % (rig.name, s)); continue
            if ef and eh:   # is the hand hidden behind something that is not this person?
                o = cam.matrix_world.translation; d = (hp - o); L = d.length; d.normalize()
                hit, loc, nrm, idx, ob, mx = sc.ray_cast(dg, o, d, distance=L - 0.03)
                if hit and ob is not None and not (ob.name.startswith(rig.name + ".") or ob.name.startswith(rig.name + "_") or ob.parent == rig):
                    bad.append("HANDHIDDEN %s %s behind %s" % (rig.name, s, ob.name))
    for b in bad: print("PRECHECK", b)
    print("PRECHECK people", "FAIL %d" % len(bad) if bad else "pass")
    if bad and os.environ.get("PRECHECK_STRICT") == "1": raise SystemExit("PRECHECK failed")
    return bad
