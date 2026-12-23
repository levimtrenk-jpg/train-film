"""Still 7: the wedding. Garden ceremony at golden hour (real garden sky, Poly Haven HDRI, visible): a flower arch,
lanterns, string lights, white chairs with a few guests; they face each other under the arch holding hands.
Her bouquet: deep red roses, the same red as the scarf (subconscious echo). No religious markers."""
import os, math, random
from dreamlib import *  # noqa
import bmesh
random.seed(11)
world(hdri=os.environ.get("HDRI", "garden_nook"), hdri_strength=float(os.environ.get("HS", "0.55")), hdri_visible=True,
      rot=math.radians(float(os.environ.get("HROT", "0"))))
# SUNSET (the director: garden ceremony at sunset; the daylight garden HDRI read as midday): grade the sky warm with a
# vertical ramp (deep orange low, soft peach-lilac high) multiplied over the HDRI, so the sky itself reads as sunset
if os.environ.get("SUNSET", "1") == "1":
    _wn = bpy.context.scene.world.node_tree; _bg = [n for n in _wn.nodes if n.type == "BACKGROUND"][0]
    _src = _bg.inputs["Color"].links[0].from_socket if _bg.inputs["Color"].is_linked else None
    if _src:
        _tc = _wn.nodes.new("ShaderNodeTexCoord"); _sep = _wn.nodes.new("ShaderNodeSeparateXYZ"); _wn.links.new(_tc.outputs["Generated"], _sep.inputs[0])
        _rp = _wn.nodes.new("ShaderNodeValToRGB"); _wn.links.new(_sep.outputs["Z"], _rp.inputs[0])
        _rp.color_ramp.elements[0].position = 0.45; _rp.color_ramp.elements[0].color = (1.0, 0.5, 0.22, 1)
        _rp.color_ramp.elements[1].position = 0.8; _rp.color_ramp.elements[1].color = (0.85, 0.62, 0.62, 1)
        _mx = _wn.nodes.new("ShaderNodeMix"); _mx.data_type = "RGBA"; _mx.blend_type = "MULTIPLY"; _mx.inputs[0].default_value = 1.0
        _wn.links.new(_src, _mx.inputs[6]); _wn.links.new(_rp.outputs[0], _mx.inputs[7]); _wn.links.new(_mx.outputs[2], _bg.inputs["Color"])
        _bg.inputs["Strength"].default_value *= 0.8
M_G = pbr("lawn", os.environ.get("GTEX", "aerial_grass_rock"), size=2.5, bump=0.6, tint=(0.8, 0.9, 0.7))
box("ground", -30, 30, -30, 30, -0.05, 0.0, M_G)
# the lawn fades into the HDRI's own lawn between 6 and 11 m from the arch, so there is no edge and no tiled texture
# to the horizon (a 14 m box showed a step; an 80 m box tiled like wallpaper)
_gt = M_G.node_tree; _out = _gt.nodes["Material Output"]; _sh = _out.inputs[0].links[0].from_socket
_tc = _gt.nodes.new("ShaderNodeTexCoord"); _ln = _gt.nodes.new("ShaderNodeVectorMath"); _ln.operation = "LENGTH"
_gt.links.new(_tc.outputs["Object"], _ln.inputs[0])
_mr = _gt.nodes.new("ShaderNodeMapRange"); _mr.inputs[1].default_value = 6.0; _mr.inputs[2].default_value = 11.0
_gt.links.new(_ln.outputs["Value"], _mr.inputs[0])
_tr = _gt.nodes.new("ShaderNodeBsdfTransparent"); _mx = _gt.nodes.new("ShaderNodeMixShader")
_gt.links.new(_mr.outputs[0], _mx.inputs[0]); _gt.links.new(_sh, _mx.inputs[1]); _gt.links.new(_tr.outputs[0], _mx.inputs[2]); _gt.links.new(_mx.outputs[0], _out.inputs[0])

