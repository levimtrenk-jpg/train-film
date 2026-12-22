# Real strand hair (Cycles curves) grown along an MPFB hair-card shell, following its UV flow.
import bpy, math, random
def HEAD(rig):
    return "head" if "head" in rig.data.bones else "Head"
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

def _flow(me, poly, uvl, mw3):
    # 3D direction of increasing UV v on a polygon (texture v runs along the hair on MakeHuman cards)
    lp = list(poly.loop_indices)[:3]
    p = [me.vertices[me.loops[i].vertex_index].co for i in lp]
    t = [uvl[i].uv for i in lp]
    e1, e2 = p[1] - p[0], p[2] - p[0]
    d1, d2 = t[1] - t[0], t[2] - t[0]
    det = d1.x * d2.y - d2.x * d1.y
    if abs(det) < 1e-12: return None
    # dP/dv
    dv = (e2 * d1.x - e1 * d2.x) / det
    v = mw3 @ dv
    return v.normalized() if v.length > 1e-9 else None

def make_strands(card, head_bone, rig, count=30000, length=(0.03, 0.06), layer=(0.0005, 0.004), step=0.004,
                 melanin=0.8, redness=0.3, rough=0.35, radius=(0.00009, 0.00002), seed=1, name=None, crown=None, sign=1.0):
    rnd = random.Random(seed)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = card.evaluated_get(dg); me = ev.to_mesh()
    mw = card.matrix_world; mw3 = mw.to_3x3()
    uvl = me.uv_layers.active.data
    verts = [mw @ v.co for v in me.vertices]
    polys = [tuple(p.vertices) for p in me.polygons]
    tree = BVHTree.FromPolygons(verts, polys)
    flows = [_flow(me, p, uvl, mw3) for p in me.polygons]
    areas = [p.area * mw3.determinant() ** (2 / 3) for p in me.polygons]
    cents = [mw @ p.center for p in me.polygons]
    if crown is None:
        zs = max(c.z for c in cents); crown = Vector((sum(c.x for c in cents) / len(cents), sum(c.y for c in cents) / len(cents) + 0.02, zs))
    # orient each face flow away from the crown, smooth with neighbours' sign
    for i, f in enumerate(flows):
        if f is not None and f.dot(cents[i] - crown) * sign < 0: flows[i] = -f
    tot = sum(areas); cum = []; a = 0
    for x in areas: a += x; cum.append(a)
    import bisect
    curves_pts = []
    for k in range(count):
        r = rnd.random() * tot; i = min(len(cum) - 1, bisect.bisect_left(cum, r))
        p = me.polygons[i]; vs = [verts[j] for j in p.vertices]
        w = [rnd.random() for _ in vs]; s = sum(w); pt = sum((v * (x / s) for v, x in zip(vs, w)), Vector())
        L = rnd.uniform(*length); off = rnd.uniform(*layer)
        jit = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))) * 0.25
        if rnd.random() < 0.02: off += rnd.uniform(0.003, 0.008)  # a few flyaways
        pts = []; cur = pt; n = int(max(4, L / step))
        ok = True
        for s_ in range(n + 1):
            loc, nor, fi, dist = tree.find_nearest(cur)
            if loc is None or flows[fi] is None: ok = False; break
            pts.append(loc + nor * off)
            d = (flows[fi] + jit).normalized()
            d = d - nor * d.dot(nor)
            if d.length < 1e-6: break
            cur = loc + d.normalized() * (L / n)
        if ok and len(pts) >= 4: curves_pts.append(pts)
    ev.to_mesh_clear()
    nm = name or (card.name + ".strands")
    cv = bpy.data.hair_curves.new(nm) if hasattr(bpy.data, "hair_curves") else bpy.data.curves.new(nm, 'CURVES')
    sizes = [len(c) for c in curves_pts]
    cv.add_curves(sizes)
    flat = [p for c in curves_pts for p in c]
    hb = rig.matrix_world @ rig.pose.bones[head_bone].matrix
    inv = hb.inverted()
    cv.attributes["position"].data.foreach_set("vector", [x for p in flat for x in (inv @ p)])
    rads = []
    for c in curves_pts:
        m = len(c)
        rads += [radius[0] + (radius[1] - radius[0]) * (j / (m - 1)) for j in range(m)]
    ra = cv.attributes.get("radius") or cv.attributes.new("radius", 'FLOAT', 'POINT')
    ra.data.foreach_set("value", rads)
    ob = bpy.data.objects.new(nm, cv)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = rig; ob.parent_type = 'BONE'; ob.parent_bone = head_bone
    bpy.context.view_layer.update()
    ob.matrix_world = hb
    m = bpy.data.materials.new(nm + ".mat"); m.use_nodes = True; nt = m.node_tree
    for n_ in list(nt.nodes):
        if n_.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n_)
    hb_ = nt.nodes.new("ShaderNodeBsdfHairPrincipled")
    try: hb_.model = 'CHIANG'
    except Exception: pass
    hb_.parametrization = 'MELANIN'
    hb_.inputs["Melanin"].default_value = melanin
    hb_.inputs["Melanin Redness"].default_value = redness
    hb_.inputs["Roughness"].default_value = rough
    if "Random Color" in hb_.inputs: hb_.inputs["Random Color"].default_value = 0.15
    if "Random Roughness" in hb_.inputs: hb_.inputs["Random Roughness"].default_value = 0.2
    out = [n_ for n_ in nt.nodes if n_.type == 'OUTPUT_MATERIAL'][0]
    nt.links.new(hb_.outputs[0], out.inputs["Surface"])
    cv.materials.append(m)
    return ob, len(curves_pts)

