"""Still 6: the proposal. A park bench at golden hour; he holds out an old wooden ring box, she covers her mouth.
Reference: city park in autumn, low sun through trees, gravel path, cast-iron bench with wooden slats,
fallen leaves, warm rim light. Low angle on her (camera language v3)."""
import os, math, random
from dreamlib import *  # noqa
random.seed(3)

M_GRASS = flat("grass", (0.12, 0.16, 0.05), rough=0.9, bump=0.5, bscale=200)
M_GRAVEL = flat("gravel", (0.36, 0.31, 0.25), rough=0.9, bump=0.8, bscale=120)
M_WOOD = flat("bench_wood", (0.3, 0.17, 0.08), rough=0.6, bump=0.3, bscale=60)
M_IRON = flat("bench_iron", (0.03, 0.035, 0.03), rough=0.45, metal=0.7)
M_BARK = flat("bark", (0.12, 0.09, 0.07), rough=0.95, bump=0.8, bscale=30)
LEAF = [flat("leaf%d" % i, c, rough=0.6) for i, c in enumerate([(0.55, 0.22, 0.03), (0.62, 0.38, 0.05), (0.4, 0.08, 0.03), (0.3, 0.28, 0.06)])]
M_FOL = [flat("foliage%d" % i, c, rough=0.7, trans=0.25) for i, c in enumerate([(0.55, 0.3, 0.05), (0.4, 0.3, 0.06), (0.6, 0.18, 0.04)])]

box("lawn", -30, 30, -30, 30, -0.1, 0.0, M_GRASS)
box("path", -30, 30, -1.6, 0.4, 0.0, 0.01, M_GRAVEL)
# bench: cast iron sides, 5 seat slats + 3 back slats, worn varnish
BX, BY = 0.0, 0.85
for k in range(5):
    box("seat%d" % k, BX - 0.9, BX + 0.9, BY - 0.22 + k * 0.095, BY - 0.15 + k * 0.095, 0.43, 0.46, M_WOOD, bev=0.006)
for k in range(3):
    box("back%d" % k, BX - 0.9, BX + 0.9, BY + 0.3 + k * 0.02, BY + 0.33 + k * 0.02, 0.58 + k * 0.13, 0.67 + k * 0.13, M_WOOD, bev=0.006)
for sx in (-0.82, 0.82):
    tube("bside%.1f" % sx, [(BX + sx, BY - 0.25, 0.0), (BX + sx, BY - 0.2, 0.43), (BX + sx, BY + 0.25, 0.43), (BX + sx, BY + 0.34, 0.95)], 0.025, M_IRON, res=6, fillet=0.05)
    tube("bleg%.1f" % sx, [(BX + sx, BY + 0.25, 0.43), (BX + sx, BY + 0.28, 0.0)], 0.022, M_IRON, res=6)
    tube("barm%.1f" % sx, [(BX + sx, BY - 0.25, 0.65), (BX + sx, BY + 0.25, 0.65)], 0.022, M_IRON, res=6)
# trees with autumn crowns, lamp posts, leaves on the ground
for i in range(16):
    tx, ty = random.uniform(-25, 25), random.uniform(3, 25)
    if (abs(tx) < 3 and ty < 6) or (tx < 0 and ty < 14): continue
    h = random.uniform(4, 7)
    cyl("trunk%d" % i, 0.18, h, loc=(tx, ty, h / 2), mat=M_BARK, n=12)
    for k in range(5):
        sphere("crown%d_%d" % (i, k), random.uniform(1.2, 2.0), (tx + random.uniform(-1, 1), ty + random.uniform(-1, 1), h + random.uniform(-0.3, 1.2)), mat=random.choice(M_FOL), sub=2)
for i in range(900):
    lx, ly = random.uniform(-6, 6), random.uniform(-3, 4)
    o = box("leafg%d" % i, -0.03, 0.03, -0.018, 0.018, 0.0, 0.002, random.choice(LEAF))
    o.location = (lx, ly, 0.012 + random.uniform(0, 0.01)); o.rotation_euler = (random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3), random.uniform(0, 6.3))
for k in range(3):
    o = box("leafb%d" % k, -0.03, 0.03, -0.018, 0.018, 0.0, 0.002, LEAF[k])
    o.location = (BX - 0.5 + k * 0.35, BY - 0.1, 0.462); o.rotation_euler = (0, 0, k)

# ---------- the couple on the bench ----------
people.POSES["sit"] = ("13_01.bvh", 2100)
him, her = couple((BX - 0.32, BY + 0.0, -0.08), math.radians(-25), (BX + 0.34, BY + 0.0, -0.06), math.radians(25), him_pose="sit", her_pose="sit")
for r, pz in ((him, 0.58), (her, 0.575)):
    r.location.z += pz - bw(r, "pelvis").z