# ---------- the arch: two wooden posts and a curved top, covered with white flowers and leaves ----------
M_WOOD = flat("arch_wood", (0.42, 0.3, 0.2), rough=0.7, bump=0.3, bscale=80)
M_PET = flat("petal_white", (0.85, 0.82, 0.78), rough=0.5, trans=0.2)
M_LEAF = flat("leaf_green", (0.05, 0.12, 0.035), rough=0.5, trans=0.15)
M_BLUSH = flat("petal_blush", (0.86, 0.68, 0.64), rough=0.5, trans=0.2)
import roses
AW, AH = 1.7, 2.4
pts = [(-AW / 2, 0.6, 0.0), (-AW / 2, 0.6, AH - 0.3)] + [(-AW / 2 * math.cos(a), 0.6, AH - 0.3 + 0.45 * math.sin(a)) for a in [math.pi * k / 12 for k in range(1, 12)]] + [(AW / 2, 0.6, AH - 0.3), (AW / 2, 0.6, 0.0)]
tube("arch", pts, 0.045, M_WOOD, res=8)
for i in range(int(os.environ.get("AFLOW", "520"))):
    k = random.randint(1, len(pts) - 2); a, b = Vector(pts[k]), Vector(pts[k + 1]); p = a.lerp(b, random.random())
    if p.z < 0.4 and random.random() < 0.6: continue   # flowers all the way down the posts, sparser at the foot
    p = p + Vector((random.uniform(-0.08, 0.08), random.uniform(-0.08, 0.08), random.uniform(-0.06, 0.06)))
    if i % 2 == 0:
        roses.rose("aflow%d" % i, p, random.uniform(0.028, 0.045), M_PET if random.random() < 0.75 else M_BLUSH, n=15, openness=random.uniform(0.5, 0.9), seed=i,
                   up=Vector((random.uniform(-0.3, 0.3), -1.0, random.uniform(-0.2, 0.5))).normalized())
    for q in range(2):
        roses.leaf("aleaf%d_%d" % (i, q), p + Vector((random.uniform(-0.06, 0.06), random.uniform(-0.03, 0.03), random.uniform(-0.06, 0.06))), random.uniform(0.05, 0.08), M_LEAF,
                   (random.uniform(0, 6.3), random.uniform(0, 6.3), random.uniform(0, 6.3)))
M_TULLE = flat("tulle", (0.95, 0.94, 0.92), rough=0.6, trans=0.55)
for _n in M_TULLE.node_tree.nodes:
    if _n.type == "BSDF_PRINCIPLED": set_in(_n, "Alpha", 0.45)   # sheer: the garden shows through
def drape(name, top_a, top_b, sag, drop, width=0.45, nu=40, nv=18):
    """A sheer fabric panel hung from two points: catenary sag across, vertical drop with soft gathered folds."""
    import bmesh as _bm
    bm = _bm.new(); rows = []
    A = Vector(top_a); B = Vector(top_b)
    for j in range(nv + 1):
        v = j / nv; row = []
        for i in range(nu + 1):
            u = i / nu; p = A.lerp(B, u)
            p.z -= sag * math.sin(math.pi * u) + drop * v
            p.y += 0.035 * math.sin(u * 2 * math.pi * 7 + v * 1.3) * (0.4 + v)     # gathered vertical folds, wider lower down
            p.x += 0.01 * math.sin(v * 9 + u * 5)
            row.append(bm.verts.new(p))
        rows.append(row)
    for j in range(nv):
        for i in range(nu): bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    me.materials.append(M_TULLE)
    for f in me.polygons: f.use_smooth = True
    ob.modifiers.new("s", "SUBSURF").render_levels = 2
    return ob
# a sheer swag across the top, and a panel falling down each post, tied back halfway with a ribbon of flowers
drape("tulle_top", (-AW / 2 - 0.05, 0.55, AH + 0.12), (AW / 2 + 0.05, 0.55, AH + 0.12), 0.28, 0.08, nv=4)
for _sx in (-1, 1):
    drape("tulle_side%d" % _sx, (_sx * AW / 2 - 0.08, 0.57, AH + 0.05), (_sx * AW / 2 + 0.08, 0.57, AH + 0.05), 0.0, AH - 0.05)