def darken_card(card, rgb=(0.035, 0.025, 0.018)):
    """The card shell stays as a dark under-layer so no scalp shows between strands."""
    m = card.active_material
    if not m or not m.use_nodes: return
    for n in m.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            for l in list(n.inputs["Base Color"].links): m.node_tree.links.remove(l)
            n.inputs["Base Color"].default_value = (*rgb, 1)
            n.inputs["Roughness"].default_value = 0.8

def _tree(ob, dg):
    ev = ob.evaluated_get(dg); me = ev.to_mesh()
    vs = [ob.matrix_world @ v.co for v in me.vertices]; ps = [tuple(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    return BVHTree.FromPolygons(vs, ps), vs, ps

def make_scalp_hair(body, card, rig, count=60000, length=(0.025, 0.06), side_len=0.012, crown=None, front_comb=0.6,
                    melanin=0.85, redness=0.25, rough=0.32, radius=(0.00008, 0.00002), step=0.0035, seed=2, fill=0.85,
                    gravity=0.35, name=None, frizz=0.08, sweep=(0.0, 0.0, 0.0), sweep_top=0.0, back_comb=0.0, hairline=None):
    """Strands rooted on the scalp (where the card shell covers the head), lying along the head and
    rising toward the card shell, so the haircut keeps the card's silhouette but reads as real hair."""
    rnd = random.Random(seed)
    dg = bpy.context.evaluated_depsgraph_get()
    btree, bv, bp = _tree(body, dg)
    ctree, cv_, cp = _tree(card, dg)
    hb = rig.matrix_world @ rig.pose.bones[HEAD(rig)].matrix
    hc = hb @ Vector((0, rig.pose.bones[HEAD(rig)].length * 0.4, 0))
    up = (hb.to_3x3() @ Vector((0, 1, 0))).normalized()
    fwd = Vector((0, -1, 0))
    if crown is None:
        crown = hc + up * 0.09 + Vector((0, 0.04, 0))
    # scalp faces = head faces whose normal ray meets the card shell within 4 cm
    sc_faces = []; areas = []
    for i, p in enumerate(bp):
        if len(p) < 3: continue
        c = sum((bv[j] for j in p), Vector()) / len(p)
        if (c - hc).length > 0.16: continue
        n = (bv[p[1]] - bv[p[0]]).cross(bv[p[2]] - bv[p[0]])
        if n.length < 1e-12: continue
        n.normalize()
        if n.dot(c - hc) < 0: n = -n
        h = ctree.ray_cast(c + n * 0.001, n, 0.04)
        if h[0] is not None:
            sc_faces.append((i, n)); areas.append(n.length * ((bv[p[1]] - bv[p[0]]).cross(bv[p[2]] - bv[p[0]])).length / 2)
    if hairline is not None:
        keep = [(f, n) for f, n in sc_faces if not ((sum((bv[j] for j in bp[f]), Vector()) / len(bp[f]) - hc).dot(fwd) > hairline[0] and (sum((bv[j] for j in bp[f]), Vector()) / len(bp[f]) - hc).dot(up) < hairline[1])]
        areas = [areas[i] for i, fn in enumerate(sc_faces) if fn in keep]; sc_faces = keep
    # dark scalp base so no skin shows between strands
    bm_v = []; bm_f = []; vmap = {}
    for f, n in sc_faces:
        idx = []
        for j in bp[f]:
            if j not in vmap:
                vmap[j] = len(bm_v); bm_v.append(bv[j])
            idx.append(vmap[j])
        bm_f.append(idx)
    vn = [Vector() for _ in bm_v]
    for (f, n), idx in zip(sc_faces, bm_f):
        for i in idx: vn[i] += n
    bm_v = [v + nn.normalized() * 0.0007 for v, nn in zip(bm_v, vn)]
    me2 = bpy.data.meshes.new((name or "hair") + ".scalp"); me2.from_pydata([tuple(v) for v in bm_v], [], bm_f); me2.update()
    sb = bpy.data.objects.new(me2.name, me2); bpy.context.scene.collection.objects.link(sb)
    for poly in me2.polygons: poly.use_smooth = True
    sm = bpy.data.materials.new(me2.name + ".mat"); sm.use_nodes = True
    pb_ = sm.node_tree.nodes["Principled BSDF"]
    pb_.inputs["Base Color"].default_value = (0.02 + 0.03 * (1 - melanin), 0.014 + 0.02 * (1 - melanin), 0.01, 1); pb_.inputs["Roughness"].default_value = 0.7
    me2.materials.append(sm)
    sb.parent = rig; sb.parent_type = 'BONE'; sb.parent_bone = HEAD(rig)
    bpy.context.view_layer.update(); sb.matrix_world = Matrix.Identity(4)
    import bisect
    cum = []; a = 0
    for x in areas: a += x; cum.append(a)
    strands = []
    for k in range(count):
        r = rnd.random() * a; fi, nrm = sc_faces[min(len(cum) - 1, bisect.bisect_left(cum, r))]
        p = bp[fi]; w = [rnd.random() for _ in p]; s = sum(w)
        root = sum((bv[j] * (x / s) for j, x in zip(p, w)), Vector())
        rel = root - hc
        lowness = max(0.0, min(1.0, (-(rel.dot(up)) + 0.02) / 0.08))  # 0 top .. 1 low sides/back
        L = rnd.uniform(*length) * (1 - lowness) + side_len * rnd.uniform(0.7, 1.3) * lowness
        n_steps = max(3, int(L / step))
        pts = []; cur = root.copy()
        # per-strand jitter direction
        jit = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))) * 0.25
        for s_ in range(n_steps + 1):
            t = s_ / n_steps
            loc, nor, fi2, dist = btree.find_nearest(cur)
            if loc is None: break
            if nor.dot(loc - hc) < 0: nor = -nor
            hit = ctree.ray_cast(loc + nor * 0.0005, nor, 0.05)
            shell = (hit[3] if hit[0] is not None else 0.004)
            hgt = 0.0006 + shell * fill * (t ** 0.6) * rnd.uniform(0.6, 1.0) if s_ else 0.0003
            pts.append(loc + nor * hgt + Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))) * frizz * 0.001 * t)
            # flow: away from the crown along the surface, fringe combed forward, plus gravity
            d = (loc - crown)
            top = max(0.0, 1 - lowness)
            frontness = max(0.0, min(1.0, (loc - hc).dot(fwd) / 0.08 + 0.3))
            if back_comb:
                d = d * (1 - frontness * back_comb) + (-fwd + up * 0.6) * frontness * back_comb * d.length
            d = d + fwd * front_comb * max(0.0, (loc - hc).dot(fwd)) * 4 + Vector((0, 0, -gravity)) * (0.03 + lowness * 0.05) + jit * 0.03 + Vector(sweep) * sweep_top * top * 0.05
            d = d - nor * d.dot(nor)
            if d.length < 1e-6: break
            cur = loc + d.normalized() * (L / n_steps)
        if len(pts) >= 4: strands.append(pts)
    nm = name or (body.name.split(".")[0] + ".hair_strands")
    cv = bpy.data.hair_curves.new(nm)
    cv.add_curves([len(c) for c in strands])
    inv = hb.inverted()
    flat = [inv @ q for c in strands for q in c]
    cv.attributes["position"].data.foreach_set("vector", [x for q in flat for x in q])
    rads = []
    for c in strands:
        m = len(c); rads += [radius[0] + (radius[1] - radius[0]) * (j / (m - 1)) ** 1.5 for j in range(m)]
    (cv.attributes.get("radius") or cv.attributes.new("radius", 'FLOAT', 'POINT')).data.foreach_set("value", rads)
    ob = bpy.data.objects.new(nm, cv); bpy.context.scene.collection.objects.link(ob)
    ob.parent = rig; ob.parent_type = 'BONE'; ob.parent_bone = HEAD(rig)
    bpy.context.view_layer.update(); ob.matrix_world = hb
    m = bpy.data.materials.new(nm + ".mat"); m.use_nodes = True; nt = m.node_tree
    for n_ in list(nt.nodes):
        if n_.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n_)
    h = nt.nodes.new("ShaderNodeBsdfHairPrincipled"); h.parametrization = 'MELANIN'
    h.inputs["Melanin"].default_value = melanin; h.inputs["Melanin Redness"].default_value = redness
    h.inputs["Roughness"].default_value = rough
    for k, v in (("Random Color", 0.2), ("Random Roughness", 0.25), ("Coat", 0.0)):
        if k in h.inputs: h.inputs[k].default_value = v
    nt.links.new(h.outputs[0], [n_ for n_ in nt.nodes if n_.type == 'OUTPUT_MATERIAL'][0].inputs["Surface"])
    cv.materials.append(m)
    return ob, len(strands), len(sc_faces)

