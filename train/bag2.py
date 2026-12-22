"""Her small red saddle crossbody bag (the director Dec 22: small, detailed, thin strap; recurring motif).
Reference: a real saddle crossbody (Portland Leather 'Monaco', small): half-round body ~22 x 16 x 7 cm, a half-round
front flap with edge stitching and dark edge paint, a brass D-ring at the flap tip, a belt strap that wraps under the
body with a brass buckle at the front, side D-rings with swivel clips, a thin 1 cm strap (~110 cm).
make_crossbody(loc, yaw, mode): mode 'seat' (lying beside her, strap in a loose loop), 'hang' (hung from a hook point,
strap in a V up to it), 'flat' (strap coiled on a surface)."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix
from bag import _mat_leather, _mat_gold

W, H, D = 0.22, 0.16, 0.07     # width, height (flat top to round bottom), depth


def _profile(w, h, n=32, side=0.78, rc=0.022):
    """Saddle outline in XZ: flat top at z=h with rounded corners (radius rc), a half-ellipse that starts high
    (side = fraction of the height that is curved) so the bag reads round like the reference, not a box."""
    zs = h * side
    top = []
    for sx in (-1, 1):
        cx = sx * (w / 2 - rc); cz = h - rc
        rng = range(0, 7) if sx < 0 else range(0, 7)
        for i in rng:
            a = math.pi / 2 + (math.pi / 2) * (i / 6) if sx < 0 else (math.pi / 2) * (1 - i / 6)
            top.append((cx + rc * math.cos(a), cz + rc * math.sin(a)))
    left, right = top[:7][::-1], top[7:][::-1]
    left = [p for p in reversed(left)]
    out = [p for p in left[::-1]] if False else []
    # order: left side bottom-of-corner -> over the top -> right corner -> down the arc back to the left
    lc = [(-(w / 2 - rc) + rc * math.cos(math.pi - (math.pi / 2) * (i / 6)), h - rc + rc * math.sin(math.pi - (math.pi / 2) * (i / 6))) for i in range(7)]
    rcn = [((w / 2 - rc) + rc * math.cos(math.pi / 2 - (math.pi / 2) * (i / 6)), h - rc + rc * math.sin(math.pi / 2 - (math.pi / 2) * (i / 6))) for i in range(7)]
    arc = [(w / 2 * math.cos(math.pi * i / n), zs - zs * math.sin(math.pi * i / n)) for i in range(n + 1)]
    return lc + rcn + arc


def _slab(name, outline, depth, mat, bulge=0.0, bevel=0.004):
    bm = bmesh.new()
    vs = [bm.verts.new((x, 0, z)) for x, z in outline]
    f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f])
    for v in [e for e in r["geom"] if isinstance(e, bmesh.types.BMVert)]: v.co.y += depth
    bmesh.ops.translate(bm, verts=bm.verts[:], vec=(0, -depth / 2, 0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    bv = ob.modifiers.new("bev", "BEVEL"); bv.width = bevel; bv.segments = 4; bv.limit_method = "ANGLE"
    if bulge:
        rm = ob.modifiers.new("rm", "REMESH"); rm.mode = "SMOOTH"; rm.octree_depth = 6; rm.use_smooth_shade = True
        ob.modifiers.remove(rm)
    for p in me.polygons: p.use_smooth = True
    me.materials.append(mat)
    return ob


def _ribbon(name, pts, width, mat, thick=0.0012, cyclic=False):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.extrude = width / 2; cu.bevel_depth = thick; cu.bevel_resolution = 2
    cu.twist_mode = "MINIMUM"
    sp = cu.splines.new("NURBS"); sp.points.add(len(pts) - 1); sp.use_endpoint_u = True; sp.order_u = 3; sp.use_cyclic_u = cyclic
    for p, c in zip(sp.points, pts): p.co = (*c, 1)
    ob = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(ob); cu.materials.append(mat)
    return ob


def _ring(name, loc, r, t, rot, mat, d_shape=False):
    bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=t, major_segments=24, minor_segments=8, location=loc, rotation=rot)
    ob = bpy.context.object; ob.name = name; ob.data.materials.append(mat)
    if d_shape:
        for v in ob.data.vertices:
            if v.co.y > 0: v.co.y *= 0.25          # flatten one side: a D, not an O
    for p in ob.data.polygons: p.use_smooth = True
    return ob


def _stitches(name, path, mat, step=0.0045, size=0.0022):
    """Small raised thread dashes along a polyline (saddle stitch every ~4.5 mm)."""
    bm = bmesh.new(); acc = 0.0
    for a, b in zip(path[:-1], path[1:]):
        a = Vector(a); b = Vector(b); L = (b - a).length
        if L < 1e-6: continue
        dvec = (b - a) / L; t = -acc
        while t + step <= L:
            c = a + dvec * (t + step * 0.5)
            q = dvec.to_track_quat("X", "Z").to_matrix().to_4x4()
            m = Matrix.Translation(c) @ q
            r = bmesh.ops.create_cube(bm, size=1.0, matrix=m @ Matrix.Diagonal((size, 0.0011, 0.0008, 1)))
            t += step
        acc = L - t
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); me.materials.append(mat)
    return ob


def _thread_mat():
    m = bpy.data.materials.get("bag_thread")
    if m: return m
    m = bpy.data.materials.new("bag_thread"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.55, 0.42, 0.33, 1); b.inputs["Roughness"].default_value = 0.8
    return m


def _edge_mat():
    m = bpy.data.materials.get("bag_edge")
    if m: return m
    m = bpy.data.materials.new("bag_edge"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.09, 0.01, 0.012, 1); b.inputs["Roughness"].default_value = 0.45
    return m


def make_crossbody(loc=(0, 0, 0), yaw=0.0, mode="seat", lie=False, hook=None, seed=5, name="her_bag"):
    """Bag stands on its round bottom edge... in 'seat' mode it lies on its back (flap up) like a dropped bag."""
    random.seed(seed)
    L = _mat_leather(); G = _mat_gold(); T = _thread_mat(); E = _edge_mat()
    root = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(root)
    pr = _profile(W, H)
    body = _slab(name + "_body", pr, D, L, bevel=0.012); body.parent = root
    # soft, slightly puffed: subdivide + displace front/back outward in the middle
    sub = body.modifiers.new("sub", "SUBSURF"); sub.levels = 2; sub.render_levels = 2
    # flap: same outline, a little larger, 3 mm thick, on the front face, covering from the top to ~92 % down
    fo = [(x * 1.03, H - (H - z) * 0.97) for x, z in pr]
    flap = _slab(name + "_flap", fo, 0.003, L, bevel=0.0012); flap.parent = root
    flap.location = (0, -D / 2 - 0.0028, 0.002)
    flap.modifiers.new("sub", "SUBSURF").render_levels = 1
    # dark edge paint: a thin ribbon along the flap's curved edge
    curve = [(x * 1.03, -D / 2 - 0.0045, H - (H - z) * 0.97 + 0.002) for x, z in pr[14:]]
    _ribbon(name + "_flapedge", curve, 0.0032, E, thick=0.0009).parent = root
    # stitching 5 mm inside the flap edge
    st = [(x * 0.97, -D / 2 - 0.0046, H - (H - z) * 0.91 + 0.004) for x, z in pr[14:]]
    _stitches(name + "_stitch", st, T).parent = root
    # brass D-ring at the flap tip (where the buckle strap passes)
    _ring(name + "_dring", (0, -D / 2 - 0.007, 0.012), 0.011, 0.0018, (math.radians(90), 0, 0), G, d_shape=True).parent = root
    # belt strap under the body: front tab with a buckle, wrapping round the bottom
    belt = [(-W * 0.36, -D / 2 - 0.005, 0.035), (-W * 0.18, -D / 2 - 0.006, 0.006), (0.0, -D / 2 - 0.006, -0.002),
            (W * 0.18, -D / 2 - 0.006, 0.006), (W * 0.36, -D / 2 - 0.005, 0.035)]
    _ribbon(name + "_belt", belt, 0.016, L, thick=0.0016).parent = root
    bk = bpy.data.objects.new(name + "_buckle", bpy.data.meshes.new(name + "_buckle")); bpy.context.collection.objects.link(bk)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0); bm.to_mesh(bk.data); bm.free()
    bk.scale = (0.022, 0.003, 0.018); bk.location = (W * 0.2, -D / 2 - 0.009, 0.012); bk.rotation_euler.y = math.radians(-12)
    bk.modifiers.new("wf", "WIREFRAME").thickness = 0.12; bk.data.materials.append(G); bk.parent = root
    # side D-rings + swivel clips at the top corners
    anchors = []
    for sx in (-1, 1):
        p = Vector((sx * (W / 2 + 0.004), 0.0, H - 0.012))
        _ring(name + "_sring%d" % (sx > 0), tuple(p), 0.01, 0.0017, (0, math.radians(90), 0), G, d_shape=True).parent = root
        cl = _ring(name + "_clip%d" % (sx > 0), tuple(p + Vector((sx * 0.006, 0, 0.012))), 0.006, 0.0017, (0, math.radians(90), 0), G)
        cl.scale = (1, 1, 1.7); cl.parent = root
        anchors.append(p + Vector((sx * 0.006, 0, 0.018)))
        _ribbon(name + "_tab%d" % (sx > 0), [tuple(p + Vector((0, 0, -0.03))), tuple(p + Vector((0, 0, -0.012))), tuple(p + Vector((0, 0, 0.0)))], 0.012, L).parent = root
    # the long strap (local coords; root transform applied after)
    a, b = anchors
    if mode == "hang":
        hk = Vector((0, 0.01, H + 0.32))
        pts = [tuple(a), tuple(a + Vector((-0.005, 0.004, 0.1))), tuple(hk + Vector((-0.012, 0, -0.01))), tuple(hk + Vector((0, 0, 0.006))),
               tuple(hk + Vector((0.012, 0, -0.01))), tuple(b + Vector((0.005, 0.004, 0.1))), tuple(b)]
        s = _ribbon(name + "_strap", pts, 0.011, L, thick=0.0014); s.parent = root
    else:
        s = None
    # lying on a seat: rotate so the back face is down (flap up), bottom toward the viewer side
    root.location = loc
    if mode == "lean":
        # set down upright on its round bottom, leaning back against the seat back, strap spilling onto the seat beside it
        root.rotation_euler = (-float(__import__("os").environ.get("BAGTILT", "0.26")), 0, yaw)
        root.location = Vector(loc) + Vector((0, 0, 0.004))
        bpy.context.view_layer.update()
        R = Matrix.Rotation(yaw, 3, "Z"); zc = Vector(loc).z + 0.005
        wa = root.matrix_world @ anchors[0]; wb = root.matrix_world @ anchors[1]
        def P(x, y): return Vector((Vector(loc).x, Vector(loc).y, zc)) + R @ Vector((x, y, 0))
        # local frame on the seat: -y = toward the aisle (the flap side), +x = the bag's right
        pts = [tuple(wa), tuple(wa + Vector((0, 0, -0.06)) + R @ Vector((-0.03, -0.01, 0))), tuple(P(-W * 0.75, -0.02)), tuple(P(-W * 1.05, -0.09)),
               tuple(P(-W * 0.8, -0.16)), tuple(P(-W * 0.3, -0.13)), tuple(P(W * 0.25, -0.12)), tuple(P(W * 0.68, -0.06)),
               tuple(wb + Vector((0, 0, -0.07)) + R @ Vector((0.03, -0.01, 0))), tuple(wb)]
        cu = bpy.data.curves.new(name + "_strap", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.004; cu.bevel_resolution = 3
        sp = cu.splines.new("NURBS"); sp.points.add(len(pts) - 1); sp.use_endpoint_u = True; sp.order_u = 3
        for p_, c_ in zip(sp.points, pts): p_.co = (*c_, 1)
        so = bpy.data.objects.new(name + "_strap", cu); bpy.context.collection.objects.link(so); cu.materials.append(L)
        return root
    if mode == "hang":
        root.rotation_euler = (0, 0, yaw)
        if hook is not None:     # place so the strap top meets the hook point
            off = Matrix.Rotation(yaw, 4, "Z") @ Vector((0, 0.01, H + 0.326))
            root.location = Vector(hook) - off
    else:
        root.rotation_euler = (math.radians(-90), 0, yaw)   # on its back, flap up, like a bag set down on a seat
        root.location = Vector(loc) + Vector((0, 0, D / 2 + 0.001))
        bpy.context.view_layer.update()
        # strap: a rolled 8 mm leather cord lying on the seat in a loose irregular loop to the bag's left,
        # both ends rising to the side clips (world coords so it lies ON the surface, never under it)
        R = Matrix.Rotation(yaw, 3, "Z"); z0 = Vector(loc).z + 0.004
        wa = root.matrix_world @ anchors[0]; wb = root.matrix_world @ anchors[1]
        def P(x, y): return Vector(loc) + R @ Vector((x, y, 0)) + Vector((0, 0, z0 - Vector(loc).z))
        # bag frame on the seat: +y runs from the round bottom (y~0) to the flat top (y~H); the clips sit at the top corners
        pts = [tuple(wa), tuple(P(-W * 0.72, H * 1.02)), tuple(P(-W * 1.25, H * 0.85)), tuple(P(-W * 1.55, H * 0.25)), tuple(P(-W * 1.35, -0.05)),
               tuple(P(-W * 0.95, -0.03)), tuple(P(-W * 0.85, H * 0.5)), tuple(P(-W * 0.6, H * 1.22)), tuple(P(0.0, H * 1.3)),
               tuple(P(W * 0.45, H * 1.2)), tuple(P(W * 0.6, H * 1.05)), tuple(wb)]
        cu = bpy.data.curves.new(name + "_strap", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.004; cu.bevel_resolution = 3
        sp = cu.splines.new("NURBS"); sp.points.add(len(pts) - 1); sp.use_endpoint_u = True; sp.order_u = 3
        for p_, c_ in zip(sp.points, pts): p_.co = (*c_, 1)
        so = bpy.data.objects.new(name + "_strap", cu); bpy.context.collection.objects.link(so); cu.materials.append(L)
        so["bag_root"] = root.name
    return root


def beside(rig, side=1.0, gap=0.42, mode="lean", name="her_bag_side"):
    """Put the bag on the seat/bench next to a seated rig (raycast down to find the surface)."""
    bpy.context.view_layer.update()
    R = rig.matrix_world.to_3x3().normalized()
    pel = rig.matrix_world @ rig.pose.bones["pelvis"].head
    sd = (R @ Vector((1, 0, 0))).normalized(); fw = (R @ Vector((0, -1, 0))).normalized()
    p = pel + sd * (side * gap) + fw * (-0.04)
    dg = bpy.context.evaluated_depsgraph_get()
    # 10c: the ray hit his shoulder / the bench back and the bag sat up behind his head. Accept only a roughly flat,
    # upward-facing hit below her hip that is not part of a person; otherwise keep casting downward
    o = p + Vector((0, 0, 0.6)); hit = False
    for _i in range(8):
        hit, hp, hn, _, ho, _ = bpy.context.scene.ray_cast(dg, o, Vector((0, 0, -1)))
        if not hit: break
        _person = ho.parent is not None and ho.parent.type == "ARMATURE"
        if hp.z < pel.z + 0.02 and hn.z > 0.7 and not _person: break
        o = hp - Vector((0, 0, 0.005)); hit = False
    z = (hp.z if hit else pel.z - 0.1) + 0.002
    yaw = math.atan2(fw.y, fw.x) + math.pi / 2 + math.radians(-12)   # front (-y local) toward where she faces
    print("BAG beside", round(z, 3), ho.name if hit else None)
    return make_crossbody((p.x, p.y, z), yaw, mode=mode, name=name)