# white rose petals scattered on the aisle toward the arch (uneven, some clumped)
M_PETAL = flat("petal_floor", (0.9, 0.86, 0.84), rough=0.55, trans=0.2)
for _i in range(260):
    _y = random.uniform(-5.0, 0.3); _x = random.gauss(0, 0.28)
    box("ptl%d" % _i, _x - 0.012, _x + 0.012, _y - 0.009, _y + 0.009, 0.001, 0.0025, M_PETAL).rotation_euler.z = random.uniform(0, 6.3)
# lanterns along the aisle, a string of warm bulbs above the chairs
lan = []
for x in (-1.0, 1.0):
    for yy in (-1.0, -2.4):
        o = import_gltf("wooden_lantern_01")
        if o: o.location = (x, yy, 0.0)
        light("POINT", "lan%.0f%.0f" % (x, yy), (x, yy, 0.25), 3, (1.0, 0.65, 0.35), size=0.05)
M_BULB = flat("bulb", (1, 0.8, 0.5), rough=0.3)
M_BE = new_mat("bulb_e")[0]
_n = M_BE.node_tree; _e = _n.nodes.new("ShaderNodeEmission"); _e.inputs[0].default_value = (1, 0.7, 0.4, 1); _e.inputs[1].default_value = 12
_n.links.new(_e.outputs[0], _n.nodes["Material Output"].inputs[0])
for side in (-1, 1):
    pts2 = [(side * 2.0, -3.5, 2.6), (side * 1.6, -1.5, 2.25), (side * 1.0, 0.4, 2.55)]
    tube("wire%d" % side, pts2, 0.004, flat("wire", (0.02, 0.02, 0.02), rough=0.5), res=10, fillet=0.8)
    for j in range(14):
        t = j / 13; p = Vector(pts2[0]).lerp(Vector(pts2[2]), t) + Vector((0, 0, -0.32 * (1 - (2 * t - 1) ** 2)))
        sphere("bulb%d_%d" % (side, j), 0.025, tuple(p), mat=M_BE, sub=2)
# white chairs, two rows each side, a few guests seated with their backs to us
chairs = []
for x in (-1.85, -1.1, 1.1, 1.85):   # 0.75 m apart: seated guests at 0.5 m sat inside each other (precheck)
    for yy in (-2.0, -2.8, -3.6, -4.4)[:int(os.environ.get("WROWS", "2"))]:   # r17 (his words 09:48: a real wedding, not the same plain setup): 4 rows down the aisle
        c = import_gltf("dining_chair_02")
        if c:
            c.location = (x, yy, 0.0); c.rotation_euler = (0, 0, math.radians(180)); chairs.append((x, yy))
            for o in c.children_recursive:
                if o.type == "MESH":
                    for m in o.data.materials: recolor(o, (0.85, 0.83, 0.78)); break