def scalp_tint(body, card, rig, rgb=(0.05, 0.035, 0.025)):
    """Darken the scalp under the hair (vertex-colour mask multiplied into the skin) instead of a shell."""
    pass

def _vert_neighbors(me):
    nb = [set() for _ in me.vertices]
    for e in me.edges:
        a, b = e.vertices; nb[a].add(b); nb[b].add(a)
    return nb

def paint_region(body, name, weights, smooth=3):
    """Store a per-vertex weight as a colour attribute (used by the skin to tint scalp / stubble)."""
    me = body.data; nb = _vert_neighbors(me)
    w = list(weights)
    for _ in range(smooth):
        w = [0.5 * w[i] + 0.5 * (sum(w[j] for j in nb[i]) / len(nb[i]) if nb[i] else w[i]) for i in range(len(w))]
    at = me.color_attributes.get(name) or me.color_attributes.new(name, 'FLOAT_COLOR', 'POINT')
    at.data.foreach_set("color", [x for v in w for x in (v, v, v, 1.0)])
    return w

def skin_tint(body, attr, rgb, strength=0.92, mode='MIX'):
    """Insert 'mix skin colour toward rgb by attribute' after the skin's colour chain."""
    m = body.active_material
    gnode = [n for n in m.node_tree.nodes if n.type == 'GROUP'][0]
    g = gnode.node_tree
    bsdf = g.nodes["Principled BSDF"]
    src = bsdf.inputs["Base Color"].links[0].from_socket
    at = g.nodes.new("ShaderNodeAttribute"); at.attribute_name = attr
    mt = g.nodes.new("ShaderNodeMath"); mt.operation = 'MULTIPLY'; mt.inputs[1].default_value = strength
    mx = g.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = mode
    mx.inputs[7].default_value = (*rgb, 1)
    g.links.new(at.outputs["Fac"], mt.inputs[0]); g.links.new(mt.outputs[0], mx.inputs[0])
    g.links.new(src, mx.inputs[6]); g.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    return mx

