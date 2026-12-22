"""Still 8: home, the first baby. Morning light, the fixed kitchen angle (used again for the timelapse).
He pencils the first height mark on the door frame; she holds the baby (cream knit blanket, tiny red hat: the red echo).
Real room backdrop (Poly Haven interior HDRI, visible), parquet floor, real table, clock and vase models."""
import os, math, random
from dreamlib import *  # noqa
random.seed(8)
world(hdri=os.environ.get("HDRI", "kiara_interior"), hdri_strength=float(os.environ.get("HS", "0.9")), hdri_visible=True,
      rot=math.radians(float(os.environ.get("HROT", "0"))))
M_FL = pbr("parquet", os.environ.get("GTEX", "diagonal_parquet"), size=2.0, bump=0.5)
box("floor", -6, 6, -6, 6, -0.05, 0.0, M_FL)

# ---------- door frame (painted wood trim) with pencil height marks: the timelapse anchor ----------
M_TRIM = flat("trim", (0.84, 0.82, 0.77), rough=0.55, bump=0.25, bscale=120)
FX, FY = 1.0, 0.35
box("frame_post", FX, FX + 0.09, FY, FY + 0.12, 0.0, 2.12, M_TRIM, bev=0.006)
box("frame_post2", FX + 0.95, FX + 1.04, FY, FY + 0.12, 0.0, 2.12, M_TRIM, bev=0.006)
box("frame_top", FX, FX + 1.04, FY, FY + 0.12, 2.12, 2.24, M_TRIM, bev=0.006)
M_WALL = flat("wall", (0.5, 0.44, 0.36), rough=0.85, bump=0.35, bscale=60)
box("wall_l", FX - 2.2, FX, FY + 0.06, FY + 0.16, 0.0, 2.7, M_WALL)
box("wall_top", FX, FX + 1.04, FY + 0.06, FY + 0.16, 2.24, 2.7, M_WALL)
M_PEN = flat("pencil_mark", (0.12, 0.12, 0.13), rough=0.7)
MARK_Z = float(os.environ.get("MARKZ", "0.86"))
box("mark1", FX + 0.005, FX + 0.075, FY - 0.0015, FY, MARK_Z, MARK_Z + 0.003, M_PEN)
# old scuffs and a chip on the trim (real imperfections)
for i in range(6):
    z = random.uniform(0.2, 1.6)
    box("scuff%d" % i, FX + 0.01, FX + random.uniform(0.02, 0.06), FY - 0.001, FY, z, z + random.uniform(0.002, 0.006), flat("scuff%d" % i, (0.55, 0.53, 0.5), rough=0.8))

# lived-in wall: a framed picture and the wall clock
try:
    pf = import_gltf("hanging_picture_frame_01"); pf.location = (-0.35, FY + 0.05, 1.55); pf.rotation_euler = (0, 0, 0)
    wc = import_gltf("wall_clock"); wc.location = (0.45, FY + 0.05, 1.95); wc.rotation_euler = (0, 0, 0)
except Exception as e:
    print("NOWALLDECO", e)
# ---------- furniture: real models ----------
t = import_gltf("dining_table"); t.location = (-1.25, 1.1, 0.0); t.rotation_euler = (0, 0, math.radians(8))
bpy.context.view_layer.update()
top = max((t.matrix_world @ Vector(c)).z for c in t.bound_box)
ck = import_gltf("alarm_clock_01"); ck.location = (-1.05, 0.85, top); ck.rotation_euler = (0, 0, math.radians(200))
vs = import_gltf("ceramic_vase_01"); vs.location = (-1.6, 1.25, top)
try:
    rc = import_gltf("Rockingchair_01"); rc.location = (-2.0, 0.2, 0.0); rc.rotation_euler = (0, 0, math.radians(60))
except Exception as e:
    print("NOCHAIR", e)

# ---------- the couple ----------
him, her = couple((0.78, 0.0, 0.0), math.radians(-70), (-0.1, -0.15, 0.0), math.radians(-12))
for rig in (him, her):
    fz = min((rig.matrix_world @ rig.pose.bones[b].tail).z for b in ("foot_l", "foot_r"))
    rig.location.z += 0.02 - fz
