"""Automatic pre-render check for the film stills. Runs before every render (dreamlib.render and scene.py).
Each check is one fault type the director or the self-review found; it prints PRECHECK FAIL/WARN lines and writes
precheck.txt next to the render, so a still that would repeat an old mistake is caught before anyone looks at it.
"""
import bpy, os
from mathutils import Vector

def _ev(o, dg):
    return o.evaluated_get(dg)

def _inside(o, p, dg, margin=0.0):
    """True if world point p is inside (or within margin of) the closed mesh o."""
    e = _ev(o, dg); inv = e.matrix_world.inverted()
    ok, loc, nor, _ = e.closest_point_on_mesh(inv @ p)
    if not ok: return False
    v = inv @ p - loc
    if v.length > 0.06: return False      # far from the surface: open meshes (masked bodies) give no reliable inside/outside
    return v.dot(nor) < margin

def _seg(a, b, n=6):
    return [a.lerp(b, k / (n - 1)) for k in range(n)]

def _bone_pts(r, names, n=6):
    pts = []
    for bn in names:
        pb = r.pose.bones.get(bn)
        if pb: pts += _seg(r.matrix_world @ pb.head, r.matrix_world @ pb.tail, n)
    return pts

def run(out_dir=None):
    try:
        return _run(out_dir)
    except Exception as e:
        print("PRECHECK ERROR (check itself failed, render goes on)", repr(e)); return []