def make_short_hair(body, card, rig, count=120000, top_len=(0.008, 0.016), side_len=(0.003, 0.006),
                    hairline=(0.075, 0.03), crown_off=(0.0, 0.035, 0.085), melanin=0.88, redness=0.2,
                    rough=0.35, radius=(0.00005, 0.000015), lift=0.0015, back_comb=0.6, seed=3, name=None,
                    tint=(0.035, 0.025, 0.018)):
    """Short crop / buzz cut: scalp tinted dark + many short strands lying on the head (robust, realistic)."""
    import bisect
    rnd = random.Random(seed)
    dg = bpy.context.evaluated_depsgraph_get()
    btree, bv, bp = _tree(body, dg)
    ctree, _, _ = _tree(card, dg)
    hb = rig.matrix_world @ rig.pose.bones[HEAD(rig)].matrix
    hc = hb @ Vector((0, rig.pose.bones[HEAD(rig)].length * 0.4, 0))
    up = (hb.to_3x3() @ Vector((0, 1, 0))).normalized(); fwd = Vector((0, -1, 0))
    crown = hc + Vector(crown_off)
    # per-vertex scalp weight from the card coverage (rest pose, real mesh indices)
    for md in body.modifiers: md.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get(); evb = body.evaluated_get(dg); me = evb.to_mesh()
    for md in body.modifiers: md.show_viewport = True
    mwb = body.matrix_world
    w = []
    for v in me.vertices:
        p = mwb @ v.co; rel = p - hc; n = (mwb.to_3x3() @ v.normal).normalized()
        if rel.length > 0.16 or n.dot(rel) < 0:
            w.append(0.0); continue
        h = ctree.ray_cast(p + n * 0.001, n, 0.04)
        ok = h[0] is not None and not (rel.dot(fwd) > hairline[0] and rel.dot(up) < hairline[1])
        w.append(1.0 if ok else 0.0)
    w = paint_region(body, "scalp", w, smooth=8)
    # tint only well inside the hairline so the forehead stays clean
    tw = [max(0.0, min(1.0, (x - 0.55) / 0.35)) for x in w]
    at = body.data.color_attributes.get("scalp_tint") or body.data.color_attributes.new("scalp_tint", 'FLOAT_COLOR', 'POINT')
    at.data.foreach_set("color", [c for v in tw for c in (v, v, v, 1.0)])
    skin_tint(body, "scalp_tint", tint, strength=0.9)
    # roots on body faces, rejection-sampled by the smoothed weight
    faces = []; areas = []
    for p in me.polygons:
        ww = sum(w[j] for j in p.vertices) / len(p.vertices)
        if ww > 0.05:
            faces.append((p, ww)); areas.append(p.area * ww)
    cum = []; a = 0
    for x in areas: a += x; cum.append(a)
    strands = []
    tries = 0
    while len(strands) < count and tries < count * 3:
        tries += 1
        p, ww = faces[min(len(cum) - 1, bisect.bisect_left(cum, rnd.random() * a))]
        vs = [mwb @ me.vertices[j].co for j in p.vertices]; wv = [w[j] for j in p.vertices]
        bc = [rnd.random() for _ in vs]; s = sum(bc); bc = [x / s for x in bc]
        root = sum((v * x for v, x in zip(vs, bc)), Vector()); wr = sum(x * y for x, y in zip(wv, bc))
        if rnd.random() > max(0.0, min(1.0, (wr - 0.45) / 0.35)): continue
        rel = root - hc
        lowness = max(0.0, min(1.0, (-(rel.dot(up)) + 0.02) / 0.07))
        L = rnd.uniform(*top_len) * (1 - lowness) + rnd.uniform(*side_len) * lowness
        L *= 0.5 + 0.5 * wr  # thinner, shorter at the soft hairline
        n_steps = 5; pts = []; cur = root.copy()
        jit = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))) * 0.35
        for s_ in range(n_steps + 1):
            t = s_ / n_steps
            loc, nor, fi, dist = btree.find_nearest(cur)
            if loc is None: break
            if nor.dot(loc - hc) < 0: nor = -nor
            pts.append(loc + nor * (0.0002 + lift * (t ** 0.7)))
            d = (loc - crown)
            fr = max(0.0, min(1.0, (loc - hc).dot(fwd) / 0.08 + 0.2))
            d = d.normalized() * (1 - fr * back_comb) + (-fwd + up * 0.4).normalized() * fr * back_comb
            d = d + Vector((0, 0, -0.25)) * lowness + jit * 0.5
            d = d - nor * d.dot(nor)
            if d.length < 1e-6: break
            cur = loc + d.normalized() * (L / n_steps)
        if len(pts) >= 4: strands.append(pts)
    nm = name or (body.name.split(".")[0] + ".hair_strands")
    cv = bpy.data.hair_curves.new(nm); cv.add_curves([len(c) for c in strands])
    inv = hb.inverted()
    cv.attributes["position"].data.foreach_set("vector", [x for c in strands for q in c for x in (inv @ q)])
    rads = []
    for c in strands:
        m_ = len(c); rads += [radius[0] + (radius[1] - radius[0]) * (j / (m_ - 1)) for j in range(m_)]
    (cv.attributes.get("radius") or cv.attributes.new("radius", 'FLOAT', 'POINT')).data.foreach_set("value", rads)
    ob = bpy.data.objects.new(nm, cv); bpy.context.scene.collection.objects.link(ob)
    ob.parent = rig; ob.parent_type = 'BONE'; ob.parent_bone = HEAD(rig)
    bpy.context.view_layer.update(); ob.matrix_world = hb
    _hair_mat(cv, nm, melanin, redness, rough)
    card.hide_render = True; card.hide_viewport = True
    return ob, len(strands)

