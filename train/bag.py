"""Her red leather handbag (replaces the scarf, the director Dec 22: scarf failed after 2 rounds -> red bag she forgets).
A structured top-handle bag, ~30 x 22 x 12 cm: slightly trapezoid body (top 8% narrower), rounded edges, front flap
with a small gold clasp, two rolled handles, piped seams. Real leather: deep red, fine grain bump, soft sheen,
a little wear (lighter scuffs on corners and the handle tops)."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix


def _mat_leather(name="bag_leather", col=(0.33, 0.018, 0.022)):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    gr = nt.nodes.new("ShaderNodeTexVoronoi"); gr.inputs["Scale"].default_value = 900; nt.links.new(tc.outputs["Object"], gr.inputs[0])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 30; nz.inputs["Detail"].default_value = 6; nt.links.new(tc.outputs["Object"], nz.inputs[0])
    wear = nt.nodes.new("ShaderNodeTexNoise"); wear.inputs["Scale"].default_value = 6; nt.links.new(tc.outputs["Object"], wear.inputs[0])
    wr = nt.nodes.new("ShaderNodeMapRange"); wr.inputs[1].default_value = 0.62; wr.inputs[2].default_value = 0.75
    nt.links.new(wear.outputs[0], wr.inputs[0])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
    mx.inputs[6].default_value = (*col, 1); mx.inputs[7].default_value = (col[0] * 1.6, col[1] * 2.5, col[2] * 2.5, 1)   # scuffed, lighter
    nt.links.new(wr.outputs[0], mx.inputs[0])
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = 0.012
    em = nt.nodes.new("ShaderNodeMix"); em.data_type = "RGBA"; em.blend_type = "MULTIPLY"; em.inputs[0].default_value = 1.0
    am = nt.nodes.new("ShaderNodeMapRange"); am.inputs[1].default_value = 0.4; am.inputs[2].default_value = 1.0; am.inputs[3].default_value = 0.45
    nt.links.new(ao.outputs["AO"], am.inputs[0])
    nt.links.new(mx.outputs[2], em.inputs[6]); nt.links.new(am.outputs[0], em.inputs[7])
    nt.links.new(em.outputs[2], b.inputs["Base Color"])
    rr = nt.nodes.new("ShaderNodeMapRange"); rr.inputs[3].default_value = 0.42; rr.inputs[4].default_value = 0.62
    nt.links.new(nz.outputs[0], rr.inputs[0]); nt.links.new(rr.outputs[0], b.inputs["Roughness"])
    for k, v in (("Sheen Weight", 0.0), ("Specular IOR Level", 0.45), ("Coat Weight", 0.0)):
        if k in b.inputs: b.inputs[k].default_value = v
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25; bp.inputs["Distance"].default_value = 0.0004
    nt.links.new(gr.outputs["Distance"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m


def _mat_gold():
    m = bpy.data.materials.get("bag_gold")
    if m: return m
    m = bpy.data.materials.new("bag_gold"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.8, 0.6, 0.3, 1); b.inputs["Metallic"].default_value = 1.0; b.inputs["Roughness"].default_value = 0.3
    return m


def _box(name, sx, sy, sz, taper=0.92, bevel=0.018, mat=None, puff=0.0, cuts=0):
    """Tapered box. puff>0 bulges the front/back faces (a real bag is stuffed, never a flat brick: Dec 22 review)."""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    if cuts: bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    for v in bm.verts:
        t = v.co.z + 0.5                      # 0 bottom .. 1 top
        k = 1.0 - (1.0 - taper) * t
        b = 1.0 + puff * (1.0 - (2 * v.co.x) ** 2) * math.sin(math.pi * min(1.0, t * 1.15))
        v.co = Vector((v.co.x * sx * k, v.co.y * sy * b, (v.co.z + 0.5) * sz))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    if not cuts:
        bv = ob.modifiers.new("bev", "BEVEL"); bv.width = bevel; bv.segments = 5; bv.limit_method = "NONE"
    ob.modifiers.new("sub", "SUBSURF").render_levels = 2 if cuts else 1
    for f in me.polygons: f.use_smooth = True
    if mat: me.materials.append(mat)
    return ob


def _tube(name, pts, r, mat):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = r; cu.bevel_resolution = 4
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(pts) - 1)
    for p, c in zip(sp.bezier_points, pts):
        p.co = c; p.handle_left_type = p.handle_right_type = "AUTO"
    ob = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(ob); cu.materials.append(mat)
    return ob


def make_bag(loc=(0, 0, 0), yaw=0.0, tilt=0.0, handles_down=False, seed=3, name="her_bag"):
    """Returns the root empty. Bag sits on its base at loc; local +Y is the front (flap side)."""
    random.seed(seed)
    L = _mat_leather(); G = _mat_gold()
    root = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(root)
    W, D, H = 0.30, 0.12, 0.22
    body = _box(name + "_body", W, D, H, taper=0.84, mat=L, puff=0.22, cuts=5); body.parent = root
    # flap = a shell over the top 40 % that wraps the front like real leather (a flat plate read as a lid: Dec 22)
    fl = _box(name + "_flap", W * 1.0, D * 1.06, H * 0.42, taper=0.9, mat=L, puff=0.24, cuts=5); fl.parent = root
    fl.location = (0, 0.002, H * 0.6)
    cl = _box(name + "_clasp", 0.026, 0.007, 0.016, taper=1.0, bevel=0.003, mat=G); cl.parent = root
    cl.location = (0, D / 2 * 1.06 * 1.2 + 0.003, H * 0.64)
    # PREVENTION: no piping tubes on bevelled/subdivided corners (they float off the shrunk corner)
    # two rolled handles (standing up, or flopped to the front when the bag lies)
    for k, y in enumerate((-D * 0.25, D * 0.25)):
        hz = H + (0.03 if handles_down else 0.085)
        pts = [(-0.07, y, H - 0.005), (-0.06, y + (0.04 if handles_down else 0.0), hz - 0.02), (0.0, y + (0.06 if handles_down else 0.0), hz),
               (0.06, y + (0.04 if handles_down else 0.0), hz - 0.02), (0.07, y, H - 0.005)]
        _tube(name + "_handle%d" % k, pts, 0.0055, L).parent = root
        for sx in (-1, 1):   # gold rings where handles meet the body
            r = bpy.data.objects.new(name + "_ring%d%d" % (k, sx > 0), None); r.parent = root
    root.location = loc; root.rotation_euler = (tilt, 0, yaw)
    return root