bpy.context.view_layer.update()
for rig, sx in ((him, -1), (her, 1)):
    for s_, lx in (("l", 0.12), ("r", -0.12)):
        ft = rig.matrix_world @ Vector((lx, -0.48, 0.0)); ft.z = 0.075
        people.reach(rig, "calf_" + s_, ft, chain=2, pole=rig.matrix_world @ Vector((lx * 1.6, -1.5, 0.7)))
bpy.context.view_layer.update()
# he holds the open box toward her with both hands; she covers her mouth with both hands
box_c = (bw(him, "spine_03") + bw(her, "spine_03")) / 2 + Vector((0, -0.28, -0.12))
M_BOXW = flat("ring_box", (0.28, 0.15, 0.07), rough=0.45, bump=0.25, bscale=200)
M_VEL = flat("velvet", (0.1, 0.02, 0.03), rough=0.95)
M_GOLD = flat("gold", (1.0, 0.75, 0.35), rough=0.18, metal=1.0)
bx_ = box("ringbox", -0.035, 0.035, -0.03, 0.03, 0.0, 0.035, M_BOXW, bev=0.004); bx_.location = box_c
lid_ = box("ringbox_lid", -0.035, 0.035, -0.004, 0.0, 0.0, 0.06, M_BOXW, bev=0.003); lid_.location = box_c + Vector((0, 0.03, 0.035)); lid_.rotation_euler = (math.radians(-15), 0, 0)
box("velvet", -0.03, 0.03, -0.025, 0.025, 0.033, 0.037, M_VEL).location = box_c
ring = bpy.data.objects.new("ring", None)
cyl("ring_band", 0.009, 0.003, loc=tuple(box_c + Vector((0, 0, 0.045))), mat=M_GOLD, n=24, rot=(math.radians(80), 0, 0))
sphere("ring_stone", 0.004, tuple(box_c + Vector((0, 0, 0.056))), mat=flat("stone", (0.9, 0.9, 1.0), rough=0.0, trans=1.0, ior=2.4), sub=2)
arm_to(him, "r", box_c + Vector((0.05, 0.0, -0.01)), bw(him, "spine_02") + Vector((0.1, 0.5, -0.4)))
arm_to(him, "l", box_c + Vector((-0.05, 0.0, -0.01)), bw(him, "spine_02") + Vector((-0.5, 0.2, -0.4)))
mouth = bw(her, "head") + (her.matrix_world.to_3x3() @ Vector((0, -0.11, -0.01)))
arm_to(her, "l", mouth + Vector((-0.03, 0, -0.06)), bw(her, "spine_02") + Vector((-0.4, -0.2, -0.5)))
arm_to(her, "r", mouth + Vector((0.03, 0, -0.08)), bw(her, "spine_02") + Vector((0.4, -0.2, -0.5)))
try:
    import hface
    hface.expression(him, hface.SMILE, 0, 1, 400, 401); bpy.context.scene.frame_set(1)
except Exception as e:
    print("face", e)
look(him, bw(her, "head") + Vector((0, 0, 0.08))); look(her, bw(him, "head") + Vector((0, 0, 0.08)))
bpy.context.view_layer.update()
_sf = scarf(her, lens=(0.36, 0.3), lean=0.1)
print("SCARF_Z0", zmin(_sf))
if os.environ.get("SIM", "0") == "1": sim_scarf(_sf, her)
print("SCARF_Z1", zmin(_sf), sc.frame_current, sc.frame_end)

# ---------- golden hour: low warm sun from behind-left (rim), sky fill ----------
world(top=(0.25, 0.32, 0.45), bottom=(0.8, 0.55, 0.3), strength=1.6, fog=0.0, fog_col=(1, 0.85, 0.6))
sun = light("SUN", "sun", (0, 0, 10), 5.0, (1.0, 0.72, 0.42), size=1.5, rot=(math.radians(74), 0, math.radians(240)))
mid = (bw(him, "head") + bw(her, "head")) / 2
light("AREA", "bounce", mid + Vector((0.3, -1.6, -0.6)), 45, (1.0, 0.85, 0.7), size=1.5, look=tuple(mid))
c0 = Vector((0.55, -1.75, 0.62))
cam, cd = camera(tuple(c0), tuple(mid + Vector((0, 0, -0.15))), lens=float(os.environ.get("LENS", "40")), fstop=2.2, focus=(mid - c0).length)
render()