def _hair_mat(cv, nm, melanin, redness, rough):
    m = bpy.data.materials.new(nm + ".mat"); m.use_nodes = True; nt = m.node_tree
    for n_ in list(nt.nodes):
        if n_.type != 'OUTPUT_MATERIAL': nt.nodes.remove(n_)
    h = nt.nodes.new("ShaderNodeBsdfHairPrincipled"); h.parametrization = 'MELANIN'
    h.inputs["Melanin"].default_value = melanin; h.inputs["Melanin Redness"].default_value = redness
    h.inputs["Roughness"].default_value = rough
    for k, v in (("Random Color", 0.2), ("Random Roughness", 0.25)):
        if k in h.inputs: h.inputs[k].default_value = v
    nt.links.new(h.outputs[0], [n_ for n_ in nt.nodes if n_.type == 'OUTPUT_MATERIAL'][0].inputs["Surface"])
    cv.materials.append(m)

def stubble(body, rig, rgb=(0.09, 0.07, 0.06), strength=0.45):
    """Light beard shadow on jaw, chin and upper lip (skin tint by a painted weight)."""
    for md in body.modifiers: md.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); me = ev.to_mesh()
    for md in body.modifiers: md.show_viewport = True
    hb = rig.matrix_world @ rig.pose.bones[HEAD(rig)].matrix
    hc = hb @ Vector((0, rig.pose.bones[HEAD(rig)].length * 0.4, 0))
    w = []
    for v in me.vertices:
        p = body.matrix_world @ v.co; r = p - hc
        f = -r.y; z = r.z
        ok = (f > 0.035 and -0.115 < z < -0.035 and abs(r.x) < 0.06) or (f > 0.0 and -0.11 < z < -0.05 and abs(r.x) < 0.075)
        nose = abs(r.x) < 0.02 and z > -0.045
        mouth = abs(r.x) < 0.024 and -0.075 < z < -0.058 and f > 0.07
        w.append(1.0 if ok and not nose and not mouth else 0.0)
    ev.to_mesh_clear()
    paint_region(body, "stubble", w, smooth=3)
    skin_tint(body, "stubble", rgb, strength=strength, mode='MULTIPLY')