bpy.context.view_layer.update()
for o in her.children_recursive:
    if "sweater" in o.name: recolor(o, (0.55, 0.47, 0.38))
for o in him.children_recursive:
    if "casualsuit" in o.name: recolor(o, (0.16, 0.2, 0.26))

# baby bundle in her arms: cream knit blanket, small face, tiny red knit hat
M_KNIT = flat("blanket", (0.86, 0.82, 0.72), rough=0.95, bump=0.6, bscale=700)
M_SKIN = flat("baby_skin", (0.86, 0.6, 0.5), rough=0.5)
M_HAT = red_wool() if "red_wool" in globals() else flat("hat", (0.45, 0.02, 0.03), rough=0.95, bump=0.6, bscale=700)
R3 = her.matrix_world.to_3x3()
bc = bw(her, "spine_03") + R3 @ Vector((0.03, -0.17, -0.05))
side = R3 @ Vector((1, 0, 0))
bundle = sphere("bundle", 0.15, tuple(bc), mat=M_KNIT, sub=4, scale=(1.0, 0.8, 0.7))
_tx = bpy.data.textures.new("lumps", "CLOUDS"); _tx.noise_scale = 0.05
_dm = bundle.modifiers.new("lumps", "DISPLACE"); _dm.texture = _tx; _dm.strength = 0.025
bundle.rotation_euler = (0, math.radians(-25), math.atan2(side.y, side.x))
head_c = bc + side * 0.12 + Vector((0, 0.02, 0.08))
sphere("baby_head", 0.055, tuple(head_c), mat=M_SKIN, sub=3, scale=(1.0, 0.95, 1.05))
sphere("baby_hat", 0.058, tuple(head_c + side * 0.018 + Vector((0, 0.006, 0.018))), mat=M_HAT, sub=3, scale=(1.0, 1.0, 0.8))
sphere("fold", 0.07, tuple(head_c - side * 0.05 + Vector((0, -0.04, -0.03))), mat=M_KNIT, sub=2, scale=(1.4, 0.5, 0.6))
arm_to(her, "r", bc + side * 0.12 + Vector((0, 0.02, -0.05)), bw(her, "spine_02") + R3 @ Vector((0.5, 0.2, -0.5)))
arm_to(her, "l", bc - side * 0.08 + Vector((0, -0.04, -0.06)), bw(her, "spine_02") + R3 @ Vector((-0.5, 0.2, -0.5)))

# him: pencil on the frame at the first mark, looking back at them
mk = Vector((FX + 0.04, FY - 0.01, MARK_Z))
arm_to(him, "l", mk + Vector((-0.03, -0.03, -0.01)), bw(him, "spine_02") + Vector((0.3, -0.3, -0.5)))
bpy.context.view_layer.update()
_hp = bw(him, "hand_l", tail=True)
tube("pencil", [tuple(_hp), tuple(mk)], 0.0035, flat("pencil", (0.85, 0.65, 0.12), rough=0.5), res=6)
look(him, head_c + Vector((0, 0, 0.12)))
scarf_on = os.environ.get("SCARF", "0") == "1"
if scarf_on:
    scarf(her)

# ---------- morning light: low warm sun from a window on the right, soft fill ----------
light("SUN", "sun", (0, 0, 10), float(os.environ.get("SUN", "1.4")), (1.0, 0.8, 0.6), size=2.0,
      rot=(math.radians(68), 0, math.radians(float(os.environ.get("SUNZ", "60")))))
mid = (bw(him, "head") + bw(her, "head")) / 2
light("AREA", "fill", mid + Vector((-0.6, -2.2, 0.4)), float(os.environ.get("FILL", "25")), (1.0, 0.9, 0.8), size=2.0, look=tuple(mid))
c0 = Vector(tuple(float(v) for v in os.environ.get("CAM", "0.15,-3.2,1.5").split(",")))
aim = Vector(tuple(float(v) for v in os.environ.get("AIM", "0.35,0.2,1.1").split(",")))
cam, cd = camera(tuple(c0), tuple(aim), lens=float(os.environ.get("LENS", "32")), fstop=2.8, focus=(mid - c0).length)
render()
