"""Still 5: first dates. They dance in an empty snowy street under a street lamp, warm bokeh behind.
Reference: old-town side street at night after fresh snow: cobbles under thin snow, footprints, iron lamp post,
shop windows lit warm, string of lights across the street, falling flakes. Moving dream camera (35mm, low)."""
import os, math, random
from dreamlib import *  # noqa
random.seed(7)

# ---------- materials ----------
def snow_mat():
    m, nt, b = new_mat("snow")
    b.inputs["Base Color"].default_value = (0.8, 0.82, 0.86, 1); b.inputs["Roughness"].default_value = 0.55
    set_in(b, "Subsurface Weight", 0.4); set_in(b, "Subsurface Radius", (0.6, 0.7, 0.9)); set_in(b, "Subsurface Scale", 0.02)
    set_in(b, "Specular IOR Level", 0.6)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3; nz.inputs["Detail"].default_value = 12
    v = nt.nodes.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = 900
    nt.links.new(tc.outputs["Object"], nz.inputs[0]); nt.links.new(tc.outputs["Object"], v.inputs[0])
    ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "MULTIPLY_ADD"; ad.inputs[1].default_value = 0.15
    nt.links.new(v.outputs["Distance"], ad.inputs[0]); nt.links.new(nz.outputs[0], ad.inputs[2])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; bp.inputs["Distance"].default_value = 0.01
    nt.links.new(ad.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m

def facade(name, col):
    return flat(name, col, rough=0.85, bump=0.4, bscale=25)

def emis(name, col, s):
    m, nt, b = new_mat(name)
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*col, 1); e.inputs[1].default_value = s
    nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs[0])
    return m

M_SNOW = snow_mat()
M_IRON = flat("iron", (0.02, 0.02, 0.022), rough=0.4, metal=0.8, bump=0.1, bscale=200)
M_WARM = emis("window_warm", (1.0, 0.6, 0.28), 0.45)
M_BULB = emis("bulb", (1.0, 0.7, 0.35), 25.0)
M_GLASSL = emis("lamp_glass", (1.0, 0.78, 0.5), 18.0)
M_FRAME = flat("shop_frame", (0.05, 0.09, 0.07), rough=0.5)
M_STONE = facade("stone", (0.32, 0.28, 0.24))
M_PLASTER = [facade("plaster%d" % i, c) for i, c in enumerate([(0.42, 0.33, 0.24), (0.3, 0.24, 0.2), (0.45, 0.42, 0.36), (0.26, 0.28, 0.3)])]

# ---------- street: snowy ground, kerbs, pavements ----------
SW = 7.0           # street width between facades
box("ground", -40, 40, -SW / 2 - 2, SW / 2 + 2, -0.2, 0.0, M_SNOW)
for s in (-1, 1):
    box("kerb%d" % s, -40, 40, s * 2.4 - 0.1, s * 2.4 + 0.1, 0.0, 0.1, M_SNOW, bev=0.03)
    box("pave%d" % s, -40, 40, s * 2.5 if s > 0 else -SW / 2, SW / 2 if s > 0 else -2.5, 0.0, 0.1, M_SNOW)
# footprints in the snow: two trails meeting where they dance, plus older ones
M_PRINT = flat("print", (0.55, 0.58, 0.64), rough=0.6)
def prints(x0, y0, x1, y1, n):
    for k in range(n):
        t = k / n; x = x0 + (x1 - x0) * t; y = y0 + (y1 - y0) * t + (0.09 if k % 2 else -0.09)
        sphere("fp%d_%.1f" % (k, x0), 0.06, (x, y, 0.002), mat=M_PRINT, sub=2, scale=(1.6, 0.8, 0.08))
prints(-9, -1.0, -0.6, -0.2, 18); prints(-9, 0.8, -0.6, 0.3, 18); prints(-4, -2.9, 6, -2.8, 16)