def make_clumped(card, head_bone, rig, count=200000, per_clump=60, length=(0.04, 0.12), layer=(0.0005, 0.006), step=0.004,
                 melanin=0.8, redness=0.3, rough=0.4, radius=(0.00006, 0.000015), spread=0.003, clump=0.7, seed=4, sign=1.0, name=None):
    """Long hair: guide strands follow the card's UV flow, each guide carries a clump of strands that
    spread at the root and gather at the tip (reads as real locks instead of a smooth shell)."""
    import bisect
    rnd = random.Random(seed)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = card.evaluated_get(dg); me = ev.to_mesh()
    mw = card.matrix_world; mw3 = mw.to_3x3()
    uvl = me.uv_layers.active.data
    verts = [mw @ v.co for v in me.vertices]
    tree = BVHTree.FromPolygons(verts, [tuple(p.vertices) for p in me.polygons])
    flows = [_flow(me, p, uvl, mw3) for p in me.polygons]
    cents = [mw @ p.center for p in me.polygons]
    zs = max(c.z for c in cents)
    crown = Vector((sum(c.x for c in cents) / len(cents), sum(c.y for c in cents) / len(cents) + 0.02, zs))
    for i, f in enumerate(flows):
        if f is not None and f.dot(cents[i] - crown) * sign < 0: flows[i] = -f
    areas = [p.area for p in me.polygons]; cum = []; a = 0
    for x in areas: a += x; cum.append(a)
    out = []
    ng = max(1, count // per_clump)
    for g in range(ng):
        i = min(len(cum) - 1, bisect.bisect_left(cum, rnd.random() * a))
        p = me.polygons[i]; vs = [verts[j] for j in p.vertices]
        w = [rnd.random() for _ in vs]; s = sum(w); cur = sum((v * (x / s) for v, x in zip(vs, w)), Vector())
        L = rnd.uniform(*length); off = rnd.uniform(*layer); n = int(max(5, L / step))
        jit = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))) * 0.2
        guide = []; norms = []
        for k in range(n + 1):
            loc, nor, fi, dist = tree.find_nearest(cur)
            if loc is None or flows[fi] is None: break
            guide.append(loc + nor * off); norms.append(nor)
            d = (flows[fi] + jit).normalized(); d = d - nor * d.dot(nor)
            if d.length < 1e-6: break
            cur = loc + d.normalized() * (L / n)
        if len(guide) < 5: continue
        m = len(guide)
        for sidx in range(per_clump):
            o = Vector((rnd.gauss(0, spread), rnd.gauss(0, spread), rnd.gauss(0, spread)))
            lift = rnd.uniform(0, 0.0015)
            cut = m if rnd.random() > 0.3 else max(4, int(m * rnd.uniform(0.6, 1.0)))
            pts = []
            for k in range(cut):
                t = k / (m - 1)
                nk = norms[k]; ok = o - nk * o.dot(nk)
                fr = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))) * 0.0004 * t
                pts.append(guide[k] + ok * (1 - clump * t) + nk * lift + fr)
            if len(pts) >= 4: out.append(pts)
    ev.to_mesh_clear()
    nm = name or (card.name + ".strands")
    cv = bpy.data.hair_curves.new(nm); cv.add_curves([len(c) for c in out])
    hb = rig.matrix_world @ rig.pose.bones[head_bone].matrix; inv = hb.inverted()
    cv.attributes["position"].data.foreach_set("vector", [x for c in out for q in c for x in (inv @ q)])
    rads = []
    for c in out:
        mm = len(c); rads += [radius[0] + (radius[1] - radius[0]) * (j / (mm - 1)) for j in range(mm)]
    (cv.attributes.get("radius") or cv.attributes.new("radius", 'FLOAT', 'POINT')).data.foreach_set("value", rads)
    ob = bpy.data.objects.new(nm, cv); bpy.context.scene.collection.objects.link(ob)
    ob.parent = rig; ob.parent_type = 'BONE'; ob.parent_bone = head_bone
    bpy.context.view_layer.update(); ob.matrix_world = hb
    _hair_mat(cv, nm, melanin, redness, rough)
    return ob, len(out)
