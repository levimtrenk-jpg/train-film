"""Still 6: the proposal, golden hour in an autumn park. Real sky + park backdrop (Poly Haven HDRI, visible),
a real painted park bench model, grass/leaf ground. He holds out an old wooden ring box, she covers her mouth."""
import os, math, random
from dreamlib import *  # noqa
random.seed(3)
HDRI = os.environ.get("HDRI", "autumn_park")
world(hdri=HDRI, hdri_strength=float(os.environ.get("HS", "1.0")), hdri_visible=True, rot=math.radians(float(os.environ.get("HROT", "0"))))

# ground: grass with fallen leaves, fading into the backdrop
M_G = pbr("ground", os.environ.get("GTEX", "brown_mud_leaves_01"), size=2.0, bump=0.8)
g = box("ground", -8, 8, -8, 8, -0.05, 0.0, M_G)
LEAF = [flat("leaf%d" % i, c, rough=0.6) for i, c in enumerate([(0.55, 0.22, 0.03), (0.62, 0.38, 0.05), (0.4, 0.08, 0.03), (0.3, 0.28, 0.06)])]
# leaves as real leaf outlines (coord. r55: the 6x3.6 cm boxes read as paper rectangles, 06b): a pointed oval with a
# stem notch, a slight curl, different sizes; one shared mesh per colour
import bmesh as _bml
def _leaf_mesh(nm, mat, n=14, L=0.055, W=0.032):
    bm = _bml.new(); vs = []
    for k in range(n):
        t = 2 * math.pi * k / n; x = math.cos(t) * L * 0.5; y = math.sin(t) * W * 0.5 * (1 - 0.55 * max(0.0, math.cos(t)) ** 3)   # tip narrows
        vs.append(bm.verts.new((x, y, 0.004 * (x / (L * 0.5)) ** 2)))
    bm.faces.new(vs); me = bpy.data.meshes.new(nm); bm.to_mesh(me); bm.free(); me.materials.append(mat); return me
_LM = [_leaf_mesh("leafmesh%d" % i, m) for i, m in enumerate(LEAF)]
for i in range(500):
    o = bpy.data.objects.new("leafg%d" % i, random.choice(_LM)); bpy.context.scene.collection.objects.link(o)
    _sc = random.uniform(0.6, 1.25); o.scale = (_sc, _sc, 1)
    o.location = (random.uniform(-3, 3), random.uniform(-2.5, 2.5), 0.004); o.rotation_euler = (random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3), random.uniform(0, 6.3))

if os.environ.get("BENCH", "park") == "park":
    bench = park_bench(seat_h=0.45)   # 6: the Poly Haven bench read as a church pew
else:
    bench = import_gltf("painted_wooden_bench"); bench.scale = (1.2, 0.85, 0.7)     # real seat height ~0.46 m
BY = 0.0
bench.rotation_euler = (0, 0, math.radians(float(os.environ.get("BROT", "0"))))
bpy.context.view_layer.update()

# ---------- the couple on the bench ----------
people.POSES["sit"] = ("13_01.bvh", 2100)
SEAT = float(os.environ.get("SEATZ", "0.45"))
SEAT = float(os.environ.get("SEATZ", "0.55"))
him, her = couple((-0.18, float(os.environ.get("HIMY", "-0.95")), 0.0), math.radians(180), (0.0, BY + 0.0, -0.06), math.radians(8), him_pose="stand", her_pose="sit")
r = her; r.location.z += SEAT + 0.13 - bw(r, "pelvis").z
bpy.context.view_layer.update()
for s_, lx in (("l", 0.12), ("r", -0.12)):
    ft = her.matrix_world @ Vector((lx, -0.42, 0.0)); ft.z = 0.075
    people.reach(her, "calf_" + s_, ft, chain=2, pole=her.matrix_world @ Vector((lx * 1.6, -1.5, 0.7)))