# ---------- facades both sides: stories, windows (some lit), a lit shop front, snow on ledges ----------
x = -30.0
while x < 30:
    wdt = random.uniform(5.0, 8.0)
    for s in (-1, 1):
        y0 = s * SW / 2
        h = random.uniform(9, 15); mp = random.choice(M_PLASTER)
        box("bld%.0f_%d" % (x, s), x, x + wdt, y0, y0 + s * 6, 0, h, mp)
        box("plinth%.0f_%d" % (x, s), x, x + wdt, y0 - s * 0.05, y0 + s * 0.2, 0, 0.9, M_STONE)
        for fl in range(1, int(h / 3.2)):
            for wx in [x + 0.8 + k * 1.6 for k in range(int((wdt - 1.0) / 1.6))]:
                wz = fl * 3.2 + 0.6
                lit = random.random() < 0.35
                box("win%.1f_%d_%d" % (wx, fl, s), wx, wx + 0.9, y0 - s * 0.02, y0 + s * 0.05, wz, wz + 1.5,
                    M_WARM if lit else flat("dark_glass", (0.01, 0.012, 0.016), rough=0.1))
                box("sill%.1f_%d_%d" % (wx, fl, s), wx - 0.06, wx + 0.96, y0 - s * 0.14, y0, wz - 0.06, wz, M_SNOW)
        if random.random() < 0.6:   # shop front at street level
            box("shop%.0f_%d" % (x, s), x + 0.6, x + wdt - 0.6, y0 - s * 0.03, y0 + s * 0.05, 1.0, 2.9, M_WARM)
            box("shopframe%.0f_%d" % (x, s), x + 0.5, x + wdt - 0.5, y0 - s * 0.08, y0 - s * 0.02, 2.9, 3.3, M_FRAME)
            for mx_ in [x + 0.6 + k * 1.2 for k in range(int((wdt - 1.2) / 1.2) + 1)]:
                box("mull%.1f_%d" % (mx_, s), mx_ - 0.04, mx_ + 0.04, y0 - s * 0.07, y0 - s * 0.03, 1.0, 2.9, M_FRAME)
            box("shopsill%.0f_%d" % (x, s), x + 0.5, x + wdt - 0.5, y0 - s * 0.12, y0, 0.9, 1.0, M_FRAME)
    x += wdt

# ---------- iron street lamps; the one above them is the key light ----------
def lamp(lx, ly):
    cyl("lpost%.0f" % lx, 0.06, 3.6, loc=(lx, ly, 1.8), mat=M_IRON, n=16)
    cyl("lbase%.0f" % lx, 0.11, 0.5, loc=(lx, ly, 0.25), mat=M_IRON, n=16)
    box("lhead%.0f" % lx, lx - 0.17, lx + 0.17, ly - 0.17, ly + 0.17, 3.6, 4.1, M_GLASSL)
    box("lcap%.0f" % lx, lx - 0.22, lx + 0.22, ly - 0.22, ly + 0.22, 4.1, 4.18, M_IRON)
    box("lsnow%.0f" % lx, lx - 0.2, lx + 0.2, ly - 0.2, ly + 0.2, 4.18, 4.24, M_SNOW, bev=0.03)
    return light("POINT", "lamp%.0f" % lx, (lx, ly, 3.85), 260, (1.0, 0.66, 0.36), size=0.15)
lamp(0.6, 2.3)
for lx in (-14, -28, 14, 28):
    lamp(lx, 2.3 if lx > 0 else -2.3)
# string of bulbs across the street in the background
for k in range(2):
    xs = -12 - k * 7
    pts = [(xs, -SW / 2, 6.0), (xs, 0, 5.3), (xs, SW / 2, 6.0)]
    tube("wire%d" % k, pts, 0.006, M_IRON, res=10, fillet=1.5)
    for j in range(13):
        t = j / 12; yy = -SW / 2 + SW * t; zz = 6.0 - 0.7 * (1 - (2 * t - 1) ** 2)
        sphere("bulb%d_%d" % (k, j), 0.05, (xs, yy, zz - 0.06), mat=M_BULB, sub=2)

