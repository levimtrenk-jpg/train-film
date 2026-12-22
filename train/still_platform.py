"""Still 1: night platform, clock 23:41, him alone with a work bag. High wide symmetric locked shot.
Reference: suburban side platform at night (canopy on steel columns, sodium lamps, wet concrete,
tactile edge strip, ballast track). Small real imperfections: puddles, gum, cracks, stains, a torn poster."""
import os, sys, math, time
os.environ.setdefault("HUMANS", "/home/claude/b3d/humans")
sys.path.insert(0, "/home/claude/anim-engine/films/violin")
import lib
from lib import *  # noqa
import bpy
from mathutils import Vector
import people

sc = lib.sc
sc.cycles.samples = int(os.environ.get("SMP", "64"))
sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"; sc.cycles.denoising_prefilter = "ACCURATE"
sc.render.resolution_x, sc.render.resolution_y = int(os.environ.get("W", "1920")), int(os.environ.get("H", "1080"))
sc.render.resolution_percentage = 100
OUT = os.environ.get("OUT", "/home/claude/train/plat")
os.makedirs(OUT, exist_ok=True)

PL, PW, PH = 60.0, 4.2, 0.95       # platform length (x), width (y, from the edge at y=0 to the back wall), height above rail
SODIUM = (1.0, 0.55, 0.18)

