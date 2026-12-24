"""Sewn-garment detail as drawn lines (the director Dec 24 01:15: trousers must read as real trousers; shirt, trousers and shoes need
their real construction). Refs: jeans (waistband, fly J-stitch, front scoop pockets, outseam, hem), crew-neck tee (rib neckband,
double-needle hems, shoulder and side seams), sneakers (sole line, toe cap, lace rows). Marks Freestyle edge marks on the garment
meshes, in rig space, and adds an 'seams' line set that draws only marked edges (thinner, a little lighter than the outline)."""
import bpy, bmesh, math, os
from mathutils import Vector

def _kind(n):
    n = n.lower()
    if any(k in n for k in ("pant", "jean", "trouser")): return "pants"
    if any(k in n for k in ("shoe", "sneaker", "boot")): return "shoes"
    if "teeth" in n or "tongue" in n: return None
    if any(k in n for k in ("shirt", "t-shirt", "sweater", "casualsuit", "top", "blouse")): return "top"
    return None

def _mark(ob, rig):
    kind = _kind(ob.name)
    if not kind or ob.type != "MESH": return 0
    me = ob.data; bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    M = rig.matrix_world.inverted() @ ob.matrix_world   # rig space: x side, -y front, z up (rest frame of a standing figure)
    # pose-independent enough: use the evaluated (posed) positions so lines follow the body
    mods = [(m, m.show_viewport) for m in ob.modifiers if m.type != "ARMATURE"]
    for m, _ in mods: m.show_viewport = False   # same vertex order as the mesh: only the armature deforms for the measure
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg); em = ev.to_mesh()
    for m, v in mods: m.show_viewport = v
    if len(em.vertices) != len(me.vertices): print("SEAMS count", ob.name, len(em.vertices), len(me.vertices)); ev.to_mesh_clear(); bm.free(); return 0
    P = [M @ v.co for v in em.vertices]; N = [(M.to_3x3() @ v.normal).normalized() for v in em.vertices]; ev.to_mesh_clear()
    zs = [p.z for p in P]; z0, z1 = min(zs), max(zs); H = z1 - z0
    xs = [p.x for p in P]; xc = (min(xs) + max(xs)) / 2
    top_ = [p.x for p in P if p.z > z1 - 0.05] or xs; HW = (max(top_) - min(top_)) / 2
    yfront = min(p.y for p in P)
    KNEES = [((rig.pose.bones[b].head).z, (rig.pose.bones[b].head).x) for b in ("calf_l", "calf_r") if b in rig.pose.bones]
    fm = None; hits = []
    planes = []
    if kind == "pants":
        planes += [z1 - 0.035, z1 - 0.012, z0 + 0.035]                      # waistband top stitch + lower edge, hem stitch
    if kind == "top":
        pass   # hems, cuffs and neckline: stitched by distance from the cloth's own edge (below); a flat plane cut a wavy knit hem into jagged bits (people r1)
    if kind == "shoes":
        planes += [z0 + 0.024]                                               # sole / upper join
    tol = 0.0045
    PIT = min([rig.pose.bones[b].head.z for b in ("upperarm_l", "upperarm_r") if b in rig.pose.bones] or [z1]) - 0.07   # side seams stop below the armpit (sheet r3: broken triangles under the sleeves)
    collar = set()
    if kind == "top":
        bverts = [v.index for v in bm.verts if v.is_boundary and (P[v.index].z > z1 - 0.12 or P[v.index].z < z0 + 0.03)]   # neckline + bottom hem only: interior asset edges (knit panels) gave stray marks over her chest (people r2)
        if bverts:
            from mathutils.kdtree import KDTree
            kd = KDTree(len(bverts))
            for i, vi in enumerate(bverts): kd.insert(P[vi], i)
            kd.balance()
            for v in bm.verts:
                if True:
                    _, _, dist = kd.find(P[v.index])
                    if 0.010 < dist < 0.018: collar.add(v.index)
    n = 0
    for e in bm.edges:
        a, b = P[e.verts[0].index], P[e.verts[1].index]
        hit = False
        for zp in planes:
            if abs(a.z - zp) < tol and abs(b.z - zp) < tol and abs(a.z - b.z) < tol * 0.8: hit = True
        na, nb = N[e.verts[0].index], N[e.verts[1].index]
        if e.verts[0].index in collar and e.verts[1].index in collar: hit = True   # rib neckband stitch
        if kind in ("pants", "top"):   # side seams: where the surface faces straight sideways, running vertically
            if abs(na.x) > 0.97 and abs(nb.x) > 0.97 and abs(a.z - b.z) > math.hypot(a.x - b.x, a.y - b.y) * 3 and (kind == "pants" or (z0 + 0.04 < min(a.z, b.z) and max(a.z, b.z) < PIT)): hit = True
        if kind == "pants":   # fly: a short J down the front centre; front scoop pockets; soft folds at the knee fronts
            fz = z1 - 0.035; hw = HW
            if abs(a.x - xc) < 0.006 and abs(b.x - xc) < 0.006 and fz - 0.32 * hw < a.z < fz and na.y < -0.6: hit = True
            for sx in (-1, 1):
                u = lambda p: ((p.x - xc) * sx) / hw
                if all(0.3 < u(p) < 0.92 and (fz - 0.6 * hw) < p.z < fz + 0.005 for p in (a, b)) and na.y < -0.25 and nb.y < -0.25:
                    zc = lambda p: fz - 0.6 * hw * (((u(p) - 0.3) / 0.62) ** 1.8)
                    if abs(a.z - zc(a)) < 0.006 and abs(b.z - zc(b)) < 0.006: hit = True
            for kz, kx in KNEES:   # two short horizontal folds above each knee front
                for dz in (0.03, 0.055):
                    if all(abs(p.z - (kz + dz)) < 0.004 and abs(p.x - kx) < 0.035 for p in (a, b)) and na.y < -0.5: hit = True
        if kind == "shoes":   # three lace bars across the instep + the sole join
            if na.z > 0.5 and nb.z > 0.5 and abs(a.x - b.x) > abs(a.y - b.y) * 1.5 and any(abs(a.z - (z0 + zz)) < 0.003 and abs(b.z - (z0 + zz)) < 0.003 for zz in (0.07, 0.082, 0.094)) and min(a.y, b.y) < yfront + 0.09: hit = True
        if hit: hits.append(e.index); n += 1
    bm.free()
    if hits:   # Blender 4+/5: Freestyle edge marks are the bool edge attribute 'freestyle_edge'
        at = me.attributes.get("freestyle_edge") or me.attributes.new("freestyle_edge", "BOOLEAN", "EDGE")
        vals = [False] * len(me.edges); [vals.__setitem__(i, True) for i in hits if i < len(vals)]
        at.data.foreach_set("value", vals)
    return n