# falling snow flakes (static, defocused by the lens): small white blobs in the air around the camera and couple
M_FLAKE = flat("flake", (0.95, 0.95, 1.0), rough=0.6)
for i in range(1400):
    fx = random.uniform(-14, 6); fy = random.uniform(-3.4, 3.4); fz = random.uniform(0.1, 6)
    sphere("flake%d" % i, random.uniform(0.004, 0.009), (fx, fy, fz), mat=M_FLAKE, sub=1)

# ---------- the couple dancing (slow waltz hold) ----------
him, her = couple((0.0, 0.25, 0.0), math.radians(10), (0.06, -0.27, 0.0), math.radians(190))
bpy.context.view_layer.update()
for rig in (him, her):   # feet on the snow
    fz = min((rig.matrix_world @ rig.pose.bones[b].tail).z for b in ("foot_l", "foot_r"))
    rig.location.z += 0.02 - fz
bpy.context.view_layer.update()
# his right hand on her back, her left hand on his shoulder, the other hands held out together
her_back = bw(her, "spine_02") + (bw(her, "spine_02") - bw(her, "spine_01")).normalized() * 0.02
hb = (her.matrix_world.to_3x3() @ Vector((0, 1, 0))).normalized() * 0.11
arm_to(him, "r", her_back + hb, bw(him, "spine_02") + Vector((0.4, -0.1, -0.3)))
arm_to(her, "l", bw(him, "upperarm_r") + Vector((0, 0, 0.03)), bw(her, "spine_02") + Vector((-0.4, 0.2, -0.3)))
hold = (bw(him, "upperarm_l") + bw(her, "upperarm_r")) / 2 + Vector((0, 0, -0.05))
d = (bw(him, "upperarm_l") - bw(her, "upperarm_r")); side = d.cross(Vector((0, 0, 1))).normalized()
hold = hold + side * 0.28
arm_to(him, "l", hold + Vector((0, 0, 0.0)), bw(him, "spine_02") + side * 0.5 + Vector((0, 0, -0.4)))
arm_to(her, "r", hold + Vector((0, 0, -0.02)), bw(her, "spine_02") + side * 0.5 + Vector((0, 0, -0.4)))
for rig, oth in ((him, her), (her, him)):
    t = link(bpy.data.objects.new(rig.name + "_lk", None)); t.location = bw(oth, "head") + Vector((0, 0, 0.08))
    c = rig.pose.bones["head"].constraints.new("DAMPED_TRACK"); c.target = t; c.track_axis = "TRACK_Y"; c.influence = 0.0
try:
    import hface
    hface.expression(her, hface.SMILE, 0, 1, 400, 401); hface.expression(him, hface.SMILE, 0, 1, 400, 401)
    bpy.context.scene.frame_set(1)
except Exception as e:
    print("face", e)
bpy.context.view_layer.update()
scarf(her)

# ---------- light, haze, camera ----------
world(top=(0.006, 0.008, 0.02), bottom=(0.03, 0.02, 0.015), strength=1.0, fog=float(os.environ.get("FOG", "0.004")), fog_col=(1, 0.85, 0.7))
light("AREA", "moon_fill", (-6, -3, 14), 30, (0.55, 0.65, 0.9), size=12, look=(0, 0, 0))
mid = (bw(him, "head") + bw(her, "head")) / 2
light("AREA", "face_key", mid + Vector((-1.6, -0.9, 0.5)), 14, (1.0, 0.8, 0.6), size=0.8, look=tuple(mid))
cam, cd = camera((3.4, -1.3, 1.25), tuple(mid + Vector((0, 0, -0.35))), lens=float(os.environ.get("LENS", "35")), fstop=2.0,
                 focus=(mid - Vector((3.4, -1.3, 1.25))).length)
render()