# ---------- materials ----------
def concrete_wet(name):
    """Grey concrete; wet patches are darker and glossy (puddles reflect the lamps)."""
    m, nt, b = new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 0.6; n1.inputs["Detail"].default_value = 6
    nt.links.new(tc.outputs["Object"], n1.inputs[0])
    wet = nt.nodes.new("ShaderNodeMapRange"); wet.inputs[1].default_value = 0.6; wet.inputs[2].default_value = 0.63
    nt.links.new(n1.outputs[0], wet.inputs[0])
    n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 25; n2.inputs["Detail"].default_value = 10
    nt.links.new(tc.outputs["Object"], n2.inputs[0])
    dry = nt.nodes.new("ShaderNodeMix"); dry.data_type = "RGBA"; dry.inputs[0].default_value = 1.0
    dry.blend_type = "MULTIPLY"; dry.inputs[6].default_value = (0.2, 0.195, 0.185, 1)
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].color = (0.75, 0.75, 0.75, 1); ramp.color_ramp.elements[1].color = (1.15, 1.12, 1.1, 1)
    nt.links.new(n2.outputs[0], ramp.inputs[0]); nt.links.new(ramp.outputs[0], dry.inputs[7])
    dark = nt.nodes.new("ShaderNodeMix"); dark.data_type = "RGBA"; dark.blend_type = "MULTIPLY"
    dark.inputs[7].default_value = (0.45, 0.45, 0.45, 1)
    nt.links.new(wet.outputs[0], dark.inputs[0]); nt.links.new(dry.outputs[2], dark.inputs[6])
    nt.links.new(dark.outputs[2], b.inputs["Base Color"])
    rg = nt.nodes.new("ShaderNodeMapRange"); rg.inputs[3].default_value = 0.78; rg.inputs[4].default_value = 0.04
    nt.links.new(wet.outputs[0], rg.inputs[0]); nt.links.new(rg.outputs[0], b.inputs["Roughness"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.002
    inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "MULTIPLY"
    one = nt.nodes.new("ShaderNodeMath"); one.operation = "SUBTRACT"; one.inputs[0].default_value = 1.0
    nt.links.new(wet.outputs[0], one.inputs[1]); nt.links.new(n2.outputs[0], inv.inputs[0]); nt.links.new(one.outputs[0], inv.inputs[1])
    nt.links.new(inv.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m

def tactile(name):
    """Yellow warning strip with truncated domes (bump from a dot grid), worn and dirty."""
    m, nt, b = new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 16; vo.voronoi_dimensions = "2D"
    vo.feature = "DISTANCE_TO_EDGE"
    mp = nt.nodes.new("ShaderNodeMapping"); nt.links.new(tc.outputs["Object"], mp.inputs[0])
    nt.links.new(mp.outputs[0], vo.inputs[0])
    # a regular dot grid: fract(x*k) and fract(y*k) distance to 0.5
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    def fr(o):
        mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = 16.0
        nt.links.new(sep.outputs[o], mu.inputs[0])
        f = nt.nodes.new("ShaderNodeMath"); f.operation = "FRACT"; nt.links.new(mu.outputs[0], f.inputs[0])
        s = nt.nodes.new("ShaderNodeMath"); s.operation = "SUBTRACT"; s.inputs[1].default_value = 0.5; nt.links.new(f.outputs[0], s.inputs[0])
        q = nt.nodes.new("ShaderNodeMath"); q.operation = "MULTIPLY"; nt.links.new(s.outputs[0], q.inputs[0]); nt.links.new(s.outputs[0], q.inputs[1])
        return q
    ax, ay = fr("X"), fr("Y")
    ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "ADD"; nt.links.new(ax.outputs[0], ad.inputs[0]); nt.links.new(ay.outputs[0], ad.inputs[1])
    dome = nt.nodes.new("ShaderNodeMapRange"); dome.inputs[1].default_value = 0.06; dome.inputs[2].default_value = 0.04
    nt.links.new(ad.outputs[0], dome.inputs[0])
    dirt = nt.nodes.new("ShaderNodeTexNoise"); dirt.inputs["Scale"].default_value = 6; dirt.inputs["Detail"].default_value = 8
    nt.links.new(tc.outputs["Object"], dirt.inputs[0])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (0.62, 0.42, 0.03, 1)
    mx.inputs[7].default_value = (0.25, 0.2, 0.1, 1)
    dm = nt.nodes.new("ShaderNodeMapRange"); dm.inputs[1].default_value = 0.45; dm.inputs[2].default_value = 0.7; dm.inputs[4].default_value = 0.6
    nt.links.new(dirt.outputs[0], dm.inputs[0]); nt.links.new(dm.outputs[0], mx.inputs[0])
    nt.links.new(mx.outputs[2], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.55
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.8; bp.inputs["Distance"].default_value = 0.004
    nt.links.new(dome.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m

def ballast(name):
    m, nt, b = new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 22
    nt.links.new(tc.outputs["Object"], vo.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].color = (0.06, 0.055, 0.05, 1)
    ramp.color_ramp.elements[1].color = (0.22, 0.2, 0.18, 1)
    nt.links.new(vo.outputs["Color"], ramp.inputs[0]); nt.links.new(ramp.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.9
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 1.0; bp.inputs["Distance"].default_value = 0.02
    nt.links.new(vo.outputs["Distance"], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m

def emis(name, col, strength):
    m, nt, b = new_mat(name)
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = strength
    nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs[0])
    return m

M_CON = concrete_wet("platform_concrete")
M_TACT = tactile("tactile_strip")
M_WHITE = flat("edge_paint", (0.7, 0.68, 0.62), rough=0.6, bump=0.2, bscale=60)
M_BAL = ballast("ballast")
M_SLEEP = flat("sleeper_concrete", (0.3, 0.29, 0.27), rough=0.85, bump=0.3, bscale=40)
M_RAIL = flat("rail_side", (0.12, 0.07, 0.05), rough=0.7, metal=0.6, bump=0.2, bscale=80)
M_RAILTOP = flat("rail_top", (0.7, 0.7, 0.72), rough=0.18, metal=1.0)
M_STEEL = flat("column_paint", (0.11, 0.17, 0.2), rough=0.45, bump=0.05, bscale=50)
M_ROOF = flat("canopy_soffit", (0.25, 0.25, 0.25), rough=0.7, bump=0.1, bscale=20)
M_WALL = flat("back_wall_block", (0.33, 0.31, 0.29), rough=0.85, bump=0.35, bscale=30)
M_LAMP = emis("sodium_lamp", SODIUM, 40.0)
M_CLOCKF = flat("clock_face", (0.85, 0.85, 0.82), rough=0.4)
M_BLACK = flat("clock_black", (0.02, 0.02, 0.02), rough=0.5)
M_BENCH = flat("bench_slat", (0.2, 0.12, 0.07), rough=0.6, bump=0.2, bscale=40)
M_GUM = flat("gum_white", (0.42, 0.41, 0.4), rough=0.7)
M_GUMD = flat("gum_dark", (0.07, 0.07, 0.07), rough=0.8)

# ---------- platform, edge, track ----------
box("platform", -PL / 2, PL / 2, 0.0, PW, -0.4, PH, M_CON)
box("coping", -PL / 2, PL / 2, -0.05, 0.25, PH - 0.02, PH + 0.005, M_CON)
box("edge_line", -PL / 2, PL / 2, 0.25, 0.32, PH + 0.004, PH + 0.007, M_WHITE)
box("tactile", -PL / 2, PL / 2, 0.38, 0.98, PH + 0.004, PH + 0.009, M_TACT)
# expansion joints every 3 m (dark lines)
M_JOINT = flat("joint", (0.03, 0.03, 0.03), rough=0.9)
for i in range(-10, 11):
    box("joint%d" % i, i * 3 - 0.006, i * 3 + 0.006, 1.0, PW, PH, PH + 0.002, M_JOINT)
box("ballast", -PL / 2, PL / 2, -3.6, -0.02, -0.3, 0.0, M_BAL)
for i in range(-50, 51):
    box("sleeper%d" % i, i * 0.6 - 0.12, i * 0.6 + 0.12, -2.65, -0.15, 0.0, 0.16, M_SLEEP)
for y in (-0.62, -2.05):
    box("rail_%.1f" % y, -PL / 2, PL / 2, y - 0.035, y + 0.035, 0.16, 0.30, M_RAIL)
    box("railtop_%.1f" % y, -PL / 2, PL / 2, y - 0.036, y + 0.036, 0.30, 0.315, M_RAILTOP)
# far side: a retaining wall with fence posts
box("far_wall", -PL / 2, PL / 2, -4.6, -3.6, -0.3, 1.1, M_WALL)
for i in range(-15, 16):
    cyl("fencepost%d" % i, 0.03, 1.4, loc=(i * 2.0, -4.0, 1.8), mat=M_STEEL)
box("fence_rail", -PL / 2, PL / 2, -4.02, -3.98, 2.45, 2.48, M_STEEL)

# ---------- back wall, canopy, columns, lamps ----------
box("back_wall", -PL / 2, PL / 2, PW, PW + 0.3, PH, PH + 3.2, M_WALL)
RZ = PH + 3.15
box("canopy", -PL / 2, PL / 2, 0.6, PW + 0.3, RZ, RZ + 0.18, M_ROOF)
box("canopy_fascia", -PL / 2, PL / 2, 0.55, 0.62, RZ - 0.25, RZ + 0.2, M_STEEL)
for i in range(-5, 6):
    x = i * 6.0
    box("col%d" % i, x - 0.09, x + 0.09, 2.6, 2.78, PH, RZ, M_STEEL)
    box("colbase%d" % i, x - 0.14, x + 0.14, 2.55, 2.83, PH, PH + 0.06, M_STEEL)
    box("beam%d" % i, x - 0.07, x + 0.07, 0.6, PW, RZ - 0.22, RZ, M_STEEL)
LAMPS = []
for i in range(-9, 10):
    x = i * 3.0 + 1.5
    box("lamp_house%d" % i, x - 0.6, x + 0.6, 1.45, 1.7, RZ - 0.12, RZ - 0.02, M_STEEL)
    box("lamp_tube%d" % i, x - 0.55, x + 0.55, 1.5, 1.65, RZ - 0.135, RZ - 0.12, M_LAMP)
    l = light("AREA", "sodium%d" % i, (x, 1.57, RZ - 0.15), 32, SODIUM, size=1.1, rot=(0, 0, 0))
    l.data.shape = "RECTANGLE"; l.data.size = 1.1; l.data.size_y = 0.15
    LAMPS.append(l)
# one lamp a little dimmer, flickering (a real imperfection)
LAMPS[11].data.energy = 18

# ---------- clock 23:41 hanging from the canopy, two-sided ----------
CX, CY, CZ = 3.0, 1.9, RZ - 0.75
cyl("clock_stem", 0.015, 0.55, loc=(CX, CY, CZ + 0.3), mat=M_STEEL)
cyl("clock_case", 0.22, 0.09, loc=(CX, CY, CZ), mat=M_BLACK, rot=(math.radians(90), 0, math.radians(90)))
for s in (-1, 1):
    cyl("clock_face%d" % s, 0.2, 0.005, loc=(CX + s * 0.047, CY, CZ), mat=M_CLOCKF, rot=(math.radians(90), 0, math.radians(90)))
    for h in range(12):
        a = h / 12 * math.tau
        box("tick%d_%d" % (s, h), CX + s * 0.05 - 0.002, CX + s * 0.05 + 0.002,
            CY + math.sin(a) * 0.17 - 0.008, CY + math.sin(a) * 0.17 + 0.008,
            CZ + math.cos(a) * 0.17 - 0.008, CZ + math.cos(a) * 0.17 + 0.008, M_BLACK)
    for nm, frac, ln, wd in (("hour", (11 + 41 / 60) / 12, 0.1, 0.008), ("min", 41 / 60, 0.16, 0.005)):
        a = frac * math.tau * s
        ob = box("hand_%s%d" % (nm, s), -0.003, 0.003, -wd / 2, wd / 2, -0.02, ln, M_BLACK)
        ob.location = (CX + s * 0.056, CY, CZ); ob.rotation_euler = (a, 0, 0)

# ---------- bench, bin, posters on the back wall ----------
for bx in (-7.5, 7.5):
    for k in range(4):
        box("bench_slat%.0f_%d" % (bx, k), bx - 0.9, bx + 0.9, PW - 0.55 + k * 0.1, PW - 0.47 + k * 0.1, PH + 0.44, PH + 0.47, M_BENCH)
    for lx in (bx - 0.75, bx + 0.75):
        box("bench_leg%.1f" % lx, lx - 0.03, lx + 0.03, PW - 0.55, PW - 0.15, PH, PH + 0.44, M_STEEL)
cyl("bin", 0.2, 0.75, loc=(-3.5, PW - 0.3, PH + 0.375), mat=M_STEEL)
POST = [(0.5, 0.42, 0.3), (0.18, 0.28, 0.4), (0.55, 0.32, 0.18), (0.3, 0.4, 0.32)]
for i, x in enumerate((-12.0, -4.5, 4.5, 12.0)):
    pm = flat("poster%d" % i, POST[i], rough=0.75, bump=0.15, bscale=40)
    box("poster_frame%d" % i, x - 0.65, x + 0.65, PW - 0.04, PW, PH + 0.9, PH + 2.6, M_STEEL)
    box("poster%d" % i, x - 0.6, x + 0.6, PW - 0.05, PW - 0.04, PH + 0.95, PH + 2.55, pm)
# torn corner of one poster
box("poster_torn", -4.5 + 0.35, -4.5 + 0.6, PW - 0.052, PW - 0.05, PH + 0.95, PH + 1.25, M_WALL)
# station name board hanging from the canopy (no readable text: shapes only)
M_SIGN = flat("sign_blue", (0.02, 0.06, 0.16), rough=0.4)
for x in (-9.0, 9.0):
    box("sign%.0f" % x, x - 1.1, x + 1.1, 1.0, 1.04, RZ - 0.75, RZ - 0.4, M_SIGN)
    box("sign_bar%.0f" % x, x - 0.8, x + 0.8, 0.995, 1.0, RZ - 0.6, RZ - 0.55, M_WHITE)
    for sx in (x - 0.9, x + 0.9):
        cyl("sign_rod%.1f" % sx, 0.01, 0.42, loc=(sx, 1.02, RZ - 0.19), mat=M_STEEL)

# gum spots, a crushed cup, a leaf; small dark stains
import random
random.seed(4)
for i in range(60):
    x = random.uniform(-14, 14); y = random.uniform(1.1, PW - 0.3); r = random.uniform(0.008, 0.016)
    cyl("gum%d" % i, r, 0.003, loc=(x, y, PH + 0.0015), mat=M_GUM if random.random() < 0.5 else M_GUMD, n=10)
box("cup", 1.6, 1.68, 3.1, 3.16, PH, PH + 0.04, flat("cup", (0.75, 0.72, 0.65), rough=0.5))

# ---------- him: standing, bag in hand, centred, small ----------
him = people.person("man", loc=(0.0, 1.7, PH), yaw=0.0, pose=os.environ.get("POSE", "stand"), suffix="him", val=0.5)
bpy.context.view_layer.update()
_ft = min((him.matrix_world @ him.pose.bones[b].tail).z for b in ("foot_l", "foot_r"))
him.location.z += PH + 0.015 - _ft
bpy.context.view_layer.update()
import leads
leads.finish(him, "him"); leads.clothes_fix(him, "him")   # before the bag is hung on the hand (finish moves the shoulders)
bpy.context.view_layer.update()
hand = him.pose.bones["hand_r"]
hp = him.matrix_world @ hand.tail
bag = box("work_bag", -0.2, 0.2, -0.05, 0.05, -0.3, 0.0, flat("bag_leather", (0.05, 0.035, 0.025), rough=0.45, bump=0.2, bscale=80), bev=0.01)
bag.location = hp + Vector((0, 0, -0.04))
c = bag.constraints.new("CHILD_OF"); c.target = him; c.subtarget = "hand_r"
bpy.context.view_layer.update()
c.inverse_matrix = (him.matrix_world @ hand.matrix).inverted()
for o in him.children_recursive:
    if "casualsuit" in o.name:
        for m in o.data.materials:
            if m and m.use_nodes:
                b = [n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"]
                if b and not b[0].inputs["Base Color"].is_linked: b[0].inputs["Base Color"].default_value = (0.05, 0.065, 0.1, 1)
for o in him.children_recursive:
    if "casualsuit" in o.name:
        for m in o.data.materials:
            if m and m.use_nodes:
                b = [n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"]
                if b and not b[0].inputs["Base Color"].is_linked: b[0].inputs["Base Color"].default_value = (0.05, 0.065, 0.1, 1)
END = os.environ.get("END") == "1"
if END:
    # still 14: the end of the line. Her red crossbody hangs from his hand; the platform lamps going out one by one
    bag.hide_render = True
    M_RED = flat("scarf_red", (0.55, 0.03, 0.04), rough=0.95, bump=0.8, bscale=900)
    hp = him.matrix_world @ hand.tail
    # her small red crossbody hangs from his fist by its thin strap (the director Dec 22: the bag replaces the scarf as her object)
    import bag2, math as _mth
    _Rh = him.matrix_world.to_3x3()
    _yw = _mth.atan2((_Rh @ Vector((1, 0, 0))).y, (_Rh @ Vector((1, 0, 0))).x)
    bag2.make_crossbody(yaw=_yw + _mth.radians(float(os.environ.get("BAGTURN", "-20"))), mode="hang", hook=tuple(hp + Vector((0, 0, -0.012))), name="her_bag_held")
    # sodium light swallows red (the bag read black): a brighter, more saturated red for this shot + a small cool
    # practical spill from the platform sign falling on him and the bag
    _lm = bpy.data.materials.get("bag_leather")
    if _lm:
        for _n in _lm.node_tree.nodes:
            if _n.type == "MIX" and _n.data_type == "RGBA" and _n.blend_type == "MIX":
                _n.inputs[6].default_value = (0.75, 0.02, 0.03, 1); _n.inputs[7].default_value = (0.9, 0.06, 0.07, 1)
    light("POINT", "bag_cool_spill", tuple(hp + Vector((0.35, -0.6, 0.5))), float(os.environ.get("SPILL", "160")), (0.75, 0.85, 1.0), size=0.4)
    try: people.hand_shape(him, "r" if "_r" in hand.name else "l", 0.55)   # fist closed round the strap
    except Exception as _e: print("GRIPSKIP", _e)
    N_OFF = int(os.environ.get("NOFF", "13"))
    order = sorted(range(len(LAMPS)), key=lambda i: -abs(LAMPS[i].location.x))   # far ones out first
    for i in order[:N_OFF]:
        LAMPS[i].hide_render = True
        tb = bpy.data.objects.get("lamp_tube%d" % (i - 9))
        if tb: tb.data.materials.clear(); tb.data.materials.append(flat("lamp_off", (0.08, 0.07, 0.06), rough=0.4))

# ---------- light & atmosphere ----------
world(top=(0.002, 0.003, 0.007), bottom=(0.03, 0.02, 0.015), strength=1.0, fog=float(os.environ.get("FOG", "0.005")), fog_col=(1, 0.8, 0.6))
# beyond the far wall: dark houses with a few lit windows, and a faint city glow low in the sky
M_HOUSE = flat("houses", (0.012, 0.012, 0.015), rough=0.9)
M_WIN = emis("house_window", (1.0, 0.62, 0.3), 0.6)
random.seed(11)
for i in range(18):
    x0 = -30 + i * 3.4 + random.uniform(-0.4, 0.4); h = random.uniform(3.5, 7.5)
    box("house%d" % i, x0, x0 + 3.0, -24, -19, 0.0, h, M_HOUSE)
    for k in range(random.randint(0, 3)):
        wz = random.uniform(1.5, h - 1.0); wx = x0 + random.uniform(0.4, 2.4)
        box("hwin%d_%d" % (i, k), wx, wx + 0.9, -19.02, -18.99, wz, wz + 0.9, M_WIN)
light("AREA", "sky_fill", (0, -2, 12), 25, (0.45, 0.55, 0.8), size=30, rot=(0, 0, 0))

# ---------- camera: high, symmetric, looking along the platform; him small in the centre ----------
cam, cd = camera((-15.0, 1.6, PH + 2.6), (0.0, 1.6, PH + 0.8), lens=float(os.environ.get("LENS", "50")), fstop=8.0)
sc.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in sc.view_settings.bl_rna.properties["view_transform"].enum_items] else sc.view_settings.view_transform

if os.environ.get("SAVEBLEND"):   # anime pipeline: save the built scene, stylize2.py renders it
    os.makedirs(OUT, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "scene.blend")); print("SAVEBLEND", OUT); sys.exit(0)
t0 = time.time()
bpy.ops.render.render(write_still=False)
print("RENDER_SECONDS %.1f" % (time.time() - t0))
img = bpy.data.images["Render Result"]
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "16"
img.save_render(os.path.join(OUT, "beauty.png"), scene=sc)
print("saved beauty")