def flat_hem(ob, rig):
    """her knit came to a point front and back with skin bands above the trousers (people r1): a straight hem that sits
    on the hips. Clamp the rest-pose verts below the hem height up to it (same armature, so the posed hem follows)."""
    pants = [o for o in rig.children_recursive if o.type == "MESH" and _kind(o.name) == "pants"]
    if not pants: return
    ptop = max((pants[0].matrix_world @ v.co).z for v in pants[0].data.vertices)   # rest-space top of the trousers
    zh = ptop - float(os.environ.get("HEMDROP", "0.09"))
    Mi = ob.matrix_world.inverted(); n = 0
    for v in ob.data.vertices:
        w = ob.matrix_world @ v.co
        if w.z < zh: w.z = zh; v.co = Mi @ w; n += 1
    print("FLATHEM", ob.name, n, round(zh, 3))

def apply(scene):
    tot = {}
    for rig in [o for o in bpy.data.objects if o.type == "ARMATURE" and not o.hide_render]:
        for ob in rig.children_recursive:
            if ob.type == "MESH" and "sweater" in ob.name.lower() and os.environ.get("FLATHEM", "1") == "1":
                try: flat_hem(ob, rig)
                except Exception as e: print("FLATHEM fail", e)
    for ob in bpy.data.objects:   # her knit: the body poked through at the chest as a skin-coloured hexagon (people sheet r1)
        if ob.type == "MESH" and _kind(ob.name) in ("top", "pants"):   # small holes in the asset mesh (the hexagon on her chest was a 6-sided hole)
            bm = bmesh.new(); bm.from_mesh(ob.data)
            r_ = bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=10)
            if r_["faces"]: print("HOLEFILL", ob.name, len(r_["faces"])); bm.to_mesh(ob.data)
            bm.free()
        if ob.type == "MESH" and "sweater" in ob.name.lower() and "inflate" not in ob.modifiers:
            d = ob.modifiers.new("inflate", "DISPLACE"); d.strength = float(os.environ.get("KNITPUFF", "0.006")); d.mid_level = 0.0
    for rig in [o for o in bpy.data.objects if o.type == "ARMATURE" and not o.hide_render]:
        for ob in rig.children_recursive:
            if ob.type == "MESH" and not ob.hide_render and _kind(ob.name):
                try:
                    k = _mark(ob, rig)
                    if _kind(ob.name) in ("pants", "top") and os.environ.get("SEAMTUBES", "1") == "1": k += 1000 * surface_lines(rig, ob, _kind(ob.name))
                    if k: tot[ob.name] = k
                except Exception as e: print("SEAMS fail", ob.name, e)
    vl = scene.view_layers[0]; fs = vl.freestyle_settings
    if "seams" not in fs.linesets:
        ls = fs.linesets.new("seams"); ls.select_by_visibility = True; ls.select_by_edge_types = True
        for a in ("select_silhouette", "select_border", "select_crease", "select_contour", "select_external_contour", "select_material_boundary"):
            if hasattr(ls, a): setattr(ls, a, False)
        ls.select_edge_mark = True
        st = bpy.data.linestyles.new("seam_ink"); st.color = (1, 0, 0) if os.environ.get("SEAMDBG") else (0.22, 0.12, 0.13); st.thickness = fs.linesets[0].linestyle.thickness * float(os.environ.get("SEAMW", "0.6")); st.alpha = 0.85
        ls.linestyle = st
    print("SEAMS", tot)