# him down on one knee: left foot planted forward (knee up), right knee on the ground
him.location.z -= float(os.environ.get("KNEEDROP", "0.44"))
bpy.context.view_layer.update()
M = him.matrix_world
fl = M @ Vector((0.14, -0.30, 0.0)); fl.z = 0.075
people.reach(him, "calf_l", fl, chain=2, pole=M @ Vector((0.2, -1.5, 1.0)))
fr = M @ Vector((-0.12, 0.42, 0.0)); fr.z = 0.09
people.reach(him, "calf_r", fr, chain=2, pole=M @ Vector((-0.15, -1.5, -0.4)))
bpy.context.view_layer.update()
# the ring box held out toward her, both his hands under it
box_c = bw(him, "spine_03") + (M.to_3x3() @ Vector((0.0, -0.32, -0.05)))
M_BOXW = flat("ring_box", (0.28, 0.15, 0.07), rough=0.45, bump=0.25, bscale=200)
M_VEL = flat("velvet", (0.1, 0.02, 0.03), rough=0.95)
M_GOLD = flat("gold", (1.0, 0.75, 0.35), rough=0.18, metal=1.0)
RB = float(os.environ.get("RB", "1.25"))   # 6b: 1.7 made the open lid a big board; ring box at a size that reads in the wide frame (real box ~6 cm)
bx_ = box("ringbox", -0.035 * RB, 0.035 * RB, -0.03 * RB, 0.03 * RB, 0.0, 0.035 * RB, M_BOXW, bev=0.004); bx_.location = box_c
lid_ = box("ringbox_lid", -0.035 * RB, 0.035 * RB, -0.004, 0.0, 0.0, 0.06 * RB, M_BOXW, bev=0.003); lid_.location = box_c + Vector((0, -0.03 * RB, 0.035 * RB)); lid_.rotation_euler = (math.radians(25), 0, 0)
box("velvet", -0.03 * RB, 0.03 * RB, -0.025 * RB, 0.025 * RB, 0.033 * RB, 0.037 * RB, M_VEL).location = box_c
cyl("ring_band", 0.011, 0.0035, loc=tuple(box_c + Vector((0, 0, 0.037 * RB + 0.01))), mat=M_GOLD, n=24, rot=(math.radians(80), 0, 0))
sphere("ring_stone", 0.005, tuple(box_c + Vector((0, 0, 0.037 * RB + 0.022))), mat=flat("stone", (0.9, 0.9, 1.0), rough=0.0, trans=1.0, ior=2.4), sub=2)
arm_to(him, "r", box_c + Vector((0.035 * RB + 0.014, 0.0, -0.022)), bw(him, "spine_02") + Vector((0.5, 0.2, -0.5)))
arm_to(him, "l", box_c + Vector((-0.035 * RB - 0.014, 0.0, -0.022)), bw(him, "spine_02") + Vector((-0.5, 0.2, -0.5)))
chest = bw(her, "spine_03") + (her.matrix_world.to_3x3() @ Vector((0.0, -0.13, 0.02)))
if os.environ.get("HMOUTH", "1") == "1":
    # the director's spec: both hands come up to her mouth (one over the other, fingertips below the nose, face still readable)
    _HR = her.matrix_world.to_3x3()
    _mo = bw(her, "head") + _HR @ Vector((0.0, -0.12, -0.07))
    arm_to(her, "l", _mo + _HR @ Vector((0.03, -0.01, -0.025)), bw(her, "spine_02") + _HR @ Vector((0.45, -0.2, -0.5)))
    arm_to(her, "r", _mo + _HR @ Vector((-0.03, -0.03, 0.0)), bw(her, "spine_02") + _HR @ Vector((-0.45, -0.2, -0.5)))
    for _sd in ("l", "r"): people.hand_shape(her, _sd, 0.25)
else:
    arm_to(her, "l", chest, bw(her, "spine_02") + Vector((-0.5, -0.2, -0.6)))   # one hand on her heart, face free
    arm_to(her, "r", bw(her, "thigh_r") + (her.matrix_world.to_3x3() @ Vector((0.0, -0.18, 0.12))), bw(her, "spine_02") + Vector((0.5, -0.2, -0.6)))
look(him, bw(her, "head") + Vector((0, 0, 0.08))); look(her, bw(him, "head"))
import leads as _ld6; _ld6.slit_fill(her)   # 6b: skin showed through holes at her waist
# the director Dec 22: the scarf is gone; her object is the small red crossbody bag
if os.environ.get("SCARFC", "0") == "1":
    scarf_cloth(her) if os.environ.get("SCARFC", "1") == "1" else scarf(her, lens=(0.36, 0.3), lean=0.1)
elif os.environ.get("BAGSIDE", "1") == "1":
    import bag2; bag2.beside(her, side=float(os.environ.get("BAGS", "-1")))


# ---------- light: warm low sun from behind them (rim), soft bounce on the faces ----------
sun = light("SUN", "sun", (0, 0, 10), float(os.environ.get("SUN", "3.5")), (1.0, 0.72, 0.45), size=1.0,
            rot=(math.radians(78), 0, math.radians(float(os.environ.get("SUNZ", "200")))))
mid = (bw(him, "head") + bw(her, "head")) / 2
light("AREA", "bounce", mid + Vector((0.2, -1.8, -0.3)), 30, (1.0, 0.88, 0.75), size=1.8, look=tuple(mid))
c0 = mid + Vector(tuple(float(v) for v in os.environ.get("CAM", "1.9,-1.4,-0.15").split(",")))
cam, cd = camera(tuple(c0), tuple(mid + Vector((0, 0, -0.18))), lens=float(os.environ.get("LENS", "45")), fstop=2.0, focus=(mid - c0).length)
render()
