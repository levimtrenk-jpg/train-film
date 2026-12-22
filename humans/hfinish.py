# Post-build polish for MPFB characters: hide body under clothes, skin tuning.
import bpy, math
from mathutils.bvhtree import BVHTree
from mathutils import Vector

NOT_CLOTH = ("eyebrow", "eyelash", "high-poly", "low-poly", "teeth", "tongue", ".body", "hair", "_bob", "ponytail", "short0", "bob0", "braid", "afro", "long0", "strands")

def cloth_objects(rig):
    return [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig and not any(k in o.name.lower() for k in NOT_CLOTH)]

def mask_under_clothes(body, clothes, out=0.03, inside=0.012, edge_keep=0.03):
    from mathutils.kdtree import KDTree
    dg = bpy.context.evaluated_depsgraph_get()
    trees = []; bpts = []
    for c in clothes:
        ev = c.evaluated_get(dg); me = ev.to_mesh()
        vs = [c.matrix_world @ v.co for v in me.vertices]; fs = [tuple(p.vertices) for p in me.polygons]
        trees.append(BVHTree.FromPolygons(vs, fs))
        cnt = {}
        for p in me.polygons:
            for ek in p.edge_keys: cnt[ek] = cnt.get(ek, 0) + 1
        for (a, b), k in cnt.items():
            if k == 1: bpts.append((vs[a] + vs[b]) / 2)
        ev.to_mesh_clear()
    kd = KDTree(max(1, len(bpts)))
    for i, p in enumerate(bpts): kd.insert(p, i)
    kd.balance()
    # body in rest (no modifiers except shape keys) so indices match the real mesh
    for m in body.modifiers: m.show_viewport = m.type == 'ARMATURE'
    dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg); me = ev.to_mesh()
    hide = []
    for v in me.vertices:
        p = body.matrix_world @ v.co; n = (body.matrix_world.to_3x3() @ v.normal).normalized()
        if bpts and kd.find(p)[2] < edge_keep: continue
        for t in trees:
            h = t.ray_cast(p - n * 0.002, n, out)
            h2 = t.ray_cast(p, -n, inside)
            if h[0] is not None or h2[0] is not None:
                hide.append(v.index); break
    ev.to_mesh_clear()
    for m in body.modifiers: m.show_viewport = True
    g = body.vertex_groups.get("covered") or body.vertex_groups.new(name="covered")
    g.add(hide, 1.0, 'REPLACE')
    md = body.modifiers.new("Hide covered", 'MASK'); md.vertex_group = "covered"; md.invert_vertex_group = True
    # mask must run before subdivision
    while body.modifiers.find(md.name) > 1:
        bpy.ops.object.modifier_move_up({"object": body}, modifier=md.name) if False else body.modifiers.move(body.modifiers.find(md.name), body.modifiers.find(md.name) - 1)
    sub = body.modifiers.find("Subdivision")
    if sub >= 0 and body.modifiers.find(md.name) > sub:
        body.modifiers.move(body.modifiers.find(md.name), sub)
    return len(hide)

def tune_skin(body, sss=1.0, scale=0.0045, rough=0.42, pore=0.35):
    m = body.active_material
    g = [n for n in m.node_tree.nodes if n.type == 'GROUP'][0]
    vals = {"SSS strength": sss, "SSS radius scale": scale, "Roughness": rough, "Pore strength": pore, "Clearcoat": 0.06}
    for k, v in vals.items():
        if k in g.inputs: g.inputs[k].default_value = v

def skin_detail(body, mottle=0.07, scale=38.0):
    """Break up the even CG skin colour: soft blotchy variation and slightly varying roughness."""
    m = body.active_material
    g = [n for n in m.node_tree.nodes if n.type == 'GROUP'][0].node_tree
    bsdf = g.nodes["Principled BSDF"]
    src = bsdf.inputs["Base Color"].links[0].from_socket
    tc = g.nodes.get("Texture Coordinate")
    nz = g.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 4
    g.links.new(tc.outputs["UV"], nz.inputs["Vector"])
    mr = g.nodes.new("ShaderNodeMapRange"); mr.inputs[3].default_value = 1 - mottle; mr.inputs[4].default_value = 1 + mottle * 0.6
    g.links.new(nz.outputs["Fac"], mr.inputs[0])
    mx = g.nodes.new("ShaderNodeMix"); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
    cm = g.nodes.new("ShaderNodeCombineColor")
    g.links.new(mr.outputs[0], cm.inputs[0]); g.links.new(mr.outputs[0], cm.inputs[1]); g.links.new(mr.outputs[0], cm.inputs[2])
    g.links.new(src, mx.inputs[6]); g.links.new(cm.outputs[0], mx.inputs[7]); g.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
    # roughness variation
    rsrc = bsdf.inputs["Roughness"].links[0].from_socket if bsdf.inputs["Roughness"].links else None
    if rsrc:
        mm = g.nodes.new("ShaderNodeMath"); mm.operation = 'MULTIPLY_ADD'
        nz2 = g.nodes.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 90
        g.links.new(tc.outputs["UV"], nz2.inputs["Vector"])
        g.links.new(nz2.outputs["Fac"], mm.inputs[0]); mm.inputs[1].default_value = 0.18
        g.links.new(rsrc, mm.inputs[2])
        g.links.new(mm.outputs[0], bsdf.inputs["Roughness"])
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.55