# ---- drawn-on lines that follow the cloth (pockets, knee folds): the mesh has no edges there, so a thin ink tube is laid on the surface
def _ink_mat():
    m = bpy.data.materials.get("seam_tube")
    if m: return m
    m = bpy.data.materials.new("seam_tube"); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = (1, 0, 0, 1) if os.environ.get("SEAMDBG") else (0.07, 0.035, 0.04, 1); e.inputs[1].default_value = 1.0
    nt.links.new(e.outputs[0], o.inputs[0]); return m

def _tube(name, pts, r):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 1
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts): sp.points[i].co = (p.x, p.y, p.z, 1)
    ob = bpy.data.objects.new(name, cu); bpy.context.scene.collection.objects.link(ob); cu.materials.append(_ink_mat()); return ob

def surface_lines(rig, ob, kind):
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg)
    bvh = BVHTree.FromObject(ev, dg); Mw = ob.matrix_world; Mi = Mw.inverted(); R = rig.matrix_world
    def snap(p_rig):   # rig space -> nearest cloth point, lifted 1.5 mm off it
        pw = R @ p_rig; loc, n, i, d = bvh.find_nearest(Mi @ pw)
        if loc is None: return None
        return Mw @ (loc + n.normalized() * 0.0015)
    pb = rig.pose.bones; sc = R.to_scale().x
    me = ev.to_mesh(); P = [rig.matrix_world.inverted() @ (Mw @ v.co) for v in me.vertices]; ev.to_mesh_clear()
    z1 = max(p.z for p in P); xc = (max(p.x for p in P) + min(p.x for p in P)) / 2
    top_ = [p for p in P if p.z > z1 - 0.05]; HW = (max(p.x for p in top_) - min(p.x for p in top_)) / 2; yf = min(p.y for p in top_)
    lines = []
    r = 0.0016 / max(sc, 1e-3) * sc
    if kind == "pants":
        fz = z1 - 0.035
        for sx in (-1, 1):   # front scoop pocket: from the waistband 0.3 hw out, curving down to the outseam
            pts = []
            for t in [i / 10 for i in range(11)]:
                u = 0.3 + 0.65 * t; z = fz - 0.55 * HW * (t ** 1.7)
                pts.append(Vector((xc + sx * u * HW, yf - 0.04, z)))
            lines.append(pts)
        for b in ("calf_l", "calf_r"):   # soft folds just above each knee and at the back of the knee
            if b not in pb: continue
            k = pb[b].head
            for dz, w, yy in ((0.035, 0.035, -0.09), (0.06, 0.028, -0.09), (0.0, 0.03, 0.09)):
                lines.append([Vector((k.x + w * (i / 4 - 0.5) * 2, k.y + yy, k.z + dz + 0.006 * math.sin(i / 4 * math.pi))) for i in range(5)])
    if kind == "top":   # short-sleeve hem stitch and the shoulder seam on both sides
        for s in ("l", "r"):
            b = "upperarm_" + s
            if b not in pb: continue
            h = pb[b].head; t_ = pb[b].tail; d = (t_ - h).normalized(); L_ = (t_ - h).length
            near = [ (p - h).dot(d) for p in P if 0 < (p - h).dot(d) < L_ and ((p - h) - d * (p - h).dot(d)).length < 0.075 ]
            if not near: continue
            c = h + d * (max(near) - 0.012)   # double-needle stitch just above the sleeve opening
            ax1 = d.orthogonal().normalized(); ax2 = d.cross(ax1)
            lines.append([c + (ax1 * math.cos(a) + ax2 * math.sin(a)) * 0.07 for a in [i / 12 * 2 * math.pi for i in range(13)]])
    NSEAM = len(lines)   # lines before this are construction seams; after it, softer drawn folds
    if kind == "top":   # refs (tees and knits on a standing figure): drag folds from the armpit toward the chest, soft waist
        # folds where the hem gathers, crook-of-elbow folds on long sleeves
        sp1 = pb["spine_01"].head if "spine_01" in pb else None; mid = pb["spine_03"].head if "spine_03" in pb else None
        for s, sg in (("l", 1), ("r", -1)):
            b = "upperarm_" + s
            if b not in pb or mid is None: continue
            ua = pb[b].head; inward = Vector((mid.x - ua.x, 0, 0)).normalized()
            for k2, (dz, ln) in enumerate(() if os.environ.get("PITFOLDS", "0") != "1" else ((0.045, 0.04), (0.065, 0.028))):   # snapped into scribbles on the chest (sheet r3): off
                A = ua - inward * 0.005 + Vector((0, -0.06, -dz)); B = A + inward * ln * 0.8 + Vector((0, 0, -ln * 0.5))
                lines.append([A.lerp(B, i / 5) + Vector((0, -0.01 * math.sin(i / 5 * math.pi), 0)) for i in range(6)])
            if sp1 is not None:
                for dz in (0.0, 0.03):
                    c = Vector((sp1.x + sg * HW * 0.55, sp1.y - 0.08, sp1.z + 0.02 + dz))
                    lines.append([c + Vector((sg * 0.035 * (i / 4 - 0.5) * 2, 0, 0.008 * math.sin(i / 4 * math.pi * 2))) for i in range(5)])
            lb = "lowerarm_" + s
            if lb in pb:
                e = pb[lb].head; d = (pb[lb].tail - e).normalized(); ax = d.orthogonal().normalized()
                near = [p_ for p_ in P if (p_ - e).length < 0.06]
                if len(near) > 20:   # long sleeve: two crook folds
                    for dd in (-0.02, 0.015):
                        c = e + d * dd
                        lines.append([c + (ax * math.cos(a) + d.cross(ax) * math.sin(a)) * 0.06 for a in [math.pi * (0.25 + 0.5 * i / 6) for i in range(7)]])
    n = 0
    for k_, pts in enumerate(lines):
        sp = [snap(p) for p in pts]; sp = [p for p in sp if p is not None]
        # keep only points really on the cloth near where we aimed (rays that snapped across the body break the line)
        if len(sp) >= 3: _tube("seam_%s_%s_%d" % (ob.name, kind, k_), sp, (0.0011 if k_ < NSEAM else 0.0007) * (1.0 if "kid" in ob.name else 1.25)); n += 1
    return n
