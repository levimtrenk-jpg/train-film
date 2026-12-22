"""Train-dream style test: night metro car, him and her on facing benches, her smile + red scarf.
One Cycles render with passes; styles are made from the passes in styles.py."""
import os, sys, math, time
os.environ.setdefault("HUMANS", "/home/claude/b3d/humans")
sys.path.insert(0, "/home/claude/anim-engine/films/violin")
import lib
from lib import *  # noqa
import bpy
from mathutils import Vector
import people
sys.path.insert(0, os.environ["HUMANS"])
import hface, hacts

sc = lib.sc
sc.cycles.samples = int(os.environ.get("SMP", "64"))
RX, RY = int(os.environ.get("W", "1920")), int(os.environ.get("H", "1080"))
sc.render.resolution_x, sc.render.resolution_y = RX, RY
sc.render.resolution_percentage = 100
sc.view_settings.look = "None" if False else sc.view_settings.look
L, W, HGT = 11.0, 2.84, 2.32      # car length, width, height (m)
YW = W / 2

# ---------- materials ----------
def fabric():
    m, nt, b = new_mat("moquette")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (9, 9, 9)
    nt.links.new(tc.outputs["Object"], mp.inputs[0])
    ck = nt.nodes.new("ShaderNodeTexChecker"); ck.inputs["Scale"].default_value = 3.0
    ck.inputs["Color1"].default_value = (0.025, 0.045, 0.085, 1); ck.inputs["Color2"].default_value = (0.04, 0.065, 0.11, 1)
    nt.links.new(mp.outputs[0], ck.inputs[0])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 900; nz.inputs["Detail"].default_value = 8
    nt.links.new(tc.outputs["Object"], nz.inputs[0])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 0.35
    nt.links.new(ck.outputs[0], mx.inputs[6]); nt.links.new(nz.outputs[1], mx.inputs[7])
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.95
    set_in(b, "Sheen Weight", 0.5)
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25; bp.inputs["Distance"].default_value = 0.001
    nt.links.new(nz.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m

M_FLOOR = flat("floor_rubber", (0.11, 0.11, 0.115), rough=0.8, bump=0.25, bscale=400)
M_WALL = flat("wall_laminate", (0.46, 0.47, 0.44), rough=0.62, bump=0.03, bscale=60)
M_CEIL = flat("ceiling", (0.72, 0.72, 0.7), rough=0.7)
M_STEEL = flat("steel_pole", (0.62, 0.63, 0.64), rough=0.38, metal=1.0, bump=0.04, bscale=800)
M_DARK = flat("dark_trim", (0.03, 0.03, 0.035), rough=0.7)
M_SEAT = fabric()
M_GLASS = glass("window_glass")
M_RED = flat("scarf_red_wool", (0.45, 0.025, 0.03), rough=0.95, bump=0.35, bscale=1400)
M_BOOKC = flat("book_cloth", (0.16, 0.2, 0.15), rough=0.85, bump=0.1, bscale=500)
M_PAGES = flat("book_pages", (0.78, 0.74, 0.64), rough=0.9, bump=0.06, bscale=3000)

def emis(name, col, strength):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (*col, 1)
    set_in(b, "Emission Color", (*col, 1)); set_in(b, "Emission Strength", strength)
    return m

M_TUBE = emis("fluoro_diffuser", (0.86, 0.96, 1.0), 5.0)
M_ADS = [flat("ad%d" % i, c, rough=0.7) for i, c in enumerate(
    [(0.55, 0.42, 0.18), (0.18, 0.3, 0.42), (0.5, 0.5, 0.48), (0.24, 0.38, 0.27), (0.6, 0.55, 0.5)])]

# ---------- car ----------
box("floor", -L / 2, L / 2, -YW, YW, -0.05, 0.0, M_FLOOR)
box("ceiling", -L / 2, L / 2, -YW, YW, HGT, HGT + 0.05, M_CEIL)
for s in (-1, 1):
    y = s * YW
    # lower wall under the windows, window band, upper wall, ad strip
    box("wall_low%d" % s, -L / 2, L / 2, y - 0.03 * s - 0.02, y + 0.02, 0.0, 0.98, M_WALL)
    box("wall_up%d" % s, -L / 2, L / 2, y - 0.02, y + 0.02, 1.72, HGT, M_WALL)
    # window frames and glass every 1.9 m with pillars between
    x = -L / 2
    k = 0
    while x < L / 2:
        box("pillar%d_%d" % (s, k), x, x + 0.22, y - 0.03, y + 0.03, 0.98, 1.72, M_WALL)
        gx0, gx1 = x + 0.22, min(x + 1.9, L / 2)
        g = box("glass%d_%d" % (s, k), gx0, gx1, y - 0.004, y + 0.004, 0.98, 1.72, M_GLASS)
        box("frame_b%d_%d" % (s, k), gx0, gx1, y - 0.045 * s - 0.01, y + 0.01, 0.96, 1.0, M_DARK, bev=0.005)
        x += 1.9; k += 1
    # ad strip (cards) above windows, angled
    for i in range(6):
        ax = -L / 2 + 0.4 + i * 1.8
        a = box("ad%d_%d" % (s, i), ax, ax + 1.5, y - 0.05 * s - 0.004, y - 0.05 * s + 0.004, 1.82, 2.08, M_ADS[(i + (s > 0)) % 5])
    # bench: seat, front skirt, backrest
    sy0, sy1 = (y - s * 0.50), (y - s * 0.04)
    box("seat%d" % s, -L / 2 + 0.6, L / 2 - 0.6, min(sy0, sy1), max(sy0, sy1), 0.40, 0.46, M_SEAT, bev=0.025, seg=3)
    box("skirt%d" % s, -L / 2 + 0.6, L / 2 - 0.6, min(sy0, sy0 + s * 0.06), max(sy0, sy0 + s * 0.06), 0.06, 0.40, M_DARK, bev=0.01)
    bk = box("back%d" % s, -L / 2 + 0.6, L / 2 - 0.6, min(y - s * 0.16, y - s * 0.06), max(y - s * 0.16, y - s * 0.06), 0.46, 0.96, M_SEAT, bev=0.03, seg=3)
    # vertical poles at the bench ends / middle, horizontal grab rail
    for px in (-3.2, 0.0, 3.2):
        cyl("pole%d_%.0f" % (s, px), 0.018, HGT, loc=(px, y - s * 0.56, HGT / 2), mat=M_STEEL, n=20)
    cyl("rail%d" % s, 0.016, L, loc=(0, y - s * 0.56, 1.92), mat=M_STEEL, n=16, rot=(0, math.radians(90), 0))
    # fluorescent strip in the ceiling cove
    box("tube%d" % s, -L / 2 + 0.3, L / 2 - 0.3, y - s * 0.62 - 0.07, y - s * 0.62 + 0.07, HGT - 0.06, HGT - 0.02, M_TUBE)
# end wall with door and window
box("endwall", L / 2, L / 2 + 0.05, -YW, YW, 0, HGT, M_WALL)
box("enddoor", L / 2 - 0.02, L / 2, -0.45, 0.45, 0, 1.98, flat("door_grey", (0.35, 0.36, 0.36), rough=0.6))
box("enddoor_glass", L / 2 - 0.03, L / 2 - 0.01, -0.3, 0.3, 1.1, 1.8, M_GLASS)
box("backwall", -L / 2 - 0.05, -L / 2, -YW, YW, 0, HGT, M_WALL)
# outside: dark tunnel wall with a few cables and sparse lamps (seen through the windows)
for s in (-1, 1):
    y = s * (YW + 0.9)
    box("tunnel%d" % s, -L, L, y - 0.05, y + 0.05, -1, 4, flat("tunnel", (0.025, 0.024, 0.022), rough=0.9, bump=0.4, bscale=40))
    for j in range(4):
        cyl("cable%d_%d" % (s, j), 0.012, 2 * L, loc=(0, y - s * 0.06, 1.2 + j * 0.09), mat=M_DARK, n=8, rot=(0, math.radians(90), 0))
    for lx in (-4.0, 3.5):
        box("tlamp%d_%.0f" % (s, lx), lx, lx + 0.35, y - s * 0.07, y - s * 0.05, 1.55, 1.62, emis("tlamp", (1.0, 0.62, 0.3), 6.0))


# ---------- more car detail: straps, armrests, route map, vents, signs, floor line, newspaper ----------
M_STRAP = flat("strap_black", (0.03, 0.03, 0.03), rough=0.6)
M_YEL = flat("yellow_line", (0.55, 0.42, 0.05), rough=0.7)
for s_ in (-1, 1):
    for i in range(14):
        sx = -L / 2 + 0.6 + i * 0.75
        ry = s_ * (YW - 0.56)
        tube("strap%d_%d" % (s_, i), [(sx, ry, 1.92), (sx, ry, 1.74)], 0.008, M_STRAP, res=6)
        cyl("handle%d_%d" % (s_, i), 0.045, 0.02, loc=(sx, ry, 1.70), mat=flat("handle_white", (0.7, 0.7, 0.66), rough=0.5), n=24, rot=(math.radians(90), 0, 0), r2=0.045)
    for ax in (-2.9, 2.9):   # armrest dividers on the benches
        by = s_ * (YW - 0.26)
        tube("arm%d_%.0f" % (s_, ax), [(ax, s_ * (YW - 0.08), 0.46), (ax, s_ * (YW - 0.08), 0.70), (ax, by - s_ * 0.2, 0.70), (ax, by - s_ * 0.2, 0.46)], 0.016, M_STEEL, res=10, fillet=0.06)
    # ceiling vents
    for i in range(5):
        vx = -4 + i * 2
        box("vent%d_%d" % (s_, i), vx, vx + 0.6, s_ * 0.18 - 0.08, s_ * 0.18 + 0.08, HGT - 0.012, HGT, flat("vent", (0.3, 0.3, 0.3), rough=0.6))
# yellow safety line at the far door, route map above it, exit sign, CCTV dome
box("floorline", L / 2 - 0.6, L / 2 - 0.55, -1.0, 1.0, 0.0, 0.002, M_YEL)
M_MAP = flat("route_map", (0.82, 0.82, 0.78), rough=0.7)
box("routemap", L / 2 - 0.05, L / 2 - 0.04, -0.9, 0.9, 2.02, 2.22, M_MAP)
for k, c in enumerate([(0.7, 0.15, 0.1), (0.1, 0.35, 0.65), (0.15, 0.5, 0.2)]):
    box("mapline%d" % k, L / 2 - 0.055, L / 2 - 0.05, -0.85, 0.85, 2.07 + k * 0.05, 2.08 + k * 0.05, flat("mapc%d" % k, c, rough=0.7))
    for j in range(9):
        cyl("stop%d_%d" % (k, j), 0.007, 0.004, loc=(L / 2 - 0.058, -0.8 + j * 0.2, 2.075 + k * 0.05), mat=M_PAGES, n=10, rot=(0, math.radians(90), 0))
box("exitsign", L / 2 - 0.06, L / 2 - 0.05, -0.2, 0.2, 2.24, 2.30, emis("exit_green", (0.1, 0.9, 0.35), 3.0))
sphere("cctv", 0.06, (2.0, 0.0, HGT - 0.02), mat=flat("cctv", (0.05, 0.05, 0.06), rough=0.3), scale=(1, 1, 0.6))

# ---------- people ----------
MAN_X, WOM_X = -0.55, 0.85
people.POSES["sit"] = ("13_01.bvh", int(os.environ.get("SITFR", "2100")))
man = people.person("man", loc=(MAN_X, YW - 0.30, -0.10), yaw=0.0, pose="sit", suffix="him", val=0.5)
wom = people.person("woman", loc=(WOM_X, -YW + 0.26, -0.04), yaw=math.pi, pose="sit", suffix="her", val=0.55,
                    tint=(1.0, 0.97, 0.92))
bpy.context.view_layer.update()
for _r, _pz in ((man, 0.56), (wom, 0.55)):   # pelvis just above the seat cushion (seat top 0.46)
    _r.location.z += _pz - (_r.matrix_world @ _r.pose.bones["pelvis"].head).z
bpy.context.view_layer.update()
_hc = bpy.data.objects.get("him.short02")
if _hc is not None and os.environ.get("STYLE", "real") in ("real", "anime"):
    _hc.hide_render = False
    _hm = flat("him_hair_base", (0.022, 0.016, 0.012), rough=0.55, bump=0.3, bscale=2500)
    _hc.data.materials.clear(); _hc.data.materials.append(_hm)
    _dm = _hc.modifiers.new("in", "DISPLACE"); _dm.strength = -0.004; _dm.mid_level = 0.0

def wpt(rig, local):
    return rig.matrix_world @ Vector(local)

# feet planted forward on the floor, hands placed (IK)
for rig, fw in ((man, 0.42), (wom, 0.36)):
    _fl = wpt(rig, (0.13, -fw, 0.0)); _fl.z = 0.085
    people.reach(rig, "calf_l", _fl, chain=2,
                 pole=wpt(rig, (0.2, -1.5, 0.7)))
    _fr = wpt(rig, (-0.13, -fw + 0.04, 0.0)); _fr.z = 0.085
    people.reach(rig, "calf_r", _fr, chain=2,
                 pole=wpt(rig, (-0.2, -1.5, 0.7)))
# her book on the lap, both hands on its sides
def lp(name, ob, loc, rot):
    ob.parent = wom; ob.matrix_parent_inverse.identity(); ob.location = loc; ob.rotation_euler = rot
book = bpy.data.objects.new("book_root", None); link(book)
lp("book_root", book, (0.0, -0.30, 0.60), (math.radians(-48), 0, 0))
for k, sgn in ((0, -1), (1, 1)):
    half = box("book_half%d" % k, 0, sgn * 0.105, -0.075, 0.075, -0.004, 0.012, M_PAGES)
    cov = box("book_cover%d" % k, 0, sgn * 0.11, -0.079, 0.079, -0.008, -0.004, M_BOOKC)
    for ob in (half, cov):
        ob.parent = book; ob.matrix_parent_inverse.identity(); ob.rotation_euler = (0, math.radians(-sgn * 9), 0)
bpy.context.view_layer.update()
people.reach(wom, "lowerarm_l", wpt(wom, (0.115, -0.31, 0.58)), chain=2, pole=wpt(wom, (0.5, -0.05, 0.3)))
people.reach(wom, "lowerarm_r", wpt(wom, (-0.115, -0.31, 0.58)), chain=2, pole=wpt(wom, (-0.5, -0.05, 0.3)))
people.hand_shape(wom, "l", 0.45); people.hand_shape(wom, "r", 0.45)
# his hands resting on his thighs
# his hands resting ON the top of each thigh (computed after the leg IK), palms down, fingers relaxed
bpy.context.view_layer.update()
for side_, sx in (("l", 1), ("r", -1)):
    th = man.pose.bones["thigh_" + side_]
    a_ = man.matrix_world @ th.head; b_ = man.matrix_world @ th.tail
    p_ = a_.lerp(b_, 0.62) + Vector((0, 0, 0.085))
    people.reach(man, "lowerarm_" + side_, p_, chain=2, pole=wpt(man, (sx * 0.7, 0.3, 0.7)))
people.hand_shape(man, "l", 0.18); people.hand_shape(man, "r", 0.18)
bpy.context.view_layer.update()
from mathutils import Matrix
def palm_down(rig, side_, knee_lerp=1.0):
    """Rotate the hand so the fingers point toward the knee and the palm rests on the thigh."""
    hb = rig.pose.bones["hand_" + side_]
    Mw = rig.matrix_world @ hb.matrix
    f = (Mw.to_3x3() @ Vector((0, 1, 0))).normalized()
    ii = rig.matrix_world @ rig.pose.bones["index_01_" + side_].head
    pp = rig.matrix_world @ rig.pose.bones["pinky_01_" + side_].head
    tt = rig.matrix_world @ rig.pose.bones["thumb_01_" + side_].head
    n = (pp - ii).cross(f).normalized()
    hc = (ii + pp) / 2
    if n.dot(tt - hc) < 0:      # palm side is where the thumb curls toward
        n = -n
    th = rig.pose.bones["thigh_" + side_]
    knee = rig.matrix_world @ th.tail
    hip = rig.matrix_world @ th.head
    f2 = (knee - hip); f2.z = 0; f2 = f2.normalized()
    n2 = Vector((0, 0, -1))
    B1 = Matrix((f, n, f.cross(n))).transposed()
    B2 = Matrix((f2, n2, f2.cross(n2))).transposed()
    R = B2 @ B1.inverted()
    target = (R @ Mw.to_3x3()).to_4x4()
    e = link(bpy.data.objects.new(rig.name + "_palm_" + side_, None))
    e.matrix_world = target
    c = hb.constraints.new("COPY_ROTATION"); c.target = e
    return e
palm_down(man, "l"); palm_down(man, "r")
bpy.context.view_layer.update()

def bone_w(rig, b, tail=False):
    pb = rig.pose.bones[b]
    return rig.matrix_world @ (pb.tail if tail else pb.head)

# eye lines: they look at each other; her smile
hface.ensure_targets(man); hface.ensure_targets(wom)
her_eye = bone_w(wom, "head") + Vector((0, 0, 0.09))
his_eye = bone_w(man, "head") + Vector((0, 0, 0.09))
def look(rig, at):
    """Turn neck and head together toward a point (a turn shared by both bones reads natural, head alone twists)."""
    t = link(bpy.data.objects.new(rig.name + "_look", None)); t.location = at
    fwd = (rig.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
    for bn, amt in (("spine_03", 0.15), ("neck_01", 0.45), ("head", 0.7)):
        pb = rig.pose.bones[bn]
        m = (rig.matrix_world @ pb.matrix).to_3x3()
        best = max((("TRACK_X", m.col[0]), ("TRACK_NEGATIVE_X", -m.col[0]), ("TRACK_Z", m.col[2]),
                    ("TRACK_NEGATIVE_Z", -m.col[2])), key=lambda q: q[1].normalized().dot(fwd))[0]
        c = pb.constraints.new("DAMPED_TRACK"); c.target = t; c.track_axis = best; c.influence = amt
look(man, her_eye); look(wom, his_eye)
hface.expression(wom, hface.SMILE, 0, 1, 400, 401)
bpy.context.scene.frame_set(1)
bpy.context.view_layer.update()

# ---------- scarf (red wool): a flat loop close round the neck, two ends lying down the chest ----------
import bmesh
neck = bone_w(wom, "neck_01"); neck_t = bone_w(wom, "neck_01", tail=True)
nc = neck.lerp(neck_t, 0.12)
R3 = wom.matrix_world.to_3x3()
fwd = (R3 @ Vector((0, -1, 0))).normalized()
side = (R3 @ Vector((1, 0, 0))).normalized()
up = Vector((0, 0, 1))
def strip(name, centers, widths, normals, th):
    """centers: list of points; widths: half widths; normals: thickness direction per point; width dir = normal x tangent"""
    bm = bmesh.new(); rows = []
    for i, c in enumerate(centers):
        t = (centers[min(i + 1, len(centers) - 1)] - centers[max(i - 1, 0)]).normalized()
        n = normals[i].normalized(); wd = n.cross(t).normalized()
        row = [bm.verts.new(c + wd * widths[i] * u + n * th * v) for (u, v) in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        rows.append(row)
    for r0, r1 in zip(rows, rows[1:]):
        for k in range(4):
            bm.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]))
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
    ob = mesh_ob(name, bm, M_RED, smooth=True)
    subsurf(ob, 2)
    return ob
