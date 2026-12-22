"""Procedural roses and leaves: real petal geometry (cupped, spiralled, outer petals open and curled), not spheres."""
import math, random, bmesh, bpy
from mathutils import Vector, Matrix


def _petal(bm, M, w, h, cup, curl, nu=6, nv=6):
    vs = []
    for j in range(nv + 1):
        v = j / nv
        row = []
        for i in range(nu + 1):
            u = i / nu * 2 - 1
            wid = w * math.sin(math.pi * (0.15 + 0.85 * v)) * (0.55 + 0.45 * v)   # narrow at the base, round at the top
            x = u * wid
            y = -cup * (1 - u * u) * (0.3 + 0.7 * v) + curl * v ** 3              # cupped across, lip curls outward at the top
            z = h * v
            row.append(bm.verts.new(M @ Vector((x, y, z))))
        vs.append(row)
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))


def rose(name, center, r, mat, n=17, openness=0.6, seed=0, up=Vector((0, 0, 1))):
    rnd = random.Random(seed)
    bm = bmesh.new()
    for k in range(n):
        t = k / (n - 1)                                  # 0 = tight centre, 1 = outermost
        ang = k * math.radians(137.5) + rnd.uniform(-0.15, 0.15)
        ring = r * (0.08 + 0.55 * t ** 0.8)
        tilt = math.radians(8 + 70 * openness * t ** 1.4 + rnd.uniform(-6, 6))
        w = r * (0.32 + 0.5 * t); h = r * (0.55 + 0.45 * t)
        M = (Matrix.Translation(Vector((math.cos(ang) * ring, math.sin(ang) * ring, -r * 0.25 * t)))
             @ Matrix.Rotation(ang - math.pi / 2, 4, "Z") @ Matrix.Rotation(-tilt, 4, "X"))
        _petal(bm, M, w, h, cup=r * 0.18 * (1 - 0.5 * t), curl=r * 0.12 * t)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    ob.modifiers.new("t", "SOLIDIFY").thickness = r * 0.025
    s = ob.modifiers.new("s", "SUBSURF"); s.levels = 1; s.render_levels = 2
    ob.location = center
    ob.rotation_euler = up.to_track_quat("Z", "Y").to_euler()
    return ob


def leaf(name, at, size, mat, rot, seed=0):
    bm = bmesh.new()
    rows = []
    for j in range(7):
        v = j / 6; wid = size * 0.38 * math.sin(math.pi * v) ** 0.8
        row = [bm.verts.new((u * wid, (1 - u * u) * size * 0.06 - v * v * size * 0.08, v * size)) for u in (-1, -0.5, 0, 0.5, 1)]
        rows.append(row)
    for j in range(6):
        for i in range(4):
            if j == 0 and False: pass
            bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    ob.data.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    ob.modifiers.new("t", "SOLIDIFY").thickness = size * 0.02
    ob.location = at; ob.rotation_euler = rot
    return ob