# guests seated in the front rows, backs to us, facing the arch (out of focus at f/2.4)
if os.environ.get("GUESTS", "1") == "1":
    _gl = [("woman", -1.85, -2.0, (0.55, 0.42, 0.36)), ("man", -1.1, -2.0, (0.2, 0.22, 0.26)), ("man", 1.1, -2.0, (0.3, 0.28, 0.25)),
           ("woman", 1.85, -2.0, (0.62, 0.6, 0.66)), ("woman", -1.1, -2.8, (0.4, 0.3, 0.42)), ("man", 1.85, -2.8, (0.24, 0.26, 0.3)),
           ("man", -1.85, -2.8, (0.28, 0.34, 0.5)), ("woman", 1.1, -2.8, (0.75, 0.45, 0.45)), ("woman", -1.85, -3.6, (0.5, 0.6, 0.45)),
           ("man", 1.1, -3.6, (0.35, 0.3, 0.28)), ("man", -1.1, -3.6, (0.22, 0.22, 0.24)), ("woman", 1.85, -3.6, (0.82, 0.7, 0.5))]
    for _k, (_w, _x, _y, _tt) in enumerate(_gl[:int(os.environ.get("GUESTN", "4"))]):
        try:
            _g = people.person(_w, loc=(_x, _y + 0.05, 0.0), yaw=math.pi, pose="sit", suffix="gst%d" % _k, val=0.3 + 0.05 * _k, tint=(0.95, 0.9, 0.86))
            if os.environ.get("GVARY", "0") == "1":   # r18 (local only: libvariant is private anim-engine code, never pushed to the public repo): library face variety (race targets) so the 12 guests are 12 different people
                import sys as _s; _s.path.insert(0, "/home/claude/train_private"); import libvariant
                _gr = bpy.data.objects.get("gst%d" % _k)
                if _gr: libvariant.vary(_gr, _k)
            if _g is None: continue
            bpy.context.view_layer.update()
            _g.location.z += 0.5 - (_g.matrix_world @ _g.pose.bones["pelvis"].head).z
            for _o in _g.children_recursive:   # out-of-focus background people: no subdivision (6 full-detail humans ran the runner out of memory)
                for _md in list(getattr(_o, "modifiers", [])):
                    if _md.type in ("SUBSURF", "MULTIRES"): _o.modifiers.remove(_md)
                    elif _md.type == "PARTICLE_SYSTEM": _md.particle_system.settings.count = min(_md.particle_system.settings.count, 4000)
            if os.environ.get("GHAIRHIDE") == "1":   # anime pass draws guest hair as nothing anyway; their strands are what ran the runner out of memory
                for _o in _g.children_recursive:
                    if _o.type == "CURVES": _o.hide_render = True
            for _o in _g.children_recursive:   # 200k-strand curve hair x guests ran the 15 GB machine out of memory (12:01):
                if _o.type == "CURVES":         # thin them to 8 % (they are soft, out of focus, seen from behind)
                    try:
                        _n = len(_o.data.curves); _keep = max(2000, _n // 12)
                        _o.data.remove_curves(indices=list(range(_keep, _n)))
                    except Exception as _e2: _o.hide_render = True; print("GUESTHAIR", _e2)
            for _o in _g.children_recursive:
                if _o.type == "MESH" and not _o.name.endswith(".body") and not any(k in _o.name.lower() for k in ("hair", "eye", "brow", "lash", "teeth", "tongue")):
                    recolor(_o, _tt)
        except Exception as _e: print("GUESTSKIP", _e)
# ---------- the couple under the arch ----------
him, her = couple((-0.27, 0.45, 0.0), math.radians(float(os.environ.get("HIMROT", "90"))), (0.27, 0.45, 0.0), math.radians(float(os.environ.get("HERROT", "90"))))
for rig in (him, her):
    fz = min((rig.matrix_world @ rig.pose.bones[b].tail).z for b in ("foot_l", "foot_r"))
    rig.location.z += 0.02 - fz
bpy.context.view_layer.update()
# wedding clothes: her ivory knit top + a long ivory satin skirt; his suit charcoal
for o in her.children_recursive:
    if "sweater" in o.name or "pants" in o.name:
        # the dress bodice (and the trousers under the gown, same flat satin so nothing dark can show through): flat ivory satin, not a knitted jumper
        for m in o.data.materials:
            if not m or not m.use_nodes: continue
            _b = [n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"]
            if not _b: continue
            _b = _b[0]
            for l in list(_b.inputs["Base Color"].links): m.node_tree.links.remove(l)
            _b.inputs["Base Color"].default_value = (0.88, 0.85, 0.79, 1); _b.inputs["Roughness"].default_value = 0.42
            if "Sheen Weight" in _b.inputs: _b.inputs["Sheen Weight"].default_value = 0.4
            if "Normal" in _b.inputs:
                for l in list(_b.inputs["Normal"].links): m.node_tree.links.remove(l)
    if "shoes" in o.name: o.hide_render = True   # under the long skirt; the trousers stay (flat satin above), hiding them opened a dark hole
for o in him.children_recursive:
    if "casualsuit" in o.name: recolor(o, (0.035, 0.035, 0.04))
    if "shoe" in o.name: recolor(o, (0.02, 0.018, 0.017))
pel = bw(her, "pelvis"); wz = pel.z + float(os.environ.get("SKZ", "0.03"))   # skirt waist sits under the sweater hem (no visible rim)
bm = bmesh.new(); NR, NA = 24, 72; ring = []
for i in range(NR + 1):
    t = i / NR; z = wz * (1 - t) + 0.005 * t; r = 0.15 + 0.36 * t ** 1.4
    row = []
    for j in range(NA):
        a = 2 * math.pi * j / NA
        rr = r * (1 + 0.06 * t * math.sin(a * 9 + t * 2) + 0.03 * t * math.sin(a * 23))
        row.append(bm.verts.new((pel.x + rr * math.cos(a), pel.y + rr * math.sin(a) * 0.9, z)))
    ring.append(row)
for i in range(NR):
    for j in range(NA):
        bm.faces.new((ring[i][j], ring[i][(j + 1) % NA], ring[i + 1][(j + 1) % NA], ring[i + 1][j]))
M_SAT = flat("satin", (0.82, 0.79, 0.72), rough=0.32, spec=0.5)
set_in(M_SAT.node_tree.nodes["Principled BSDF"], "Sheen Weight", 0.6)
bm.verts.index_update()
_top = [(v.index, 1.0) for v in ring[0]] + [(v.index, 0.6) for v in ring[1]] + [(v.index, 0.25) for v in ring[2]]
sk = mesh_ob("skirt", bm, M_SAT, smooth=True)
# the skirt's waist is fitted onto the bodice: no gap into the dark, no rim standing off the body
_bod = [o for o in her.children_recursive if "sweater" in o.name]
if _bod:
    _vg = sk.vertex_groups.new(name="top")
    for _i, _w in _top: _vg.add([_i], _w, "REPLACE")
    _sw = sk.modifiers.new("fit_waist", "SHRINKWRAP"); _sw.target = _bod[0]; _sw.wrap_method = "NEAREST_SURFACEPOINT"
    _sw.wrap_mode = "OUTSIDE_SURFACE"; _sw.offset = 0.003; _sw.vertex_group = "top"
sk.modifiers.new("t", "SOLIDIFY").thickness = 0.004
sk.modifiers.new("s", "SUBSURF").render_levels = 2
# holding hands between them, low; bouquet in her free hand
midh = (bw(him, "spine_01") + bw(her, "spine_01")) / 2 + Vector((0, -0.05, 0.05))
arm_to(him, "r", bw(him, "thigh_r") + (him.matrix_world.to_3x3() @ Vector((-0.06, -0.04, -0.12))), bw(him, "spine_02") + (him.matrix_world.to_3x3() @ Vector((-0.4, 0.3, -0.4))))   # free arm relaxed at his side
arm_to(him, "l", midh + Vector((-0.03, 0, 0)), bw(him, "spine_02") + Vector((0, -0.5, -0.5)))
arm_to(her, "r", midh + Vector((0.03, 0, 0)), bw(her, "spine_02") + Vector((0, -0.5, -0.5)))
_HR = her.matrix_world.to_3x3().normalized()
bq = bw(her, "spine_01") + _HR @ Vector((0.05, -0.22, 0.13))   # held up at her waist in front of her (low at the hip read wrong), elbow bent
arm_to(her, "l", bq + _HR @ Vector((0, 0.03, -0.05)), bw(her, "spine_02") + _HR @ Vector((0.45, 0.2, -0.45)))
bpy.context.view_layer.update()
_pb = her.pose.bones; _hm = her.matrix_world
bq = (_hm @ _pb["hand_l"].head + _hm @ _pb["middle_01_l"].head) / 2 + Vector((0, 0, 0.05))   # r18: the palm centre, not the wrist bone (07d showed it floating beside her)
print("BQ", bq, _hm @ _pb["hand_l"].head)
try: people.hand_shape(her, "l", 0.62)   # fingers closed round the stems
except Exception as _e: print("GRIPSKIP", _e)
M_ROSE = flat("rose_red", (0.36, 0.012, 0.02), rough=0.5, trans=0.1, bump=0.5, bscale=300)
# a dome of deep red roses: each one real petals, facing out from the dome centre
for i in range(21):
    a = i * math.radians(137.5); rr = 0.08 * math.sqrt((i + 0.5) / 21)
    d = Vector((math.cos(a) * rr, math.sin(a) * rr, 0.0)); up = (d * 13 + Vector((0, 0, 1))).normalized()
    _dz = 0.03 + 0.055 * math.sqrt(max(0.0, 1 - (rr / 0.095) ** 2))   # r30: a real round dome (the old 1.3 cm rise read as a flat red disc on sticks, 07d)
    roses.rose("rose%d" % i, bq + d + Vector((0, 0, _dz)), random.uniform(0.026, 0.032), M_ROSE, n=16, openness=random.uniform(0.45, 0.75), seed=100 + i, up=up)
for i in range(9):
    a = i * 2 * math.pi / 9
    roses.leaf("bqleaf%d" % i, bq + Vector((math.cos(a) * 0.06, math.sin(a) * 0.06, 0.005)), 0.042, M_LEAF, (math.radians(150), 0, a + math.pi / 2))   # tucked under the dome, tips down
tube("stems", [tuple(bq + Vector((0, 0, -0.01))), tuple(bq + Vector((0, 0, -0.12)))], 0.016, flat("stem", (0.12, 0.2, 0.06), rough=0.6), res=6)
look(him, bw(her, "head") + Vector((0, 0, 0.06)))
_d = bw(him, "head") - bw(her, "head"); _d.z = 0; _d.normalize()
if not os.environ.get("NOLOOKHER"): look(her, bw(her, "head") + _d * 1.5 + Vector((0, -0.25, 0.25)))
else:
    # turn her neck and head about the vertical toward him (world-Z yaw split over neck and head, no tilt)
    from mathutils import Matrix
    _f = her.matrix_world.to_3x3() @ Vector((0, -1, 0)); _f.z = 0; _f.normalize()
    _th = math.atan2(_f.x * _d.y - _f.y * _d.x, _f.dot(_d)) * float(os.environ.get("TURN", "0.75"))
    for _bn, _amt in (("neck_01", 0.45), ("head", 0.55)):
        _pb = her.pose.bones[_bn]; bpy.context.view_layer.update()
        _mw = her.matrix_world @ _pb.matrix
        _loc = _mw.to_translation()
        _new = Matrix.Translation(_loc) @ Matrix.Rotation(_th * _amt, 4, "Z") @ Matrix.Translation(-_loc) @ _mw
        _pb.matrix = her.matrix_world.inverted() @ _new
    bpy.context.view_layer.update()
print("HEADS", bw(her, "head"), bw(her, "neck_01"), bw(him, "head"))

# ---------- golden hour: low sun behind the arch (rim and lens glow), warm fill from the guests' side ----------
light("SUN", "sun", (0, 0, 10), float(os.environ.get("SUN", "4.5")), (1.0, 0.55, 0.28), size=1.0, rot=(math.radians(float(os.environ.get("SUNX", "86"))), 0, math.radians(float(os.environ.get("SUNZ", "180")))))   # 4 deg above the horizon: long sunset shadows
mid = (bw(him, "head") + bw(her, "head")) / 2
light("AREA", "fill", mid + Vector((0, -2.5, -0.2)), 35, (1.0, 0.85, 0.7), size=2.5, look=tuple(mid))
c0 = Vector(tuple(float(v) for v in os.environ.get("CAM", "1.3,-3.8,1.4").split(",")))
cam, cd = camera(tuple(c0), tuple(mid + Vector((0, 0, -0.35))), lens=float(os.environ.get("LENS", "40")), fstop=2.4, focus=(mid - c0).length)
render()