# loop: ring around the neck (normals point outward = thickness radial, width vertical)
cs, ws, ns = [], [], []
N = 28
for i in range(N + 1):
    a = 2 * math.pi * i / N
    rad = side * math.cos(a) + fwd * math.sin(a)
    r = 0.066 + 0.008 * max(0, math.sin(a))
    cs.append(nc + rad * r + up * (-0.01 - 0.012 * max(0, math.sin(a)))); ws.append(0.04); ns.append(rad)
strip("scarf_loop", cs, ws, ns, 0.016)
# ends: real cloth. Two wool panels start sticking out forward from the knot and fall under gravity onto
# the sweater (cloth simulation, body + sweater as colliders); the still is taken after they settle.
CLOTH = os.environ.get("CLOTH", "1") == "1"
CLOTH_FR = int(os.environ.get("CLOTH_FR", "60"))
for o in wom.children_recursive:
    if o.type == "MESH" and any(k in o.name for k in ("body", "sweater")):
        cm = o.modifiers.new("collide", "COLLISION")
        o.collision.thickness_outer = 0.006; o.collision.cloth_friction = 8
def cloth_panel(name, root, width, length, nx=10, ny=34):
    bm = bmesh.new(); vs = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            u = (i / nx - 0.5) * width; v = j / ny * length
            # start: hanging forward and a little down from the knot (gravity does the rest)
            p = root + side * u + fwd * (v * 0.92) + up * (-v * 0.38)
            row.append(bm.verts.new(p))
        vs.append(row)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    ob = mesh_ob(name, bm, M_RED, smooth=True)
    vg = ob.vertex_groups.new(name="pin")
    vg.add([k for k in range(2 * (nx + 1))], 1.0, "REPLACE")
    if CLOTH:
        cl = ob.modifiers.new("cloth", "CLOTH"); st = cl.settings
        st.quality = 12; st.mass = 0.12; st.air_damping = 1.5
        st.tension_stiffness = 12; st.compression_stiffness = 12; st.shear_stiffness = 6; st.bending_stiffness = 0.35
        st.vertex_group_mass = "pin"; st.pin_stiffness = 1.0
        cs = cl.collision_settings; cs.distance_min = 0.004; cs.use_self_collision = True; cs.self_distance_min = 0.003
        cl.point_cache.frame_start = 1; cl.point_cache.frame_end = CLOTH_FR
    so = ob.modifiers.new("thick", "SOLIDIFY"); so.thickness = 0.008; so.offset = 0
    sub = ob.modifiers.new("sub", "SUBSURF"); sub.levels = 1; sub.render_levels = 2
    return ob
