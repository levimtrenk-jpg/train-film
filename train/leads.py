"""The two leads as fixed, reusable characters: same face, eyes, skin and hair in every shot and every film.
Only the clothes change. Call make_her()/make_him() after people.person(...) created the rig."""
import math, os
import bpy
from mathutils import Vector
from lib import new_mat, set_in


# ---------------- eyes: sclera, iris with radial fibres, limbal ring, pupil, wet cornea ----------------
def eye_shader(eye_ob, iris=(0.20, 0.11, 0.05), iris2=(0.38, 0.27, 0.12), name="eye"):
    me = eye_ob.data
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]
    mn = Vector((min(xs), min(ys), min(zs))); sz = Vector((max(xs) - mn.x, max(ys) - mn.y, max(zs) - mn.z))
    right = [v.co for v in me.vertices if v.co.x > 0]
    cx = sum(v.x for v in right) / len(right); cz = sum(v.z for v in right) / len(right)
    rx = max(abs(v.x - cx) for v in right)
    m, nt, b = new_mat(name)
    N = nt.nodes; L = nt.links.new
    tc = N.new("ShaderNodeTexCoord")
    # rest position = generated * size + min (generated coords are the undeformed mesh, so the iris follows the eye bone)
    mul = N.new("ShaderNodeVectorMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = sz
    add = N.new("ShaderNodeVectorMath"); add.operation = "ADD"; add.inputs[1].default_value = mn
    L(tc.outputs["Generated"], mul.inputs[0]); L(mul.outputs[0], add.inputs[0])
    sep = N.new("ShaderNodeSeparateXYZ"); L(add.outputs[0], sep.inputs[0])
    ax = N.new("ShaderNodeMath"); ax.operation = "ABSOLUTE"; L(sep.outputs[0], ax.inputs[0])
    dx = N.new("ShaderNodeMath"); dx.operation = "SUBTRACT"; dx.inputs[1].default_value = cx; L(ax.outputs[0], dx.inputs[0])
    dz = N.new("ShaderNodeMath"); dz.operation = "SUBTRACT"; dz.inputs[1].default_value = cz; L(sep.outputs[2], dz.inputs[0])
    cmb = N.new("ShaderNodeCombineXYZ"); L(dx.outputs[0], cmb.inputs[0]); L(dz.outputs[0], cmb.inputs[1])
    ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L(cmb.outputs[0], ln.inputs[0])
    r = N.new("ShaderNodeMath"); r.operation = "DIVIDE"; r.inputs[1].default_value = rx; L(ln.outputs[1], r.inputs[0])
    # only the front of the eye has an iris (back faces are inside the head anyway)
    ang = N.new("ShaderNodeMath"); ang.operation = "ARCTAN2"; L(dz.outputs[0], ang.inputs[0]); L(dx.outputs[0], ang.inputs[1])
    # iris colour: radial fibres (noise stretched along the angle), darker outer ring, lighter collarette near the pupil
    fib_in = N.new("ShaderNodeCombineXYZ"); L(ang.outputs[0], fib_in.inputs[0]); L(r.outputs[0], fib_in.inputs[1])
    fs = N.new("ShaderNodeMapping"); fs.inputs["Scale"].default_value = (9.0, 1.2, 1.0); L(fib_in.outputs[0], fs.inputs[0])
    fib = N.new("ShaderNodeTexNoise"); fib.inputs["Scale"].default_value = 6.0; fib.inputs["Detail"].default_value = 10
    L(fs.outputs[0], fib.inputs[0])
    icol = N.new("ShaderNodeMix"); icol.data_type = "RGBA"; icol.inputs[6].default_value = (*iris, 1); icol.inputs[7].default_value = (*iris2, 1)
    L(fib.outputs[0], icol.inputs[0])
    # pupil, iris, limbal ring, sclera by radius
    ramp = N.new("ShaderNodeValToRGB"); cr = ramp.color_ramp; cr.interpolation = "LINEAR"
    cr.elements[0].position = 0.0; cr.elements[0].color = (0, 0, 0, 1)
    cr.elements[1].position = 1.0; cr.elements[1].color = (1, 1, 1, 1)
    def el(p, c):
        e = cr.elements.new(p); e.color = c
    el(0.2, (0, 0, 0, 1)); el(0.22, (0.5, 0.5, 0.5, 1)); el(0.42, (0.5, 0.5, 0.5, 1)); el(0.46, (0.15, 0.15, 0.15, 1))
    el(0.43, (0.85, 0.85, 0.85, 1)); el(0.6, (1, 1, 1, 1))
    L(r.outputs[0], ramp.inputs[0])
    # mask: 0 = pupil black, 0.5 = iris, 0.15 = limbal ring, 1 = sclera
    isir = N.new("ShaderNodeMapRange"); isir.inputs[1].default_value = 0.2; isir.inputs[2].default_value = 0.23; L(r.outputs[0], isir.inputs[0])
    issc = N.new("ShaderNodeMapRange"); issc.inputs[1].default_value = 0.44; issc.inputs[2].default_value = 0.49; L(r.outputs[0], issc.inputs[0])
    scl = N.new("ShaderNodeMix"); scl.data_type = "RGBA"; scl.inputs[6].default_value = (0.82, 0.78, 0.74, 1); scl.inputs[7].default_value = (0.6, 0.5, 0.48, 1)
    edge = N.new("ShaderNodeMapRange"); edge.inputs[1].default_value = 0.55; edge.inputs[2].default_value = 1.1; L(r.outputs[0], edge.inputs[0]); L(edge.outputs[0], scl.inputs[0])
    lim = N.new("ShaderNodeMix"); lim.data_type = "RGBA"; lim.inputs[6].default_value = (0, 0, 0, 1); L(isir.outputs[0], lim.inputs[0])
    dark_ring = N.new("ShaderNodeMapRange"); dark_ring.inputs[1].default_value = 0.34; dark_ring.inputs[2].default_value = 0.46; dark_ring.inputs[3].default_value = 1.0; dark_ring.inputs[4].default_value = 0.35
    L(r.outputs[0], dark_ring.inputs[0])
    ird = N.new("ShaderNodeMix"); ird.data_type = "RGBA"; ird.blend_type = "MULTIPLY"; ird.inputs[0].default_value = 1.0
    L(icol.outputs[2], ird.inputs[6])
    drc = N.new("ShaderNodeCombineColor"); L(dark_ring.outputs[0], drc.inputs[0]); L(dark_ring.outputs[0], drc.inputs[1]); L(dark_ring.outputs[0], drc.inputs[2])
    L(drc.outputs[0], ird.inputs[7]); L(ird.outputs[2], lim.inputs[7])
    fin = N.new("ShaderNodeMix"); fin.data_type = "RGBA"; L(issc.outputs[0], fin.inputs[0]); L(lim.outputs[2], fin.inputs[6]); L(scl.outputs[2], fin.inputs[7])
    L(fin.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.35
    set_in(b, "Subsurface Weight", 0.15); set_in(b, "Subsurface Radius", (0.8, 0.3, 0.2)); set_in(b, "Subsurface Scale", 0.002)
    # wet cornea: a clear glossy coat gives the catchlights
    set_in(b, "Coat Weight", 1.0); set_in(b, "Coat Roughness", 0.02); set_in(b, "Coat IOR", 1.376)
    eye_ob.data.materials.clear(); eye_ob.data.materials.append(m)
    # the outer shell of each eye is the clear cornea film (MakeHuman eyes are two shells): glass-like, so the
    # iris behind shows and the wet surface gives the catchlight
    import bmesh
    cm, cnt, cb = new_mat(name + "_cornea")
    cb.inputs["Base Color"].default_value = (1, 1, 1, 1); cb.inputs["Roughness"].default_value = 0.0
    set_in(cb, "Transmission Weight", 1.0); cb.inputs["IOR"].default_value = 1.376
    cm.blend_method = "HASHED" if hasattr(cm, "blend_method") else None
    eye_ob.data.materials.append(cm)
    bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
    seen = set(); isl = []
    for v in bm.verts:
        if v.index in seen: continue
        st = [v]; comp = []; seen.add(v.index)
        while st:
            x = st.pop(); comp.append(x.index)
            for e in x.link_edges:
                o = e.other_vert(x)
                if o.index not in seen: seen.add(o.index); st.append(o)
        isl.append(comp)
    outer = set()
    for side in (1, -1):
        cand = [c for c in isl if sum(me.vertices[i].co.x for i in c) * side > 0]
        if len(cand) >= 2:
            outer |= set(min(cand, key=lambda c: min(me.vertices[i].co.y for i in c)))
    for f in me.polygons:
        if all(vi in outer for vi in f.vertices): f.material_index = 1
    bm.free()
    return m


# ---------------- skin: pores, fine bumps, subsurface, a little colour in lips and cheeks ----------------
def _trees(m):
    """The material tree and the trees of the groups inside it (MakeHuman skin lives in a node group)."""
    out = [m.node_tree]
    for n in m.node_tree.nodes:
        if n.type == "GROUP" and n.node_tree: out.append(n.node_tree)
    return out


def skin_polish(body_ob, lips=(0.55, 0.16, 0.16), blush=0.15, face_center=None):
    for m in body_ob.data.materials:
      if not m or not m.use_nodes: continue
      for nt in _trees(m):
        b = [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]
        if not b: continue
        b = b[0]
        set_in(b, "Subsurface Weight", 0.16); set_in(b, "Subsurface Radius", (1.0, 0.5, 0.4)); set_in(b, "Subsurface Scale", 0.004)   # less red glow: skin read orange-brown in the dim train
        set_in(b, "Specular IOR Level", 0.45)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        po = nt.nodes.new("ShaderNodeTexVoronoi"); po.inputs["Scale"].default_value = 1800; po.feature = "F1"
        fn = nt.nodes.new("ShaderNodeTexNoise"); fn.inputs["Scale"].default_value = 700; fn.inputs["Detail"].default_value = 6
        nt.links.new(tc.outputs["Object"], po.inputs[0]); nt.links.new(tc.outputs["Object"], fn.inputs[0])
        ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = 0.6
        nt.links.new(po.outputs["Distance"], ad.inputs[0]); nt.links.new(fn.outputs[0], ad.inputs[2])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = float(os.environ.get("SKBUMP", "0.08")); bp.inputs["Distance"].default_value = 0.0004
        nt.links.new(ad.outputs[0], bp.inputs["Height"])
        if b.inputs["Normal"].is_linked:
            nt.links.new(b.inputs["Normal"].links[0].from_socket, bp.inputs["Normal"])
        nt.links.new(bp.outputs[0], b.inputs["Normal"])
        rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs[3].default_value = 0.36; rr.inputs[4].default_value = 0.52
        nt.links.new(fn.outputs[0], rr.inputs[0]); nt.links.new(rr.outputs[0], b.inputs["Roughness"])


# ---------------- face shape: soft, rule-based reshaping of the base head in its rest pose ----------------
def reshape_face(body_ob, rig, edits, mixed=False):
    """edits: list of (centre_local(x,y,z) relative to head bone rest head, radius, offset_vector, mirror).
    Adds one shape key 'face_design' with smooth falloff moves, so the same face is used in every pose."""
    me = body_ob.data
    if not me.shape_keys:
        body_ob.shape_key_add(name="Basis")
    sk = body_ob.shape_key_add(name="face_design", from_mix=False)
    hd = rig.data.bones["head"].head_local
    basis = me.shape_keys.key_blocks[0].data
    mx = mixed_coords(body_ob) if mixed else None
    for i, v in enumerate(basis):
        p = (Vector(tuple(mx[i])) if mixed else v.co) - hd
        d = Vector((0, 0, 0))
        for c, rad, off, mirror in edits:
            for sx in ((1, -1) if mirror else (1,)):
                cc = Vector((c[0] * sx, c[1], c[2]))
                dist = (p - cc).length
                if dist < rad:
                    w = 0.5 + 0.5 * math.cos(math.pi * dist / rad)
                    d += Vector((off[0] * sx, off[1], off[2])) * w
        if d.length > 0:
            sk.data[i].co = v.co + d
    sk.value = 1.0
    return sk


def paint_region(body_ob, rig, name, regions, mixed=False):
    """A colour attribute 'name' (0..1) painted by soft spheres in head-local rest coords."""
    me = body_ob.data
    at = me.color_attributes.new(name, "FLOAT_COLOR", "POINT")
    hd = rig.data.bones["head"].head_local
    basis = me.shape_keys.key_blocks[0].data if me.shape_keys else me.vertices
    if mixed:
        basis = [type("V", (), {"co": Vector(tuple(x))})() for x in mixed_coords(body_ob)]
    for i, v in enumerate(basis):
        p = v.co - hd; w = 0.0
        for c, rad, mirror in regions:
            for sx in ((1, -1) if mirror else (1,)):
                d = (p - Vector((c[0] * sx, c[1], c[2]))).length
                if d < rad: w = max(w, 0.5 + 0.5 * math.cos(math.pi * d / rad))
        at.data[i].color = (w, w, w, 1)


def tint_by(body_ob, attr, col, amount=0.7, mode="MULTIPLY"):
    for m in body_ob.data.materials:
      if not m or not m.use_nodes: continue
      for nt in _trees(m):
        b = [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]
        if not b: continue
        b = b[0]; inp = b.inputs["Base Color"]
        if not inp.is_linked: continue
        src = inp.links[0].from_socket
        a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = attr
        mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = amount
        nt.links.new(a.outputs["Fac"], mu.inputs[0])
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = mode
        mx.inputs[7].default_value = (*col, 1)
        nt.links.new(mu.outputs[0], mx.inputs[0]); nt.links.new(src, mx.inputs[6]); nt.links.new(mx.outputs[2], inp)


def new_eyes(rig, eye_ob, iris=(0.05, 0.028, 0.012), iris2=(0.22, 0.13, 0.05), R=0.0122):
    """Replace the base eyes with real eyeballs: sclera + iris + pupil on a sphere (exact local coords),
    and a clear cornea bulge in front. Parented to the head bone, so they follow every pose."""
    me = eye_ob.data
    hd_b = rig.data.bones["head"]
    out = []
    for side in (1, -1):
        vs = [v.co for v in me.vertices if v.co.x * side > 0]
        cx = sum(v.x for v in vs) / len(vs); cz = sum(v.z for v in vs) / len(vs)
        fy = min(v.y for v in vs)
        ctr = Vector((cx, fy + R, cz))           # rest position (armature space == object space at rest)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=48, radius=R, location=(0, 0, 0))
        ball = bpy.context.active_object; ball.name = rig.name + "_eyeball%d" % side
        bpy.ops.object.shade_smooth()
        m, nt, b = new_mat("eyeball")
        N = nt.nodes; L = nt.links.new
        tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
        cmb = N.new("ShaderNodeCombineXYZ"); L(sep.outputs[0], cmb.inputs[0]); L(sep.outputs[2], cmb.inputs[1])
        ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L(cmb.outputs[0], ln.inputs[0])
        r = N.new("ShaderNodeMath"); r.operation = "DIVIDE"; r.inputs[1].default_value = R; L(ln.outputs[1], r.inputs[0])
        # back half (y > 0) counts as far sclera
        bk = N.new("ShaderNodeMath"); bk.operation = "GREATER_THAN"; bk.inputs[1].default_value = 0.0; L(sep.outputs[1], bk.inputs[0])
        rr = N.new("ShaderNodeMath"); rr.operation = "MAXIMUM"; L(r.outputs[0], rr.inputs[0]); L(bk.outputs[0], rr.inputs[1])
        ang = N.new("ShaderNodeMath"); ang.operation = "ARCTAN2"; L(sep.outputs[2], ang.inputs[0]); L(sep.outputs[0], ang.inputs[1])
        fin = N.new("ShaderNodeCombineXYZ"); L(ang.outputs[0], fin.inputs[0]); L(rr.outputs[0], fin.inputs[1])
        fs = N.new("ShaderNodeMapping"); fs.inputs["Scale"].default_value = (10.0, 1.5, 1.0); L(fin.outputs[0], fs.inputs[0])
        fib = N.new("ShaderNodeTexNoise"); fib.inputs["Scale"].default_value = 5.0; fib.inputs["Detail"].default_value = 12; L(fs.outputs[0], fib.inputs[0])
        icol = N.new("ShaderNodeMix"); icol.data_type = "RGBA"; icol.inputs[6].default_value = (*iris, 1); icol.inputs[7].default_value = (*iris2, 1)
        L(fib.outputs[0], icol.inputs[0])
        # radius bands: pupil < .17, iris .17-.44 (darker limbal ring at the edge), sclera beyond (pinker toward the corners)
        rp = N.new("ShaderNodeMapRange"); rp.inputs[1].default_value = 0.16; rp.inputs[2].default_value = 0.19; L(rr.outputs[0], rp.inputs[0])
        ri = N.new("ShaderNodeMapRange"); ri.inputs[1].default_value = 0.43; ri.inputs[2].default_value = 0.47; L(rr.outputs[0], ri.inputs[0])
        rl = N.new("ShaderNodeMapRange"); rl.inputs[1].default_value = 0.33; rl.inputs[2].default_value = 0.45; rl.inputs[3].default_value = 1.0; rl.inputs[4].default_value = 0.3
        L(rr.outputs[0], rl.inputs[0])
        lmul = N.new("ShaderNodeMix"); lmul.data_type = "RGBA"; lmul.blend_type = "MULTIPLY"; lmul.inputs[0].default_value = 1.0
        lc = N.new("ShaderNodeCombineColor"); [L(rl.outputs[0], lc.inputs[k]) for k in range(3)]
        L(icol.outputs[2], lmul.inputs[6]); L(lc.outputs[0], lmul.inputs[7])
        pup = N.new("ShaderNodeMix"); pup.data_type = "RGBA"; pup.inputs[6].default_value = (0.003, 0.003, 0.003, 1)
        L(rp.outputs[0], pup.inputs[0]); L(lmul.outputs[2], pup.inputs[7])
        sc_ = N.new("ShaderNodeMix"); sc_.data_type = "RGBA"; sc_.inputs[6].default_value = (0.78, 0.74, 0.7, 1); sc_.inputs[7].default_value = (0.62, 0.45, 0.42, 1)
        ed = N.new("ShaderNodeMapRange"); ed.inputs[1].default_value = 0.6; ed.inputs[2].default_value = 1.2; L(rr.outputs[0], ed.inputs[0]); L(ed.outputs[0], sc_.inputs[0])
        al = N.new("ShaderNodeMix"); al.data_type = "RGBA"; L(ri.outputs[0], al.inputs[0]); L(pup.outputs[2], al.inputs[6]); L(sc_.outputs[2], al.inputs[7])
        L(al.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.3
        set_in(b, "Subsurface Weight", 0.1); set_in(b, "Subsurface Radius", (0.8, 0.3, 0.2)); set_in(b, "Subsurface Scale", 0.001)
        set_in(b, "Coat Weight", 1.0); set_in(b, "Coat Roughness", 0.015); set_in(b, "Coat IOR", 1.376)
        ball.data.materials.append(m)
        # cornea bulge: a small clear cap over the iris
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=R * 0.62, location=(0, -R * 0.42, 0))
        cor = bpy.context.active_object; cor.name = rig.name + "_cornea%d" % side
        bpy.ops.object.shade_smooth()
        bm_ = bmesh_cut_back(cor, -R * 0.62)
        cm, cnt, cb = new_mat("cornea"); cb.inputs["Roughness"].default_value = 0.0
        set_in(cb, "Transmission Weight", 1.0); cb.inputs["IOR"].default_value = 1.376
        cor.data.materials.append(cm); cor.parent = ball
        cor.hide_render = True   # the eyeball's own clear coat gives the wet look; a glass cap washed the iris grey
        for o in (ball,):
            o.parent = rig; o.parent_type = "BONE"; o.parent_bone = "head"
            bpy.context.view_layer.update()
            pb = rig.pose.bones["head"]
            delta = pb.matrix @ rig.data.bones["head"].matrix_local.inverted()
            o.matrix_world = rig.matrix_world @ delta @ __import__("mathutils").Matrix.Translation(ctr)
        out.append(ball)
    eye_ob.hide_render = True
    return out


def bmesh_cut_back(ob, ylim):
    """Keep only the front cap of a sphere (vertices with local y < ylim + small)."""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(ob.data)
    kill = [v for v in bm.verts if v.co.y > ylim * 0.15]
    bmesh.ops.delete(bm, geom=kill, context="VERTS")
    bm.to_mesh(ob.data); bm.free()


def long_hair(rig, body_ob, n=60000, length=0.34, seed=1, melanin=0.8, redness=0.35, part_x=0.012, wave=0.012, clear=1.0):
    """Shoulder-length loose hair with a soft side part and gentle waves, grown from the scalp in the rest pose,
    then fixed to the head bone. Strands slide over the head (ellipsoid) and fall forward of / behind the shoulders."""
    import numpy as np
    rng = np.random.default_rng(seed)
    hd = rig.data.bones["head"].head_local
    me = body_ob.data
    co = mixed_coords(body_ob) - np.array(tuple(hd))
    cran = co[(co[:, 2] > 0.1) & (co[:, 2] < 0.26) & (np.abs(co[:, 0]) < 0.12)]
    top = cran[:, 2].max()
    c = np.array([0.0, (cran[:, 1].min() + cran[:, 1].max()) / 2, 0.0])
    rad = np.array([np.abs(cran[:, 0]).max(), (cran[:, 1].max() - cran[:, 1].min()) / 2, 0.0])
    c[2] = top - rad[0] * 1.15; rad[2] = rad[0] * 1.15
    tris = []
    for f in me.polygons:
        p = co[list(f.vertices)].mean(0)
        if p[2] < -0.02 or p[2] > top + 0.01 or abs(p[0]) > rad[0] * 1.05: continue
        fore = p[1] < c[1] - rad[1] * 0.55          # forehead / face side
        if fore and p[2] < top - 0.045: continue     # hairline
        if p[2] < 0.1 and p[1] < c[1] + rad[1] * 0.15: continue   # below the temples only the back grows hair
        if p[2] < 0.06 and abs(p[0]) > rad[0] * 0.8: continue     # behind the ears stays clear
        nn = (p - c); nn[2] *= 0.6
        tris.append((list(f.vertices), f.area))
    areas = np.array([a for _, a in tris]); probs = areas / areas.sum()
    pick = rng.choice(len(tris), size=n, p=probs)
    roots = np.zeros((n, 3))
    for i, k in enumerate(pick):
        vs = co[tris[k][0]]; w = rng.dirichlet(np.ones(len(vs)))
        roots[i] = (vs * w[:, None]).sum(0)
    K = 26; step = length / (K - 1)
    pts = np.zeros((n, K, 3)); pos = roots.copy()
    rel = roots - c; nrm = rel / np.linalg.norm(rel, axis=1, keepdims=True)
    side = np.sign(roots[:, 0] - part_x); side[side == 0] = 1
    fr = (roots[:, 1] < c[1] - rad[1] * 0.3).astype(float)
    import os as _os
    VOL = float(_os.environ.get("HAIRVOL", "0.45"))    # 1 = old big look; lower = soft, lying close to the head
    d = nrm * (0.35 * VOL) + np.stack([side * (0.5 * (0.4 + 0.6 * VOL) + 0.75 * fr), 0.25 + 0.2 * fr, np.full(n, -0.25 - 0.5 * (1 - VOL))], 1)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    ph = rng.uniform(0, 6.28, n); amp = wave * rng.uniform(0.6, 1.3, n)
    shoulder_z = -0.12
    for k in range(K):
        pts[:, k] = pos
        g = np.array([0, 0.03, -1.0])
        d = d * (0.78 - 0.12 * (1 - VOL)) + g * (0.22 + 0.12 * (1 - VOL)); d /= np.linalg.norm(d, axis=1, keepdims=True)
        pos = pos + d * step
        # stay outside the head ellipsoid (a little gap that grows toward the tips = volume)
        gap = 1.008 + 0.05 * VOL * k / K
        q = (pos - c) / (rad * gap)
        r = np.linalg.norm(q, axis=1)
        inside = r < 1.0
        pos[inside] = c + (q[inside] / r[inside, None]) * (rad * gap)
        # below the ears the hair falls clear of the neck/shoulders: keep a cylinder round the neck
        low = pos[:, 2] < c[2] - rad[2] * 0.4
        xy = pos[:, :2] - c[:2]; zz = np.clip(((c[2] - rad[2] * 0.6) - pos[:, 2]) / (rad[2] * 1.0), 0, 1); grow = 1 + (clear - 1) * zz * zz * (3 - 2 * zz)
        rr = np.linalg.norm(xy / (rad[:2] * np.array([1.12, 1.15]) * (1.0 + 0.0 * VOL)), axis=1) / grow
        push = low & (rr < 1.0)
        xd = xy[push].copy(); xd[:, 1] = np.where(xd[:, 1] < 0, xd[:, 1] * 0.25, xd[:, 1])   # in front: push sideways, never across the face
        rr2 = np.linalg.norm(xd / (rad[:2] * np.array([1.12, 1.15]) * (1.0 + 0.0 * VOL)), axis=1) / grow[push]
        pos[push, :2] = c[:2] + xd / np.maximum(rr2[:, None], 1e-6)
        # shoulders: a slope that lifts hair outward/back as it reaches shoulder height
        sh = pos[:, 2] < shoulder_z
        pos[sh, 0] += np.sign(pos[sh, 0]) * 0.006
    # waves along the length (more toward the tips)
    t = np.linspace(0, 1, K)[None, :]
    wv = np.sin(t * 9.0 + ph[:, None]) * (amp[:, None] * t ** 1.3)
    pts[:, :, 0] += wv * np.cos(ph[:, None]); pts[:, :, 1] += wv * np.sin(ph[:, None])
    pts += np.array(tuple(hd))
    cv = bpy.data.hair_curves.new("long_hair") if hasattr(bpy.data, "hair_curves") else bpy.data.curves.new("long_hair", "CURVES")
    return pts, cv


def mixed_coords(body_ob):
    """Rest-pose vertex positions with all shape keys mixed in (MakeHuman's body/proportion keys move the head)."""
    import numpy as np
    me = body_ob.data
    if not me.shape_keys:
        return np.array([tuple(v.co) for v in me.vertices])
    kb = me.shape_keys.key_blocks
    base = np.array([tuple(v.co) for v in kb[0].data]); out = base.copy()
    for k in kb[1:]:
        if k.value == 0 or k.mute: continue
        ref = np.array([tuple(v.co) for v in k.relative_key.data])
        out += k.value * (np.array([tuple(v.co) for v in k.data]) - ref)
    return out


def make_hair_object(name, pts, mat_from=None, melanin=0.8, redness=0.35):
    import numpy as np
    n, K, _ = pts.shape
    hc = bpy.data.hair_curves.new(name)
    hc.add_curves([K] * n)
    hc.position_data.foreach_set("vector", pts.reshape(-1).astype(np.float32))
    ob = bpy.data.objects.new(name, hc); bpy.context.collection.objects.link(ob)
    m = bpy.data.materials.new(name + "_mat"); m.use_nodes = True
    nt = m.node_tree
    for nd in list(nt.nodes):
        if nd.type != "OUTPUT_MATERIAL": nt.nodes.remove(nd)
    hb = nt.nodes.new("ShaderNodeBsdfHairPrincipled"); hb.parametrization = "MELANIN"
    hb.inputs["Melanin"].default_value = melanin; hb.inputs["Melanin Redness"].default_value = redness
    hb.inputs["Roughness"].default_value = 0.28; hb.inputs["Radial Roughness"].default_value = 0.25
    hb.inputs["Random Color"].default_value = 0.4; hb.inputs["Random Roughness"].default_value = 0.4
    nt.links.new(hb.outputs[0], nt.nodes["Material Output"].inputs[0])
    hc.materials.append(m)
    return ob


def attach_to_head(ob, rig, body_ob=None):
    """Points were made in the body's rest space: put them on the posed head and follow it."""
    pb = rig.pose.bones["head"]
    delta = pb.matrix @ rig.data.bones["head"].matrix_local.inverted()
    mw = rig.matrix_world @ delta
    if body_ob is not None:
        mw = mw @ rig.matrix_world.inverted() @ body_ob.matrix_world
    ob.parent = rig; ob.parent_type = "BONE"; ob.parent_bone = "head"
    bpy.context.view_layer.update()
    ob.matrix_world = mw


def stubble(rig, body_ob, regions, n=45000, length=0.0028, seed=3, melanin=0.92):
    """Short real stubble hairs on the jaw, chin and upper lip (head-local soft regions as in paint_region)."""
    import numpy as np
    rng = np.random.default_rng(seed)
    hd = np.array(tuple(rig.data.bones["head"].head_local))
    co = mixed_coords(body_ob)
    basis = body_ob.data.shape_keys.key_blocks[0].data if body_ob.data.shape_keys else body_ob.data.vertices
    bco = co - hd
    w = np.zeros(len(bco))
    for c, rad, mirror in regions:
        for sx in ((1, -1) if mirror else (1,)):
            d = np.linalg.norm(bco - np.array([c[0] * sx, c[1], c[2]]), axis=1)
            w = np.maximum(w, np.where(d < rad, 0.5 + 0.5 * np.cos(np.pi * d / rad), 0))
    print("STUBBLE_W", w.max(), (w > 0.35).sum(), len(w), len(body_ob.data.polygons))
    faces = [(list(f.vertices), f.area * w[list(f.vertices)].mean()) for f in body_ob.data.polygons if w[list(f.vertices)].mean() > 0.05]
    pr = np.array([a for _, a in faces]); pr /= pr.sum()
    pick = rng.choice(len(faces), size=n, p=pr)
    hc = co[np.array([np.mean([0], 0) for _ in range(0)])] if False else None
    ctr = co[(co[:, 2] - hd[2] > 0.0) & (co[:, 2] - hd[2] < 0.15)].mean(0)
    pts = np.zeros((n, 3, 3))
    for i, k in enumerate(pick):
        vs = co[faces[k][0]]; ww = rng.dirichlet(np.ones(len(vs))); p = (vs * ww[:, None]).sum(0)
        nn = p - ctr; nn /= np.linalg.norm(nn)
        dd = nn * 0.6 + np.array([0, 0, -0.8]); dd /= np.linalg.norm(dd)
        L = length * rng.uniform(0.6, 1.3)
        pts[i, 0] = p + nn * 0.0004; pts[i, 1] = p + dd * L * 0.5 + nn * 0.0009; pts[i, 2] = p + dd * L + nn * 0.0006
    ob = make_hair_object("stubble", pts, melanin=melanin, redness=0.2)
    return ob


def set_radius(ob, r):
    import numpy as np
    hc = ob.data
    try:
        hc.radius_data if hasattr(hc, "radius_data") else None
        att = hc.attributes.get("radius") or hc.attributes.new("radius", "FLOAT", "POINT")
        att.data.foreach_set("value", np.full(len(att.data), r, dtype=np.float32))
    except Exception as e:
        print("radius", e)


def stubble_shade(body_ob, attr="stubble", col=(0.18, 0.15, 0.14), amount=0.55):
    """Shaved-stubble look in the shader: fine dark dots (hair stumps) inside the painted region."""
    for m in body_ob.data.materials:
      if not m or not m.use_nodes: continue
      for nt in _trees(m):
        b = [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]
        if not b: continue
        b = b[0]; inp = b.inputs["Base Color"]
        if not inp.is_linked: continue
        src = inp.links[0].from_socket
        a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = attr
        tc = nt.nodes.new("ShaderNodeTexCoord")
        vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 2600; vo.inputs["Randomness"].default_value = 1.0
        nt.links.new(tc.outputs["Object"], vo.inputs[0])
        dots = nt.nodes.new("ShaderNodeMapRange"); dots.inputs[1].default_value = 0.05; dots.inputs[2].default_value = 0.28; dots.inputs[3].default_value = 1.0; dots.inputs[4].default_value = 0.25
        nt.links.new(vo.outputs["Distance"], dots.inputs[0])
        mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; nt.links.new(a.outputs["Fac"], mu.inputs[0]); nt.links.new(dots.outputs[0], mu.inputs[1])
        m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; m2.inputs[1].default_value = amount; nt.links.new(mu.outputs[0], m2.inputs[0])
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[7].default_value = (*col, 1)
        nt.links.new(m2.outputs[0], mx.inputs[0]); nt.links.new(src, mx.inputs[6]); nt.links.new(mx.outputs[2], inp)



HERE = __import__("os").path.dirname(__file__)


def finish(rig, who, scarf=False):
    """Make a library rig into the fixed lead: same face, eyes, skin, hair in every scene. who: 'her' or 'him'."""
    import os
    chars = __import__(__name__)
    body = [o for o in rig.children_recursive if o.name.endswith(".body")][0]
    eye = [o for o in rig.children_recursive if o.name.endswith("high-poly")][0]
    if who == "him":
        new_eyes(rig, eye, iris=(0.03, 0.018, 0.008), iris2=(0.13, 0.08, 0.035))
        if os.environ.get("RELAXSH", "1") == "1": relax_shoulders(rig, float(os.environ.get("SHDEG", "7")))
    else:
        new_eyes(rig, eye, iris=(0.035, 0.02, 0.009), iris2=(0.15, 0.085, 0.035), R=0.0119)   # deeper brown, a touch smaller: less "wide-eyed doll"
    skin_polish(body)
    # relaxed hands: fingers softly curled, a little different on each side (flat splayed fingers read stiff)
    try:
        import people as _pp
        _pp.hand_shape(rig, "l", float(os.environ.get("GRIPL", "0.3"))); _pp.hand_shape(rig, "r", float(os.environ.get("GRIPR", "0.38")))
    except Exception as e: print("HANDSKIP", e)
    fabric_wrinkles(rig)
    files = {"her": ["face_her_v2.py", "face_hair.py"], "him": ["face_him_v2.py"]}[who]
    g = dict(chars=chars, rig=rig, body=body, eye=eye, bpy=bpy, os=os, CLEAR=1.6 if scarf else 1.0)
    for f in files:
        exec(open(os.path.join(HERE, f)).read(), g)
    return body


from lib import flat
def hem_fix(_rig, key, amt):
    _sw = [o for o in _rig.children_recursive if key in o.name][0]
    _bd = [o for o in _rig.children_recursive if o.name.endswith(".body")][0]
    zs = [v.co.z for v in _sw.data.vertices]; z0, z1 = min(zs), max(zs); band = (z1 - z0) * 0.22
    hem = _sw.vertex_groups.new(name="hem")
    for v in _sw.data.vertices:
        w = 1.0 - (v.co.z - z0) / band
        if w > 0: hem.add([v.index], min(1.0, w * 1.4), "REPLACE")
    dn = _sw.modifiers.new("hem_down", "DISPLACE"); dn.vertex_group = "hem"; dn.direction = "Z"; dn.space = "LOCAL"
    dn.strength = -amt; dn.mid_level = 0.0
    sw = _sw.modifiers.new("hem_hug", "SHRINKWRAP"); sw.target = _bd; sw.vertex_group = "hem"
    sw.wrap_method = "NEAREST_SURFACEPOINT"; sw.wrap_mode = "ABOVE_SURFACE"; sw.offset = 0.007
    _j = [m.type for m in _sw.modifiers].index("ARMATURE")
    _sw.modifiers.move([m.name for m in _sw.modifiers].index("hem_down"), _j); _j = [m.type for m in _sw.modifiers].index("ARMATURE")
    _sw.modifiers.move([m.name for m in _sw.modifiers].index("hem_hug"), _j + 1)
    # the hem always lies OVER the trousers (never sinks into them): push it outside the trouser surface
    _pn = [o for o in _rig.children_recursive if o.type == "MESH" and ("pants" in o.name or "trouser" in o.name)]
    if _pn:
        s2 = _sw.modifiers.new("hem_over_pants", "SHRINKWRAP"); s2.target = _pn[0]; s2.vertex_group = "hem"
        s2.wrap_method = "NEAREST_SURFACEPOINT"; s2.wrap_mode = "OUTSIDE"; s2.offset = 0.004
        _sw.modifiers.move([m.name for m in _sw.modifiers].index("hem_over_pants"), [m.name for m in _sw.modifiers].index("hem_hug") + 1)
    print("HEM", _sw.name, z0, z1)
def waist_band(_rig, nm, col):
    """A thin dark knit undershirt over the waist skin, so no bare skin shows between top and trousers when seated."""
    if os.environ.get("HERUNDER") == "off": return   # standing stills: no seated gap to fill
    _pb = [o for o in _rig.children_recursive if o.name.endswith(".body")][0]
    _z0 = _rig.data.bones["pelvis"].head_local.z - 0.06; _z1 = _rig.data.bones["spine_03"].head_local.z
    _um = flat(nm, col, rough=0.8, bump=0.25, bscale=900)
    _pb.data.materials.append(_um); _ui = len(_pb.data.materials) - 1
    _bw = _pb.matrix_world; _iw = _rig.matrix_world.inverted()
    for _f in _pb.data.polygons:
        _c = _iw @ (_bw @ _f.center)
        if _z0 < _c.z < _z1 and abs(_c.x) < 0.22: _f.material_index = _ui

def clothes_fix(rig, who):
    """No bare waist between top and trousers (dream stills)."""
    if who == "her":
        # trouser waistband pulled in snug to the body, so the sweater hem always lies outside it
        _pn = [o for o in rig.children_recursive if o.type == "MESH" and "pants" in o.name]
        _bd = [o for o in rig.children_recursive if o.name.endswith(".body")][0]
        if _pn:
            pz = [v.co.z for v in _pn[0].data.vertices]; z1 = max(pz); z0 = min(pz); band = (z1 - z0) * 0.12
            g = _pn[0].vertex_groups.new(name="waist")
            for v in _pn[0].data.vertices:
                w = (v.co.z - (z1 - band)) / band
                if w > 0: g.add([v.index], min(1.0, w * 1.5), "REPLACE")
            sw = _pn[0].modifiers.new("waist_snug", "SHRINKWRAP"); sw.target = _bd; sw.vertex_group = "waist"
            sw.wrap_method = "NEAREST_SURFACEPOINT"; sw.wrap_mode = "ON_SURFACE"; sw.offset = 0.002
            _j = [m.type for m in _pn[0].modifiers].index("ARMATURE")
            _pn[0].modifiers.move([m.name for m in _pn[0].modifiers].index("waist_snug"), _j + 1)
        import os; (os.environ.get("HERUNDER") == "off") or waist_band(rig, "her_under", tuple(float(v) for v in os.environ.get("HERUNDER", "0.3,0.28,0.25").split(",")))   # same tone as her grey sweater: where the body shows through the knit it reads as sweater, not dark patches
        try: hem_fix(rig, "sweater", 0.08)
        except Exception as e: print("HEMSKIP", e)
        sweater_outside(rig)
    else:
        waist_band(rig, "him_under", (0.02, 0.02, 0.025))


def relax_shoulders(rig, deg=7.0):
    """Drop both shoulders a little (the mocap pose and the boxy jacket read as hunched, raised shoulders).
    Rotates each clavicle about the body's forward axis so its outer end goes down; keyed so frame changes keep it."""
    import math as _m
    from mathutils import Matrix as _M
    fwd = (rig.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
    for side in ("l", "r"):
        bn = "clavicle_" + side
        if bn not in rig.pose.bones: continue
        pb = rig.pose.bones[bn]; pb.rotation_mode = "QUATERNION"
        bpy.context.view_layer.update()
        mw = rig.matrix_world @ pb.matrix; piv = mw.to_translation()
        z0 = (rig.matrix_world @ pb.tail).z
        for sgn in (1, -1):
            R = _M.Translation(piv) @ _M.Rotation(_m.radians(deg) * sgn, 4, fwd) @ _M.Translation(-piv)
            pb.matrix = rig.matrix_world.inverted() @ (R @ mw)
            bpy.context.view_layer.update()
            if (rig.matrix_world @ pb.tail).z < z0 - 1e-4: break
        for fr in (0, 1, 60, 200):
            pb.keyframe_insert("rotation_quaternion", frame=fr)
    bpy.context.view_layer.update()



def fabric_wrinkles(rig):
    """Real trousers and jacket sleeves have folds and creases: soft vertical drape folds plus small creases bunching
    at knees and elbows (smooth, untouched cloth reads as plastic)."""
    import bpy
    for o in rig.children_recursive:
        if o.type != "MESH" or not any(k in o.name for k in ("pants", "trouser", "casualsuit", "jeans")): continue
        if "wrinkle_folds" in o.modifiers: continue
        tx = bpy.data.textures.get("fab_folds") or bpy.data.textures.new("fab_folds", "STUCCI")
        tx.noise_scale = 0.035; tx.turbulence = 3.0
        d = o.modifiers.new("wrinkle_folds", "DISPLACE"); d.texture = tx; d.strength = 0.0045; d.mid_level = 0.5
        d.texture_coords = "LOCAL"
        _a = [i for i, m in enumerate(o.modifiers) if m.type == "ARMATURE"]
        if _a: o.modifiers.move(len(o.modifiers) - 1, _a[0])      # fold before posing, so the folds follow the body
        for m in o.data.materials:
            if not m or not m.use_nodes: continue
            nt = m.node_tree; b = [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]
            if not b or b[0].inputs["Normal"].is_linked: continue
            w = nt.nodes.new("ShaderNodeTexWave"); w.wave_type = "BANDS"; w.bands_direction = "Z"
            w.inputs["Scale"].default_value = 9.0; w.inputs["Distortion"].default_value = 9.0; w.inputs["Detail"].default_value = 4.0
            bm = nt.nodes.new("ShaderNodeBump"); bm.inputs["Strength"].default_value = 0.18; bm.inputs["Distance"].default_value = 0.004
            nt.links.new(w.outputs["Fac"], bm.inputs["Height"]); nt.links.new(bm.outputs["Normal"], b[0].inputs["Normal"])



def sweater_outside(rig):
    """The lower half of the sweater always lies outside the trousers and the body (no waistband or skin showing
    through the knit at the hips)."""
    sw = [o for o in rig.children_recursive if o.type == "MESH" and "sweater" in o.name]
    if not sw or "out_pants" in sw[0].modifiers: return
    sw = sw[0]
    zs = [v.co.z for v in sw.data.vertices]; z0, z1 = min(zs), max(zs)
    vg = sw.vertex_groups.new(name="lower_half")
    for v in sw.data.vertices:
        w = max(0.0, min(1.0, ((z0 + float(os.environ.get("SWOUT", "0.7")) * (z1 - z0)) - v.co.z) / (0.08 * (z1 - z0))))
        if w > 0: vg.add([v.index], w, "REPLACE")
    bd = [c for c in rig.children_recursive if c.name.endswith(".body")][0]
    pn = [c for c in rig.children_recursive if c.type == "MESH" and "pants" in c.name]
    for tg, nm, off in [(bd, "out_body", 0.006)] + [(p_, "out_pants", 0.005) for p_ in pn[:1]]:
        m2 = sw.modifiers.new(nm, "SHRINKWRAP"); m2.target = tg; m2.wrap_method = "NEAREST_SURFACEPOINT"
        m2.wrap_mode = "OUTSIDE"; m2.offset = off; m2.vertex_group = "lower_half"
    sub = [m for m in sw.modifiers if m.type == "SUBSURF"]
    if sub:
        for nm in ("out_body", "out_pants"):
            if nm in sw.modifiers: sw.modifiers.move(list(sw.modifiers).index(sw.modifiers[nm]), list(sw.modifiers).index(sub[0]))


def chest_tuck(rig, depth=0.006, radius=0.07):
    """Pull the body in under the sweater at the sternum: a skin-coloured spike poked through the knit at the centre
    of her chest in stills 2/3 (Dec 22). Shape key on the body, measured from the spine_03 bone (pose-independent)."""
    from mathutils import Vector
    body = [c for c in rig.children_recursive if c.name.endswith(".body")][0]
    me = body.data
    if not me.shape_keys: body.shape_key_add(name="Basis")
    sk = body.shape_key_add(name="chest_tuck", from_mix=False)
    b = rig.data.bones["spine_03"]
    c0 = b.head_local * 0.4 + b.tail_local * 0.6
    basis = me.shape_keys.key_blocks[0].data
    n = 0
    for i, v in enumerate(basis):
        d = v.co - c0
        if d.y < -0.04:      # front of the chest only (rig faces -y)
            r2 = (d.x ** 2 + d.z ** 2) ** 0.5
            if r2 < radius:
                w = 0.5 + 0.5 * math.cos(math.pi * r2 / radius)
                sk.data[i].co = v.co + Vector((0, depth * w, 0)); n += 1
    sk.value = 1.0
    print("CHESTTUCK verts", n)


def slit_fill(rig, groups=("spine_01", "spine_02", "spine_03", "pelvis"), wmin=0.5):
    """Skin showing through slits/holes in the sweater (2/3 chest, 6b waist) reads as holes. Give the torso body faces
    (dominated by the spine/pelvis bones, which the sweater always covers) the sweater's own knit material, so any
    gap shows knit, never skin. Arms, neck and head keep skin."""
    import bpy
    body = [c for c in rig.children_recursive if c.type == "MESH" and c.name.endswith(".body")]
    sw = [c for c in rig.children_recursive if c.type == "MESH" and "sweater" in c.name.lower()]
    if not body or not sw or not sw[0].data.materials: print("SLITFILL skip"); return 0
    body = body[0]; sm = sw[0].data.materials[0]
    if sm.name not in [m.name for m in body.data.materials if m]: body.data.materials.append(sm)
    mi = [i for i, m in enumerate(body.data.materials) if m and m.name == sm.name][0]
    gi = {body.vertex_groups[g].index for g in groups if g in body.vertex_groups}
    tors = set()
    for v in body.data.vertices:
        if sum(e.weight for e in v.groups if e.group in gi) >= wmin: tors.add(v.index)
    n = 0
    for f in body.data.polygons:
        if all(v in tors for v in f.vertices): f.material_index = mi; n += 1
    print("SLITFILL torso faces", n); return n


def short_cut(rig, body_ob, n=300000, seed=21, melanin=0.92, redness=0.2, tag="him"):
    """Men's short taper cut (ref: 'short textured crop / classic taper', barber charts): top 4-5 cm combed forward
    and slightly to his left with a soft lift at the fringe, crown 3 cm lying back/down, sides tapered from 1.3 cm at
    the parietal ridge to 0.5 cm above the ear, nape 0.4 cm. Lengths and directions vary by region (one length
    everywhere = bowl/helmet: 'new' 12:xx). A dark scalp card 1.5 mm out sits under it so density gaps read as hair
    shadow, not skin dots (the old 'dotted' look)."""
    import numpy as np, bmesh as _bm_
    rng = np.random.default_rng(seed)
    hd = rig.data.bones["head"].head_local
    co = mixed_coords(body_ob) - np.array(tuple(hd))
    cran = co[(co[:, 2] > 0.1) & (co[:, 2] < 0.26) & (np.abs(co[:, 0]) < 0.12)]
    top = cran[:, 2].max()
    c = np.array([0.0, (cran[:, 1].min() + cran[:, 1].max()) / 2, 0.0])
    rad = np.array([np.abs(cran[:, 0]).max(), (cran[:, 1].max() - cran[:, 1].min()) / 2, 0.0])
    c[2] = top - rad[0] * 1.15; rad[2] = rad[0] * 1.15
    # hair19: the root mask itself left a bald band (no roots below z 0.065 over the ear, 0.025 at the nape) = the hard
    # horizontal line + bald nape in every view. Real taper hairline wraps ~1 cm over the ear and ends at the nape
    _EAR = float(os.environ.get("SCEAR", "0.045")); _NAPE = float(os.environ.get("SCNAPE", "0.0"))
    def ok(p):
        if p[2] < min(0.0, _NAPE) - 0.001 or p[2] > top + 0.01 or abs(p[0]) > rad[0] * 1.05: return False
        if p[1] < c[1] - rad[1] * 0.55 and p[2] < top - 0.04: return False      # forehead hairline (hair5: -0.032 receded too far)
        if p[2] < _EAR and p[1] < c[1] + rad[1] * 0.0 and abs(p[0]) > rad[0] * 0.6: return False   # in front of / over the ear (hair2: 0.09 left a bald undercut band)
        if p[2] < 0.04 and p[1] < c[1] + rad[1] * 0.3: return False
        if p[2] < _NAPE: return False                                        # nape hairline (hair7 ran down the neck)
        return True
    tris = []; card_f = []
    for f in body_ob.data.polygons:
        p = co[list(f.vertices)].mean(0)
        if ok(p):
            tris.append((list(f.vertices), f.area))
            # card only well inside the hair area (its edge must never show at the hairline)
            q = p.copy(); inner = ok(q + np.array([0, -0.012, -0.012])) and ok(q + np.array([0.012 * np.sign(q[0] or 1), 0, -0.012]))
            if inner: card_f.append(f.index)
    areas = np.array([a for _, a in tris]); pr = areas / areas.sum()
    pick = rng.choice(len(tris), size=n, p=pr)
    roots = np.zeros((n, 3))
    for i, k in enumerate(pick):
        vs = co[tris[k][0]]; w = rng.dirichlet(np.ones(len(vs))); roots[i] = (vs * w[:, None]).sum(0)
    # 12b2 (the director: "both haircuts look very weird"): real short hair has a SOFT edge (density thins out over ~1 cm at
    # the hairline, temples, over the ears and at the nape) and fine combed strands, not curly lumps with a hard edge.
    _offs = [np.array(o) for o in ((0, -0.009, 0), (0, 0.009, 0), (0, 0, -0.009), (0.009, 0, 0), (-0.009, 0, 0))]
    edge = np.array([any(not ok(r_ + o_) for o_ in _offs) for r_ in roots])
    keep = ~edge | (rng.random(n) < 0.4)
    roots = roots[keep]; edge = edge[keep]; n = len(roots)
    rel = roots - c; nrm = rel / np.linalg.norm(rel, axis=1, keepdims=True)
    # hair12: height alone counted the upper BACK of the head as 'top', so 2 cm crown hair hung down the back as a
    # skirt. 'Top' = where the scalp faces up (outward normal z), so back and sides get the short taper
    h = np.clip((nrm[:, 2] - 0.45) / 0.35, 0, 1) * np.clip((roots[:, 2] - (top - 0.09)) / 0.04, 0, 1)
    front = np.clip((c[1] - roots[:, 1]) / rad[1], -1, 1)              # +1 at the hairline, -1 at the back
    low = np.clip((0.09 - roots[:, 2]) / 0.09, 0, 1)                   # 1 at the nape/ear level
    # hair1: 4.5 cm combed forward fell over the forehead as a blunt bowl fringe -> top 3 cm, front 3.4 cm, swept up/aside
    L = 0.005 + 0.006 * (1 - low) + h * (0.02 + 0.006 * np.clip(front, 0, 1)) - 0.008 * h * np.clip(-front, 0, 1)
    # hair11: sides/back at 1-1.3 cm, combed down, left the skull under the occiput and hung as a mushroom skirt with
    # a hard bottom line. Taper: sides/back 4-8 mm, shortest at the nape, growing only on the top 3 cm
    # SPEC (the director 15:30: research, don't guess). Classic short taper / crew cut for a ~30-year-old (barber guard chart,
    # fashionbeans 'haircut numbers': #1 3 mm, #2 6 mm, #3 10 mm, #4 13 mm): top 30 mm (35 at the front, 25 at the
    # crown), taper starts at the parietal ridge at #4 13 mm, sides/back #3 10 -> #2 6 mm, nape/around the ears #1 3 mm
    # hair17: np.where at h>0.35 jumped 13 -> 30 mm in one step = a visible bowl line round the head. Real taper
    # blends over the parietal band (~2-3 cm): smoothstep on h from 0.15 to 0.75
    _top = 0.03 + 0.005 * np.clip(front, 0, 1) - 0.005 * np.clip(-front, 0, 1)
    _sid = 0.004 + (0.014 - 0.004) * np.clip(1 - low, 0, 1) ** 1.0   # hair18: sides read bald -> #1.5 at nape up to #4
    _sm = np.clip((h - 0.05) / 0.8, 0, 1); _sm = _sm * _sm * (3 - 2 * _sm)
    L = _sid * (1 - _sm) + _top * _sm
    L *= rng.uniform(0.85, 1.15, n); L[edge] *= 0.45   # shorter at the edge: a feathered hairline, not a cut line
    # comb: top forward + to his left, crown back/down, sides down and back
    d_top = np.stack([np.full(n, 0.75), np.full(n, -0.55), np.full(n, 0.1)], 1)   # up and over to his left, not down the brow
    d_crn = np.stack([np.zeros(n), np.full(n, 0.6), np.full(n, -0.8)], 1)
    d_sid = np.stack([np.sign(roots[:, 0]) * 0.15, np.full(n, 0.35), np.full(n, -1.0)], 1)
    wt = h[:, None] * np.clip(0.5 + front, 0, 1)[:, None]; wc = h[:, None] * np.clip(0.5 - front, 0, 1)[:, None]
    d = d_top * wt + d_crn * wc + d_sid * (1 - h)[:, None] + rng.normal(0, float(os.environ.get("SCNOISE", "0.05")), (n, 3))   # combed, not curly
    d -= nrm * (d * nrm).sum(1, keepdims=True) * 0.85                  # lie along the scalp
    d += nrm * (0.2 + 0.7 * h * np.clip(front, 0, 1))[:, None] * 0.5  # lift, most at the front (textured quiff, no bowl edge)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    # hair5: an ellipsoid stand-in for the skull floated the back hair off as a helmet and made the sides dive into the
    # skin (dots). Every point is now projected onto the REAL scalp (nearest scalp vertex + its normal) at a small
    # offset that grows toward the tip: 1.5 mm on the sides/back, up to 6 mm on top (volume), so strands lie flat
    from mathutils import kdtree as _kd
    _bmn = _bm_.new(); _bmn.from_mesh(body_ob.data); _bmn.verts.ensure_lookup_table()
    for v in _bmn.verts: v.co = tuple(co[v.index])
    _bmn.normal_update()
    _vi = np.where((co[:, 2] > -0.03) & (co[:, 2] < top + 0.02) & (np.abs(co[:, 0]) < rad[0] * 1.15))[0]
    _V = co[_vi]; _N = np.array([tuple(_bmn.verts[int(i)].normal) for i in _vi]); _bmn.free()
    # hair6: hair came out under the skin -> normals point inward on this mesh. Force outward (away from the skull centre)
    _sg = np.sign(((_V - c) * _N).sum(1)); _sg[_sg == 0] = 1; _N = _N * _sg[:, None]
    _tree = _kd.KDTree(len(_vi))
    for j, p in enumerate(_V): _tree.insert(tuple(p), j)
    _tree.balance()
    def _proj(P, off):
        out = np.empty_like(P)
        for i in range(len(P)):
            # hair7: one vertex's plane per step made kinks -> flat 'bark' plates. Blend the 4 nearest (inverse distance)
            _h4 = _tree.find_n(tuple(P[i]), 4); _w = np.array([1.0 / (q[2] + 1e-4) for q in _h4]); _w /= _w.sum()
            _vv = sum(_V[q[1]] * wq for q, wq in zip(_h4, _w)); _nn = sum(_N[q[1]] * wq for q, wq in zip(_h4, _w)); _nn /= np.linalg.norm(_nn)
            out[i] = P[i] - _nn * np.dot(P[i] - _vv, _nn) + _nn * off[i]
        return out
    K = 6; pts = np.zeros((n, K, 3))
    vol = 0.0015 + 0.0045 * h * (0.6 + 0.4 * np.clip(front, 0, 1))   # on top of a 1 mm base (subsurf pulls the skin in)
    # hair9/10: projecting EVERY step onto the low-poly scalp made each strand zig-zag at the mesh spacing (~1 cm):
    # rendered as curly lumps whatever the denoiser. Now: one smooth curve per strand in the root's tangent plane,
    # bending gently down onto the skull (quadratic), lifted by its volume offset. No per-step snapping.
    r0 = _proj(roots, np.full(n, 0.0002))
    nr = np.zeros((n, 3))
    for i in range(n):
        _h4 = _tree.find_n(tuple(r0[i]), 4); _w = np.array([1.0 / (q[2] + 1e-4) for q in _h4]); _w /= _w.sum()
        _nn = sum(_N[q[1]] * wq for q, wq in zip(_h4, _w)); nr[i] = _nn / np.linalg.norm(_nn)
    tg = d - nr * (d * nr).sum(1, keepdims=True); tg /= np.maximum(np.linalg.norm(tg, axis=1, keepdims=True), 1e-6)
    # curvature that follows a skull of radius ~9 cm: drop = s^2 / (2R)
    for k in range(K):
        t = k / (K - 1); s_ = L * t
        _R = 0.09 - 0.035 * (1 - h)   # sides/back hug tighter (the skull turns in under the occiput)
        pts[:, k] = r0 + tg * s_[:, None] - nr * (s_ ** 2 / (2 * _R))[:, None] + nr * (0.0008 + vol * t ** 0.7)[:, None]
    # hair13: a straight tangent strand still left the skull under the crown (back skirt with a hard rim). Clamp every
    # point to the scalp SURFACE (nearest point on the faces, continuous: no zig-zag) at its own offset, only when it
    # is more than 2 mm off that offset (inside the skin or floating)
    if os.environ.get("SCCLAMP", "0") != "1": print("SHORTCUT clamp off (Blender Shrinkwrap Hair Curves does it)"); return _finish_sc(tag, pts, hd, melanin, redness, body_ob, co, card_f, rng, n, top, rad, c)
    from mathutils.bvhtree import BVHTree as _BVH
    from mathutils import Vector as _Vc
    _fl = [list(f.vertices) for f in body_ob.data.polygons if np.linalg.norm(co[list(f.vertices)].mean(0) - c) < 0.2]
    _bvh = _BVH.FromPolygons([tuple(p_) for p_ in co], _fl)
    _off = np.array([0.0008 + vol * (k / (K - 1)) ** 0.7 for k in range(K)]).T   # n x K
    _ncl = 0
    for i in range(n):
        for k in range(1, K):
            q = _Vc(tuple(pts[i, k])); hit = _bvh.find_nearest(q)
            if hit[0] is None: continue
            loc, nor = hit[0], hit[1]
            if nor.dot(_Vc(tuple(c)) - loc) > 0: nor = -nor          # outward
            dd = (q - loc).dot(nor)
            if abs(dd - _off[i, k]) > 0.002:
                pts[i, k] = tuple(loc + nor * _off[i, k]); _ncl += 1
    print("SHORTCUT clamped points", _ncl)
    return _finish_sc(tag, pts, hd, melanin, redness, body_ob, co, card_f, rng, n, top, rad, c)


def _finish_sc(tag, pts, hd, melanin, redness, body_ob, co, card_f, rng, n, top, rad, c):
    import numpy as np, bmesh as _bm_
    pts += np.array(tuple(hd))
    ob = make_hair_object(tag + "_shortcut", pts, melanin=melanin, redness=redness)
    # hair18 research: real scalp ~150 hairs/cm2 x ~450 cm2 = ~70k hairs of 0.07 mm. 275k strands of 0.18 mm covered
    # the scalp ~30 times over (n*2r*L/area) -> a solid matted helmet. Now 0.08 mm and fewer strands (~8x cover)
    try: set_radius(ob, float(os.environ.get("SCRAD", "0.00004")))
    except Exception as e: print("SC radius skip", e)
    # dark scalp card under the hair
    bm = _bm_.new(); bm.from_mesh(body_ob.data)
    bm.verts.ensure_lookup_table(); _mx = co + np.array(tuple(hd))
    for v in bm.verts: v.co = tuple(_mx[v.index])
    bm.normal_update()
    for v in bm.verts: v.co = v.co + v.normal * 0.0015
    keep = set(card_f)
    _bm_.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep], context="FACES_ONLY")
    _bm_.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    me = bpy.data.meshes.new(tag + "_scalp_dark"); bm.to_mesh(me); bm.free()
    for kb in []: pass
    card = bpy.data.objects.new(tag + "_scalp_dark", me); bpy.context.collection.objects.link(card)
    card.modifiers.new("sub", "SUBSURF").levels = 1; card.modifiers["sub"].render_levels = 2
    import numpy as _np
    vco = _np.array([tuple(v.co) for v in me.vertices]) - _np.array(tuple(hd)) if False else None
    m = bpy.data.materials.new("scalp_shadow"); m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF"); b.inputs["Base Color"].default_value = (0.018, 0.012, 0.009, 1); b.inputs["Roughness"].default_value = 0.85
    me.materials.append(m)
    print("SHORTCUT hairs", n, "card faces", len(keep))
    return ob, card


def her_hair_sim(rig, body, colliders=(), guides_every=40, frames=48, children=140000, radius=0.000045, name="her_long_hair"):
    """the director 15:42: her hair must fall/sway like real hair (it stuck out straight into the seat) and read as many fine
    strands, not ribbons. Research (Blender 5.3 manual 'Hair Dynamics'): Blender's own Hair Dynamics node group
    (XPBD thin-rod solver: gravity, damping, collision with the attached surface + effector colliders) on GUIDE
    curves, then Blender's 'Interpolate Hair Curves' grows fine children between the guides (studio.blender.org
    procedural hair workflow: guides -> interpolate -> clump). Colliders get Blender's 'Collider' group.
    Steps the scene frames so the hair settles; the caller renders the last frame."""
    import numpy as np
    src = bpy.data.objects.get(name)
    if not src: print("HAIRSIM no hair"); return None
    D = "/usr/local/lib/python3.13/dist-packages/bpy/5.3/datafiles/assets/nodes/"
    need = {"procedural_hair_node_assets.blend": ["Attach Hair Curves to Surface", "Interpolate Hair Curves", "Set Hair Curve Profile", "Clump Hair Curves"],
            "geometry_nodes_dynamics_assets.blend": ["Hair Dynamics", "Collider"]}
    for f, gs in need.items():
        gs = [g for g in gs if g not in bpy.data.node_groups]
        if gs:
            with bpy.data.libraries.load(D + f) as (_s, _d): _d.node_groups = gs
    # guides: every Nth strand of the styled hair (its shape is the rest shape the solver keeps)
    hc = src.data; K = len(hc.curves[0].points)
    pos = np.zeros(len(hc.points) * 3, np.float32); hc.position_data.foreach_get("vector", pos); pos = pos.reshape(-1, K, 3)
    g = pos[::guides_every]
    gc = bpy.data.hair_curves.new(name + "_guides"); gc.add_curves([K] * len(g))
    gc.position_data.foreach_set("vector", g.reshape(-1).astype(np.float32))
    for m in hc.materials: gc.materials.append(m)
    gob = bpy.data.objects.new(name + "_sim", gc); bpy.context.collection.objects.link(gob)
    gob.parent = src.parent; gob.parent_type = src.parent_type; gob.parent_bone = src.parent_bone
    gob.matrix_parent_inverse = src.matrix_parent_inverse.copy(); gob.matrix_basis = src.matrix_basis.copy()
    uv = body.data.uv_layers.active.name if body.data.uv_layers else "UVMap"
    try: gc.surface = body; gc.surface_uv_map = uv
    except Exception as e: print("HAIRSIM surface", e)
    # scalp mask on the body for the children (only where guides root)
    bpy.context.view_layer.update()
    roots_w = [gob.matrix_world @ __import__("mathutils").Vector(tuple(p)) for p in g[:, 0]]
    from mathutils import kdtree as _kd
    kt = _kd.KDTree(len(roots_w))
    for i, p in enumerate(roots_w): kt.insert(p, i)
    kt.balance()
    dg = bpy.context.evaluated_depsgraph_get(); be = body.evaluated_get(dg); bm = be.to_mesh()
    at = body.data.attributes.get("hair_mask") or body.data.attributes.new("hair_mask", "FLOAT", "POINT")
    nv = min(len(bm.vertices), len(body.data.vertices)); area = 0.0
    for i in range(nv):
        d = kt.find(be.matrix_world @ bm.vertices[i].co)[2]
        at.data[i].value = 1.0 if d < 0.012 else max(0.0, 1.0 - (d - 0.012) / 0.01)
    for f in bm.polygons:
        if all(at.data[v].value > 0.5 for v in f.vertices if v < nv): area += f.area
    be.to_mesh_clear()
    print("HAIRSIM guides", len(g), "scalp area m2 %.4f" % area)
    def gn(ob, grp, vals, attrs=None):
        m = ob.modifiers.new(grp, "NODES"); m.node_group = bpy.data.node_groups[grp]
        for it in m.node_group.interface.items_tree:
            if it.item_type != "SOCKET" or it.in_out != "INPUT": continue
            x = getattr(m.properties.inputs, it.identifier, None)
            if x is None: continue
            if it.name in vals and hasattr(x, "value"):
                try: x.value = vals[it.name]
                except Exception as e: print("HAIRSIM set", grp, it.name, e)
            if attrs and it.name in attrs and hasattr(x, "attribute_name"):
                try:
                    if hasattr(x, "use_attribute"): x.use_attribute = True
                    # lab2 OOM (14 GB): Blender 5 field inputs default to type VALUE, so attribute_name was ignored and
                    # the mask was 1 everywhere -> children over the whole body. Must switch the input to ATTRIBUTE
                    if hasattr(x, "type"): x.type = "ATTRIBUTE"
                    x.attribute_name = attrs[it.name]
                except Exception as e: print("HAIRSIM attr", grp, it.name, e)
        return m
    col = bpy.data.collections.new("hair_colliders"); bpy.context.scene.collection.children.link(col)
    # lab8: 40 s/frame with Surface Collision against her full posed body (toy: 0.15 s). Collide instead with a static
    # low-poly proxy of her posed body (evaluated once, decimated to ~3k faces), as a Collider effector
    _dg0 = bpy.context.evaluated_depsgraph_get(); _be0 = body.evaluated_get(_dg0)
    _pm = bpy.data.meshes.new_from_object(_be0, preserve_all_data_layers=False, depsgraph=_dg0)
    _prx = bpy.data.objects.new("her_hair_collider", _pm); _prx.matrix_world = body.matrix_world.copy()
    bpy.context.scene.collection.objects.link(_prx)
    _dc = _prx.modifiers.new("dec", "DECIMATE"); _dc.ratio = min(1.0, 3000.0 / max(1, len(_pm.polygons)))
    _prx.hide_render = True
    colliders = tuple(colliders) + (_prx,)
    print("HAIRSIM proxy faces", len(_pm.polygons), "ratio %.3f" % _dc.ratio)
    for o in colliders:
        try:
            col.objects.link(o)
        except Exception: pass
        gn(o, "Collider", {"Margin": 0.004, "Friction": 0.4, "Deforming": False})
    gn(gob, "Attach Hair Curves to Surface", {"Surface Object": body, "Snap to Surface": True}, attrs={"Surface UV Map": uv})
    gn(gob, "Hair Dynamics", {"Mode": "Physics (Experimental)", "Surface Collision": os.environ.get("SIMSURF", "0") == "1", "Deforming": False, "Edge Contacts": True,
                              "Bendiness": 0.35, "Root Bendiness": 0.15, "Stretchiness": 0.0, "Linear": 4.0, "Angular": 4.0,
                              "Constraint Steps": int(os.environ.get("SIMCS", "10")), "Substeps": int(os.environ.get("SIMSS", "5")), "Effectors Collection": col})   # lab3: 25 steps x 4000 guides took >10 min per frame
    gn(gob, "Interpolate Hair Curves", {"Density": children / max(area, 0.01), "Interpolation Guides": 6, "Part by Mesh Islands": False},
       attrs={"Density Mask": "hair_mask"})
    gn(gob, "Clump Hair Curves", {"Factor": 0.25, "Shape": 0.4, "Tip Spread": 0.003, "Preserve Length": True})
    gn(gob, "Set Hair Curve Profile", {"Radius": radius, "Shape": 0.5})
    src.hide_render = True
    sc = bpy.context.scene
    _post = [m for m in gob.modifiers if m.node_group and m.node_group.name in ("Interpolate Hair Curves", "Clump Hair Curves", "Set Hair Curve Profile")]
    for m in _post: m.show_viewport = False          # simulate the guides only (fast, small)
    src.hide_viewport = True                          # lab4: the 90k source strands were re-evaluated every frame
    # lab5: ~70 s/frame. Toy test: surface collision on a subdivided surface costs ~10x. Simulate against the
    # base body (subsurf off), switch it back on for the render
    _subs = [m for m in body.modifiers if m.type in ("SUBSURF", "MULTIRES") and m.show_viewport]
    for m in _subs: m.show_viewport = False
    import time as _tm_
    # lab6: still ~70 s/frame. frame_set re-evaluates the WHOLE scene each frame (clothes, cloth, both characters).
    # Toy test of the hair alone: 0.15 s/frame. So simulate in a scratch scene that holds only the guides (the body,
    # its rig and the colliders come along as dependencies), then FREEZE the result into the guide curves and drop the
    # dynamics modifier, so the main scene stays on its own frame
    # lab7: a scratch scene is never evaluated in background mode (0.0 s/frame, nothing moved). Instead hide every
    # object the sim does not need (hidden objects are not evaluated), step the main scene, then restore and go back to 1
    _need = {gob, body, rig} | set(colliders) | {body.parent} if body.parent else {gob, body, rig} | set(colliders)
    _hid = [o for o in sc.objects if o not in _need and not o.hide_viewport]
    for o in _hid: o.hide_viewport = True
    for f in range(1, frames + 1):
        _t0 = _tm_.time(); sc.frame_set(f)
        _dt = _tm_.time() - _t0; print("HAIRSIM frame", f, "%.1fs" % _dt, flush=True)
        if _dt > 120: raise RuntimeError("HAIRSIM frame too slow %.0fs" % _dt)
    _dgt = bpy.context.evaluated_depsgraph_get(); _evg = gob.evaluated_get(_dgt)
    _np = len(_evg.data.points)
    if _np == len(gob.data.points):
        _pp = np.zeros(_np * 3, np.float32); _evg.data.position_data.foreach_get("vector", _pp)
        gob.data.position_data.foreach_set("vector", _pp); gob.data.update_tag()
        _dm = [m for m in gob.modifiers if m.node_group and m.node_group.name == "Hair Dynamics"]
        for m in _dm: gob.modifiers.remove(m)
        # the director 16:58: keep HER approved look (the 90k clumped wavy strands); add only the physics. So the sim result
        # is not used as new interpolated children: each original strand gets the displacement of its 4 nearest guides
        # (inverse distance by root), point by point, then the guides are removed and the original object shows again
        if os.environ.get("SIMMODE", "deform") == "deform":
            from mathutils import kdtree as _kdh
            _rest = pos[::guides_every]; _sim = _pp.reshape(-1, K, 3); _dl = _sim - _rest
            _kt = _kdh.KDTree(len(_rest))
            for _j, _r in enumerate(_rest[:, 0]): _kt.insert(tuple(_r), _j)
            _kt.balance()
            _new = pos.copy()
            for _i in range(len(pos)):
                _nb = _kt.find_n(tuple(pos[_i, 0]), 4); _w = np.array([1.0 / (q[2] + 1e-3) for q in _nb]); _w /= _w.sum()
                _new[_i] += sum(_dl[q[1]] * wq for q, wq in zip(_nb, _w))
            src.data.position_data.foreach_set("vector", _new.astype(np.float32).ravel()); src.data.update_tag()
            src.hide_viewport = False; src.hide_render = False
            print("HAIRSIM deformed original strands", len(pos), "mean tip drop %.3f m" % float((pos[:, -1, 2] - _new[:, -1, 2]).mean()), flush=True)
            bpy.data.objects.remove(gob)
            for o in _hid: o.hide_viewport = False
            sc.frame_set(1)
            return src
        print("HAIRSIM frozen", _np, "points; tip drop %.3f m" % float((pos[::guides_every][:, -1, 2]).mean() - _pp.reshape(-1, K, 3)[:, -1, 2].mean()), flush=True)
    else:
        print("HAIRSIM freeze skipped: point count", _np, len(gob.data.points))
    for o in _hid: o.hide_viewport = False
    sc.frame_set(1)
    for m in _post: m.show_viewport = True
    for m in _subs: m.show_viewport = True
    _ev = gob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    _nc = len(_ev.data.curves) if hasattr(_ev.data, "curves") else -1
    print("HAIRSIM settled frames", frames, "curves", _nc, flush=True)
    if _nc > children * 3: raise RuntimeError("HAIRSIM too many children %d (mask not applied)" % _nc)
    return gob