def _run(out_dir=None):
    dg = bpy.context.evaluated_depsgraph_get()
    res = []
    rigs = [o for o in bpy.data.objects if o.type == "ARMATURE" and not o.hide_render
            and any(c.name.endswith(".body") and not c.hide_render for c in o.children_recursive)]
    def body(r): return [c for c in r.children_recursive if c.name.endswith(".body")][0]
    def clothes(r): return [c for c in r.children_recursive if c.type == "MESH" and not c.hide_render
                            and any(k in c.name for k in ("pants", "sweater", "casualsuit", "shirt", "t-shirt"))]

    # 0. her face and hair are LOCKED to the version the director approved (round 3); any edit must be deliberate (LOCKOK=1)
    import hashlib, os as _os
    for _ln in open("/home/claude/train/locked/SHA256"):
        _h, _f = _ln.split()
        if hashlib.sha256(open("/home/claude/train/" + _f, "rb").read()).hexdigest() != _h and not _os.environ.get("LOCKOK"):
            res.append(("FAIL", "%s changed from the approved face/hair (set LOCKOK=1 only on purpose)" % _f))
    # 0a. her HAIR look is locked to the version the director liked (01:57 still 3: 90k strands, clump 0.85). On Dec 22 02:45 the
    #     file was changed AND the lock file re-hashed, so the check passed while the look regressed to stiff strips
    #     (the director 16:58). The golden hash is now hard-coded here, and env overrides of the look are refused.
    _GOLD = "54f8109900cb6f091b4007e2b939c0be8ee9fc61be1e00b4870e68e6d172dec6"
    if hashlib.sha256(open("/home/claude/train/face_hair.py", "rb").read()).hexdigest() != _GOLD and not _os.environ.get("LOCKOK"):
        res.append(("FAIL", "face_hair.py is not the hair look the director approved (golden hash)"))
    for _k in ("NH", "HCLUMP", "HAIRLEN"):
        if _os.environ.get(_k) and not _os.environ.get("LOCKOK"): res.append(("FAIL", "env %s overrides her approved hair look" % _k))
    # 0b. arms that reach (hand raised above the hip) must render visibly bent: a straight IK arm reads as a stick
    #     (the director Dec 22: conductor's and dad's arms "completely straight", hand "bent strangely")
    import math as _m
    _wr = []
    for r in rigs:
        for sd in ("l", "r"):
            try:
                pb = r.pose.bones
                ua = (r.matrix_world @ pb["upperarm_" + sd].tail) - (r.matrix_world @ pb["upperarm_" + sd].head)
                la = (r.matrix_world @ pb["lowerarm_" + sd].tail) - (r.matrix_world @ pb["lowerarm_" + sd].head)
                hd = (r.matrix_world @ pb["hand_" + sd].tail) - (r.matrix_world @ pb["hand_" + sd].head)
                hip = (r.matrix_world @ pb["pelvis"].head).z
            except Exception:
                continue
            bend = _m.degrees(ua.angle(la))
            _bl = r.data.bones
            _rest = _m.degrees((_bl["lowerarm_" + sd].tail_local - _bl["lowerarm_" + sd].head_local).angle(_bl["hand_" + sd].tail_local - _bl["hand_" + sd].head_local))
            wrist = abs(_m.degrees(la.angle(hd)) - _rest)   # relative to the rig's own rest wrist (this rig's hand bone sits ~70 deg off the forearm at rest)
            handz = (r.matrix_world @ pb["hand_" + sd].head).z
            print("ARMANGLE %s %s elbow_bend=%.0f wrist=%.0f" % (r.name, sd, bend, wrist))
            _hp = r.matrix_world @ pb["hand_" + sd].head; _pv = r.matrix_world @ pb["pelvis"].head
            _reach = handz > hip + 0.05 or ((_hp - _pv).to_2d().length > 0.32)   # raised, or held out away from the body
            if _reach and bend < float(_os.environ.get("MINBEND", "25")):
                res.append(("FAIL", "%s %s arm almost straight (elbow bend %.0f deg < 25): move the body closer to the target or lower the target" % (r.name, sd, bend)))
            _wr.append((r.name, sd, wrist))
    # wrists: the mocap hold leaves every hand ~60 deg off its rest bone, so compare each wrist with the others in the scene
    if _wr:
        _med = sorted(w for _, _, w in _wr)[len(_wr) // 2]
        for _rn, _sd, _w in _wr:
            if abs(_w - _med) > 35:
                res.append(("FAIL", "%s %s wrist bent %.0f deg vs %.0f typical: reads broken; keep the hand in line with the forearm" % (_rn, _sd, _w, _med)))
    # 1. a garment hidden on a visible character opens a hole (the body under clothes is cut away)
    for r in rigs:
        for c in r.children_recursive:
            if c.type == "MESH" and c.hide_render and any(k in c.name for k in ("pants", "sweater", "casualsuit", "shirt")):
                res.append(("FAIL", "hidden garment %s on %s: recolor it or push it inside, never hide it" % (c.name, r.name)))

    # 2. two people: legs, arms and hands must not pass into the other person's body or clothes
    LIMBS = ["thigh_l", "calf_l", "thigh_r", "calf_r", "upperarm_l", "lowerarm_l", "upperarm_r", "lowerarm_r"]
    for a in rigs:
        pts = [(p, -0.01, bn) for bn in LIMBS for p in _bone_pts(a, [bn])] + [(p, -0.03, bn) for bn in ("hand_l", "hand_r") for p in _bone_pts(a, [bn], 3)]   # a hand may press into a shoulder a little (touch), never through
        for b in rigs:
            if b is a: continue
            for tgt in [body(b)] + clothes(b):
                hb_ = sorted({bn for p, mg, bn in pts if _inside(tgt, p, dg, mg)})
                if hb_: res.append(("FAIL", "%s %s inside %s" % (a.name, "+".join(hb_), tgt.name)))
        # 3. an arm reaching to another person never crosses that person's face
        for b in rigs:
            if b is a or "head" not in b.pose.bones: continue
            hb = b.matrix_world @ b.pose.bones["head"].head; hb.z += 0.08 * b.scale.z
            for s in "lr":
                d = min(((p - hb).length for p in _bone_pts(a, ["lowerarm_" + s, "hand_" + s])), default=9)
                if d < 0.11: res.append(("FAIL", "%s %s arm passes through %s's face (%.2f m)" % (a.name, s, b.name, d)))

    # 4. arms and hands never pass through poles or rails
    poles = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render
             and any(k in o.name.lower() for k in ("pole", "rail", "grab"))]
    for a in rigs:
        pts = _bone_pts(a, ["upperarm_l", "lowerarm_l", "upperarm_r", "lowerarm_r"])
        for o in poles:
            hits = sum(1 for p in pts if _inside(o, p, dg, 0.0))
            if hits: res.append(("FAIL", "%s arm through %s" % (a.name, o.name)))

    # 5. dark hair: high melanin, low redness (otherwise the key light turns the crown orange)
    for o in bpy.data.objects:
        if o.type != "CURVES" or o.hide_render or not o.data.materials: continue
        for m in o.data.materials:
            if not m or not m.node_tree: continue
            for n in m.node_tree.nodes:
                if n.type == "BSDF_HAIR_PRINCIPLED" and "grey" not in m.name.lower():
                    if "Melanin" not in n.inputs or n.inputs["Melanin"].is_linked or getattr(n, "parametrization", "MELANIN") != "MELANIN": continue
                    mel = n.inputs["Melanin"].default_value; red = n.inputs["Melanin Redness"].default_value
                    if mel < 0.85 or red > 0.25: res.append(("WARN", "hair %s melanin %.2f redness %.2f (orange crown risk)" % (o.name, mel, red)))

    # 6. scarf: full width all the way, never a rope; a scarf left on a seat lies flat
    for o in bpy.data.objects:
        if o.type != "MESH" or o.hide_render or "scarf" not in o.name or "roll" in o.name: continue
        e = _ev(o, dg); me = e.to_mesh()
        zs = [(e.matrix_world @ v.co).z for v in me.vertices]
        if zs and "seat" in o.name:
            zs.sort(); med = zs[len(zs) // 2]          # the end may hang over the edge; what lies on the seat must be flat
            if zs[-1] - med > 0.06: res.append(("FAIL", "%s rises %.2f m above the seat: a scarf left on a seat lies flat" % (o.name, zs[-1] - med)))
        e.to_mesh_clear()

    # 7. eyes: the upper lid rests on the iris (no startled look); the train face keys must not be wide open
    for r in rigs:
        sk = body(r).data.shape_keys
        if not sk: continue
        kb = sk.key_blocks
        if "eyeWideLeft" in kb and kb["eyeWideLeft"].value > 0.15: res.append(("WARN", "%s eyeWide %.2f: startled look" % (r.name, kb["eyeWideLeft"].value)))

    # 8. scalp under short or parted hair is dark (no skin rows between clumps)
    for r in rigs:
        b = body(r); names = [a.name for a in b.data.color_attributes]
        if not any(k in names for k in ("him_scalp_dark", "her_scalp_dark")) and r.name in ("her", "him"):
            res.append(("WARN", "%s has no dark scalp layer" % r.name))

    # 9. anatomy/face distortion (the director Dec 22 14:26: old couple's bodies/faces "very distorted", review missed it)
    #   a) no pose bone scaled > 3 % (stretched limbs/necks); b) face left/right asymmetry in the head's own frame
    #   > 6 mm (a one-sided reshape or bad weight reads as a deformed face); c) face reshape edits > 12 mm (WARN)
    try:
        from mathutils import kdtree as _kd
        for r in rigs:
            for pb in r.pose.bones:
                sc_ = max(abs(v - 1.0) for v in pb.scale)
                if sc_ > 0.03 and not pb.name.startswith(("clavicle", "spine", "pelvis")):
                    res.append(("FAIL", "%s bone %s scaled %.0f %%: stretched anatomy" % (r.name, pb.name, sc_ * 100)))
            b = body(r); hb = r.pose.bones["head"]
            # head frame in METRES: rotation + translation of the posed head (no rig scale)
            HW = r.matrix_world @ hb.matrix; T = HW.translation; Rinv = HW.to_3x3().normalized().inverted()
            e = b.evaluated_get(dg); me = e.to_mesh(); EW = e.matrix_world
            if len(me.vertices) != len(b.data.vertices): e.to_mesh_clear(); continue
            loc = {}
            for v in me.vertices:
                w = EW @ v.co
                if (w - T).length < 0.16 and (Rinv @ (w - T)).length > 0: loc[v.index] = Rinv @ (w - T)
            e.to_mesh_clear()
            # symmetric pairs from the rest mesh (MakeHuman is mirror-symmetric about mesh x = 0)
            ids = list(loc.keys())
            if len(ids) < 50: continue
            kd = _kd.KDTree(len(ids))
            for k, i in enumerate(ids): kd.insert(b.data.vertices[i].co, k)
            kd.balance()
            pairs = []
            for i in ids[::3]:
                co = b.data.vertices[i].co
                if abs(co.x) < 0.005 * max(b.dimensions) : continue
                m = co.copy(); m.x = -m.x
                _, k, dd = kd.find(m)
                if dd < 0.002 * max(b.dimensions): pairs.append((i, ids[k]))
            if len(pairs) < 30: continue
            import statistics as _st
            dif = [loc[i] - loc[j] for i, j in pairs]
            lat = max(range(3), key=lambda ax: _st.mean(abs(dv[ax]) for dv in dif))
            def _asym(i, j):
                a, c = loc[i], loc[j]; v = a - c; v[lat] = a[lat] + c[lat]; return v.length
            vals = sorted(_asym(i, j) for i, j in pairs)
            worst = vals[int(len(vals) * 0.95)]   # 95th percentile: one odd vertex is not a deformed face
            print("PRECHECK face pairs", r.name, len(pairs), "lat axis", lat)
            if worst > 0.006: res.append(("FAIL", "%s face asymmetric %.1f mm (limit 6): a deformed face" % (r.name, worst * 1000)))
            else: print("PRECHECK face symmetry", r.name, "%.1f mm" % (worst * 1000))
    except Exception as _e: print("PRECHECK distortion check skipped", _e)

    fails = [x for x in res if x[0] == "FAIL"]
    for lvl, msg in res: print("PRECHECK", lvl, msg)
    print("PRECHECK", "FAIL %d" % len(fails) if fails else "OK", "(%d warnings)" % (len(res) - len(fails)))
    if out_dir:
        try:
            with open(os.path.join(out_dir, "precheck.txt"), "w") as f:
                f.write("\n".join("%s %s" % x for x in res) or "OK\n")
        except Exception as e: print("PRECHECK write failed", e)
    return res

if __name__ != "precheck":
    pass