def eye_color(rig, rgb):
    for o in bpy.data.objects:
        if o.parent == rig and "high-poly" in o.name and o.active_material:
            for n in o.active_material.node_tree.nodes:
                if n.type == 'GROUP':
                    for i in n.inputs:
                        if "IrisMinorColor" in i.name or "IrisMajorColor" in i.name or i.name.lower() in ("iris color", "irismajorcolor"):
                            i.default_value = (*rgb, 1)

TOPS = ("sweater", "shirt", "suit", "jacket", "polo", "t-shirt", "tank", "top", "camisole")
BOTTOMS = ("pants", "shorts", "jeans", "skirt")

def mask_layers(rig, out=0.035):
    """Hide the parts of trousers that sit under a top, so waistbands never poke through a sweater."""
    cl = cloth_objects(rig)
    tops = [c for c in cl if any(k in c.name.lower() for k in TOPS)]
    bots = [c for c in cl if any(k in c.name.lower() for k in BOTTOMS) and c not in tops]
    if not tops or not bots: return 0
    dg = bpy.context.evaluated_depsgraph_get(); trees = []
    for c in tops:
        ev = c.evaluated_get(dg); me = ev.to_mesh()
        trees.append(BVHTree.FromPolygons([c.matrix_world @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons])); ev.to_mesh_clear()
    tot = 0
    for b in bots:
        mods = [(m, m.show_viewport) for m in b.modifiers]
        for m, _ in mods: m.show_viewport = m.type == 'ARMATURE'
        dg = bpy.context.evaluated_depsgraph_get(); ev = b.evaluated_get(dg); me = ev.to_mesh()
        hide = []
        for v in me.vertices:
            p = b.matrix_world @ v.co; n = (b.matrix_world.to_3x3() @ v.normal).normalized()
            if any(t.ray_cast(p - n * 0.001, n, out)[0] is not None for t in trees): hide.append(v.index)
        ev.to_mesh_clear()
        for m, sv in mods: m.show_viewport = sv
        if len(hide) == len(b.data.vertices) or not hide: continue
        g = b.vertex_groups.get("under_top") or b.vertex_groups.new(name="under_top"); g.add(hide, 1.0, 'REPLACE')
        md = b.modifiers.new("Hide under top", 'MASK'); md.vertex_group = "under_top"; md.invert_vertex_group = True
        sub = b.modifiers.find("Subdivision")
        if sub >= 0: b.modifiers.move(b.modifiers.find(md.name), sub)
        tot += len(hide)
    return tot

def corrective_smooth(rig, factor=0.6, it=8):
    """Soften skinning bulges (puffy shoulders) on clothes after the armature deform."""
    for o in cloth_objects(rig):
        if o.modifiers.get("CorrSmooth"): continue
        m = o.modifiers.new("CorrSmooth", 'CORRECTIVE_SMOOTH'); m.factor = factor; m.iterations = it
        m.rest_source = 'ORCO'; m.smooth_type = 'LENGTH_WEIGHTED'; m.use_only_smooth = False
        arm = o.modifiers.find("Armature")
        if arm >= 0: o.modifiers.move(o.modifiers.find(m.name), arm + 1)

def tame_shoulders(rig, body, offset=0.004):
    """Pull the shoulder caps of tops back onto the body (sleeves puff up when arms hang down)."""
    for o in cloth_objects(rig):
        if not any(k in o.name.lower() for k in TOPS): continue
        names = [g.name for g in o.vertex_groups if any(k in g.name.lower() for k in ("clavicle", "upperarm"))]
        if not names: continue
        idx = {g.name: g.index for g in o.vertex_groups}
        sg = o.vertex_groups.get("shoulders") or o.vertex_groups.new(name="shoulders")
        for v in o.data.vertices:
            w = 0.0
            for ge in v.groups:
                gname = o.vertex_groups[ge.group].name
                if gname in names: w = max(w, ge.weight)
            if w > 0: sg.add([v.index], min(1.0, w * 1.3), 'REPLACE')
        m = o.modifiers.new("ShoulderWrap", 'SHRINKWRAP'); m.target = body; m.wrap_method = 'NEAREST_SURFACEPOINT'
        m.wrap_mode = 'ABOVE_SURFACE'; m.offset = offset; m.vertex_group = "shoulders"
        sub = o.modifiers.find("Subdivision")
        if sub >= 0: o.modifiers.move(o.modifiers.find(m.name), sub)

def warm_skin(body, rgb=(0.85, 0.5, 0.36), amt=0.14, bright=-0.07):
    g = [n for n in body.active_material.node_tree.nodes if n.type == 'GROUP'][0]
    if "Brightness" in g.inputs: g.inputs["Brightness"].default_value = bright
    if "colorMixIn" in g.inputs: g.inputs["colorMixIn"].default_value = (*rgb, 1); g.inputs["colorMixInStrength"].default_value = amt