front = nc + fwd * 0.085 + up * (-0.03)
SCARF_ENDS = [cloth_panel("scarf_end0", front + side * -0.035, 0.12, 0.42),
              cloth_panel("scarf_end1", front + side * 0.04 + up * -0.01, 0.12, 0.36)]

# ---------- light ----------
world(top=(0.004, 0.005, 0.006), strength=1.0)
COOL = (0.84, 0.95, 1.0)
for s in (-1, 1):
    for x in (-4.0, -1.5, 1.0, 3.5):
        l = light("AREA", "fl%d_%.0f" % (s, x), (x, s * (YW - 0.62), HGT - 0.08), 70, COOL, size=1.4, rot=(0, 0, 0))
        l.data.shape = "RECTANGLE"; l.data.size = 2.2; l.data.size_y = 0.14
# soft bounce from the floor/benches and a small catch light near camera for the eyes
light("AREA", "bounce", (0, 0, 0.15), 25, (0.9, 0.92, 0.95), size=4.0, rot=(math.radians(180), 0, 0))
CAM_LOC = Vector((-3.25, 0.20, 1.30))
light("POINT", "catch", CAM_LOC + Vector((0.3, 0.1, 0.25)), 6, (1, 0.97, 0.92), size=0.15)

# faces: soft key from the window side + subsurface skin, so faces read soft and alive (not flat top light)
if os.environ.get("STYLE", "real") == "real":
    for rig, eye in ((wom, her_eye), (man, his_eye)):
        d = (CAM_LOC - eye); d.z = 0; d = d.normalized()
        light("AREA", rig.name + "_facekey", eye + d * 0.9 + Vector((0, 0, 0.35)), 9, (1.0, 0.96, 0.92), size=0.6, look=tuple(eye))
    for m in bpy.data.materials:
        if m.name.endswith(".body") and m.use_nodes:
            for b in [x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"]:
                set_in(b, "Subsurface Weight", 0.25); set_in(b, "Subsurface Radius", (1.0, 0.35, 0.2)); set_in(b, "Subsurface Scale", 0.008)

# ---------- camera: 3/4 from the aisle behind his side, both in frame, her face toward us ----------
mid = her_eye.lerp(his_eye, 0.55)
if os.environ.get('STYLE','real') == 'diorama':
    CAM_LOC = Vector((-3.4, 3.3, 3.3))
    mid = her_eye.lerp(his_eye, 0.5) + Vector((0.1, 0, -0.45))
cam, cd = camera(tuple(CAM_LOC), tuple(Vector((mid.x, mid.y - 0.15, mid.z - 0.12))), lens=float(os.environ.get("LENS", "35")) if os.environ.get("STYLE","real") != "diorama" else 40.0,
                 fstop=2.8, focus=(her_eye - CAM_LOC).length)

# ---------- style variants (STYLE env) ----------
STYLE = os.environ.get("STYLE", "real")
CHAR_OBS = [o for o in bpy.data.objects if o.name.startswith("him.") or o.name.startswith("her.")]
PALETTE = [("body", (0.78, 0.54, 0.44)), ("sweater", (0.46, 0.45, 0.47)), ("wool_pants", (0.13, 0.13, 0.16)),
           ("casualsuit", (0.11, 0.12, 0.15)), ("shoes", (0.05, 0.045, 0.045)), ("ponytail", (0.07, 0.04, 0.025)),
           ("short02", (0.035, 0.025, 0.018)), ("strands", (0.05, 0.03, 0.02)), ("eyebrow", (0.05, 0.035, 0.025)),
           ("eyelash", (0.03, 0.02, 0.02)), ("teeth", (0.85, 0.83, 0.78)), ("tongue", (0.6, 0.25, 0.25)),
           ("moquette", (0.12, 0.22, 0.48)), ("wall", (0.78, 0.74, 0.64)), ("ceiling", (0.82, 0.8, 0.74)),
           ("floor", (0.32, 0.33, 0.35)), ("steel", (0.62, 0.63, 0.66)), ("dark_trim", (0.08, 0.08, 0.1)),
           ("scarf", (0.62, 0.03, 0.04)), ("book_cloth", (0.18, 0.35, 0.22)), ("book_pages", (0.9, 0.86, 0.74)),
           ("door", (0.5, 0.52, 0.55)), ("handle", (0.85, 0.85, 0.8)), ("strap", (0.06, 0.06, 0.06)), ("ad0", (0.85, 0.6, 0.2)),
           ("ad1", (0.25, 0.45, 0.7)), ("ad2", (0.8, 0.78, 0.7)), ("ad3", (0.3, 0.6, 0.4)), ("ad4", (0.9, 0.82, 0.7)),
           ("route_map", (0.9, 0.9, 0.86)), ("vent", (0.4, 0.4, 0.42)), ("yellow", (0.8, 0.6, 0.05)), ("cctv", (0.06, 0.06, 0.07))]
KEEP = ("high-poly", "glass", "fluoro", "tlamp", "exit", "mapc")

def pal(name):
    n = name.lower()
    for k, c in PALETTE:
        if k in n:
            return c
    return None

def restyle(kind):
    """kind: 'clay' or 'plastic'. Every material (but eyes, glass, lights) -> hand-made material from the palette."""
    cache = {}
    for o in bpy.data.objects:
        if o.type not in ("MESH", "CURVE", "CURVES"):
            continue
        mats = o.data.materials
        for i, m in enumerate(mats):
            if m is None or any(k in m.name.lower() for k in KEEP):
                continue
            c = pal(m.name) or pal(o.name)
            if c is None:
                continue
            key = (kind, c)
            if key not in cache:
                mm, nt, b = new_mat("%s_%d" % (kind, len(cache)))
                b.inputs["Base Color"].default_value = (*c, 1)
                if kind == "clay":
                    b.inputs["Roughness"].default_value = 0.62
                    set_in(b, "Subsurface Weight", 0.12); set_in(b, "Subsurface Radius", (0.6, 0.3, 0.2))
                    set_in(b, "Subsurface Scale", 0.02)
                    tc = nt.nodes.new("ShaderNodeTexCoord")
                    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 55
                    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 18; nz.inputs["Detail"].default_value = 6
                    nt.links.new(tc.outputs["Object"], vo.inputs[0]); nt.links.new(tc.outputs["Object"], nz.inputs[0])
                    mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "ADD"
                    nt.links.new(vo.outputs[0], mx.inputs[0]); nt.links.new(nz.outputs[0], mx.inputs[1])
                    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.003
                    nt.links.new(mx.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
                else:   # painted plastic figurine / model
                    b.inputs["Roughness"].default_value = 0.42
                    set_in(b, "Specular IOR Level", 0.45)
                    if "steel" in m.name.lower():
                        b.inputs["Metallic"].default_value = 0.8; b.inputs["Roughness"].default_value = 0.3
                cache[key] = mm
            mats[i] = cache[key]

def solid_hair():
    for nm in ("him.hair_strands", "her.ponytail01.strands"):
        o = bpy.data.objects.get(nm)
        if o: o.hide_render = True
    for nm in ("him.short02", "her.ponytail01"):
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = False
            for md in list(o.modifiers):
                if md.type == "DISPLACE": o.modifiers.remove(md)
            sub = o.modifiers.new("sub", "SUBSURF"); sub.levels = 1; sub.render_levels = 2

def hide(prefixes):
    for o in bpy.data.objects:
        if any(o.name.startswith(p) for p in prefixes):
            o.hide_render = True

def sky_backdrop(colors=((1.0, 0.55, 0.22), (0.95, 0.42, 0.4), (0.35, 0.3, 0.6), (0.08, 0.1, 0.25)), strength=3.0):
    """Big painted sunset (gradient + soft clouds) seen through the windows, both sides."""
    m, nt, b = new_mat("sky_paint")
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = -1.0; mr.inputs[2].default_value = 6.0
    nt.links.new(sep.outputs[2], mr.inputs[0])
    cr = nt.nodes.new("ShaderNodeValToRGB")
    els = cr.color_ramp.elements
    els[0].position = 0.0; els[0].color = (*colors[0], 1); els[1].position = 1.0; els[1].color = (*colors[3], 1)
    e = els.new(0.18); e.color = (*colors[1], 1)
    e = els.new(0.42); e.color = (*colors[2], 1)
    nt.links.new(mr.outputs[0], cr.inputs[0])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.35; nz.inputs["Detail"].default_value = 4
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.35, 1, 1.6)
    nt.links.new(tc.outputs["Object"], mp.inputs[0]); nt.links.new(mp.outputs[0], nz.inputs[0])
    cl = nt.nodes.new("ShaderNodeMapRange"); cl.inputs[1].default_value = 0.5; cl.inputs[2].default_value = 0.68
    nt.links.new(nz.outputs[0], cl.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "SCREEN"
    nt.links.new(cl.outputs[0], mix.inputs[0]); nt.links.new(cr.outputs[0], mix.inputs[6]); mix.inputs[7].default_value = (1.0, 0.85, 0.75, 1)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs[1].default_value = strength
    nt.links.new(mix.outputs[2], em.inputs[0])
    out = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"][0]
    nt.links.new(em.outputs[0], out.inputs[0])
    for s_ in (-1, 1):
        p = box("sky%d" % s_, -300, 300, s_ * 12 - 0.05, s_ * 12 + 0.05, -25, 25, m)
        p.visible_shadow = False; p.visible_diffuse = False; p.visible_glossy = False

if STYLE == "anime":
    hide(["tunnel", "cable", "tlamp", "glass", "enddoor_glass"])
    sky_backdrop()
    sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 7.0; sun.color = (1.0, 0.62, 0.35); sun.angle = math.radians(1.5)
    so = link(bpy.data.objects.new("sun", sun)); so.rotation_euler = Vector((0.35, 1.0, -0.22)).to_track_quat("-Z", "Y").to_euler()
    for o in bpy.data.objects:
        if o.type == "LIGHT" and o.name.startswith("fl"):
            o.data.energy *= 0.35; o.data.color = (0.9, 0.85, 1.0)
    M_TUBE.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.5
elif STYLE == "clay":
    restyle("clay"); solid_hair()
    hide(["tunnel", "cable", "tlamp"])
    sky_backdrop(colors=((0.25, 0.3, 0.55), (0.12, 0.16, 0.38), (0.06, 0.08, 0.22), (0.03, 0.04, 0.12)), strength=1.2)
    for o in bpy.data.objects:
        if o.type == "LIGHT" and o.name.startswith("fl"):
            o.data.color = (1.0, 0.9, 0.75); o.data.energy *= 0.9
    for o in CHAR_OBS:
        if o.type == "MESH" and "high-poly" not in o.name and "teeth" not in o.name and "tongue" not in o.name:
            tx = bpy.data.textures.get("lumps") or bpy.data.textures.new("lumps", "CLOUDS")
            tx.noise_scale = 0.06
            d = o.modifiers.new("lumps", "DISPLACE"); d.texture = tx; d.strength = 0.0035; d.mid_level = 0.5
elif STYLE == "diorama":
    restyle("plastic"); solid_hair()
    # cut the model open: no ceiling, no near-side upper wall, no ceiling props
    hide(["ceiling", "wall_up1", "pillar1_", "glass1_", "frame_b1_", "ad1_", "tube1", "rail1", "strap1_", "handle1_",
          "vent", "cctv", "tunnel", "cable", "tlamp", "pole1_"])
    for o in bpy.data.objects:
        if o.type == "LIGHT": o.hide_render = True
    # wooden table and a warm desk lamp in a dim room
    wood = flat("table_wood", (0.32, 0.18, 0.09), rough=0.5, bump=0.15, bscale=40)
    box("table", -9, 9, -6, 6, -0.30, -0.06, wood)
    box("modelbase", -L / 2 - 0.25, L / 2 + 0.25, -YW - 0.25, YW + 0.25, -0.12, -0.051, flat("base_grey", (0.2, 0.2, 0.22), rough=0.6))
    box("roomwall", -12, 12, -9, -8.9, -1, 10, flat("room", (0.35, 0.3, 0.26), rough=0.9))
    light("AREA", "lamp", (-1.5, 3.5, 9.0), 4200, (1.0, 0.82, 0.62), size=3.0, look=(0.3, -0.3, 0.6))
    light("AREA", "top", (0.3, 0.0, 6.0), 1800, (1.0, 0.9, 0.78), size=5.0, look=(0.3, 0.0, 0.0))
    light("AREA", "fill", (6, -6, 5), 600, (0.7, 0.8, 1.0), size=6.0, look=(0, 0, 0.5))
    world(top=(0.03, 0.025, 0.02), strength=1.0)
    for o in bpy.data.objects:
        if o.name.startswith("tube0") or o.name.startswith("tube-"):
            pass

if STYLE == "diorama":
    cd.dof.aperture_fstop = 0.6
    print("DBG floor", bpy.data.objects["floor"].data.materials[0].name, bpy.data.objects["floor"].hide_render, bpy.data.objects["floor"].data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value[:])
if STYLE in ("real", "anime"):
    finish_all()
if os.environ.get("PROBE"):
    bpy.context.view_layer.update()
    for r in (wom,man):
        for bn in ("hand_l","hand_r","lowerarm_l","upperarm_l"):
            pb=r.pose.bones[bn]; print("PROBE",r.name,bn,[round(v,3) for v in r.matrix_world@pb.head],[round(v,3) for v in r.matrix_world@pb.tail])
    for o in bpy.data.objects:
        if o.name.endswith("_t"): print("PROBE target",o.name,[round(v,3) for v in o.location])
    dg=bpy.context.evaluated_depsgraph_get()
    for o in wom.children_recursive:
        if o.type!="MESH": continue
        e=o.evaluated_get(dg); me=e.to_mesh()
        pts=[e.matrix_world@v.co for v in me.vertices]
        sel=[p for p in pts if p.y<-1.0 and 0.35<p.z<0.7 and p.x>0.85]
        if sel: print("PROBE mesh",o.name,len(sel),[round(v,2) for v in sel[0]], "hide_render",o.hide_render)
        e.to_mesh_clear()
    raise SystemExit
# keep the scarf matte and the steel a bit shiny
# passes for the styles
vl = sc.view_layers[0]
vl.use_pass_diffuse_color = True
vl.use_pass_diffuse_direct = True
vl.use_pass_diffuse_indirect = True
vl.use_pass_glossy_direct = True
vl.use_pass_normal = True
vl.use_pass_z = True
vl.use_pass_object_index = True
for i, o in enumerate(bpy.data.objects):
    o.pass_index = 1 + (hash(o.name) % 200)
for o in man.children_recursive: o.pass_index = 210
for o in wom.children_recursive: o.pass_index = 220
for o in bpy.data.objects:
    if o.name.startswith("scarf") or o.name.startswith("fringe"): o.pass_index = 230
    if o.name.startswith("book"): o.pass_index = 240
OUT = os.environ.get("OUT", "/home/claude/train/out")
os.makedirs(OUT, exist_ok=True)
try:
    sc.render.image_settings.media_type = "MULTI_LAYER_IMAGE"
except Exception as e:
    print("media_type", e)
sc.render.image_settings.file_format = "OPEN_EXR_MULTILAYER"
sc.render.image_settings.color_depth = "32"
sc.render.filepath = os.path.join(OUT, "base.exr")
sc.frame_start = 1; sc.frame_end = max(1, CLOTH_FR)
if CLOTH:
    for _f in range(1, CLOTH_FR + 1):
        sc.frame_set(_f)
RENDER_FR = int(os.environ.get("RENDER_FR", str(CLOTH_FR if CLOTH else 1)))
sc.frame_set(RENDER_FR)
if os.environ.get("SAVE"):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "scene.blend"))
if os.environ.get("BORDER"):
    x0,y0,x1,y1=[float(v) for v in os.environ["BORDER"].split(",")]
    sc.render.use_border=True; sc.render.use_crop_to_border=True
    sc.render.border_min_x,sc.render.border_min_y,sc.render.border_max_x,sc.render.border_max_y=x0,y0,x1,y1
t0 = time.time()
if os.environ.get("ANIM"):
    try:
        sc.render.image_settings.media_type = "IMAGE"
    except Exception:
        pass
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "8"
    sc.render.filepath = os.path.join(OUT, "f_")
    sc.frame_start = 1; sc.frame_end = CLOTH_FR
    bpy.ops.render.render(animation=True)
    print("RENDER_SECONDS %.1f" % (time.time() - t0)); raise SystemExit
bpy.ops.render.render(write_still=True)
print("RENDER_SECONDS %.1f" % (time.time() - t0))
img = bpy.data.images["Render Result"]
sc.render.image_settings.media_type = "IMAGE" if hasattr(sc.render.image_settings, "media_type") else None
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_depth = "16"
img.save_render(os.path.join(OUT, "beauty.png"), scene=sc)
print("saved beauty")
