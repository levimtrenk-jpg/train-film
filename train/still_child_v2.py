"""Stills 8 and 9: home, the daughter (MODE=steps: first steps, MODE=mark: height mark at about 9). Old header: Morning light, the fixed kitchen angle (used again for the timelapse).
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
MODE = os.environ.get("MODE", "steps")
MARKS = [0.78] if MODE == "steps" else [0.78, 0.86, 0.95, 1.03, 1.1, 1.16, 1.22]
for i, mz in enumerate(MARKS):   # pencil lines with a little date scribble beside each
    box("mark%d" % i, FX + 0.005, FX + 0.07 + 0.008 * (i % 2), FY - 0.0015, FY, mz, mz + 0.003, M_PEN)
    box("date%d" % i, FX + 0.012, FX + 0.05, FY - 0.0015, FY, mz + 0.008, mz + 0.016, flat("pencil_grey%d" % i, (0.35, 0.35, 0.36), rough=0.7))
# old scuffs and a chip on the trim (real imperfections)
for i in range(6):
    z = random.uniform(0.2, 1.6)
    box("scuff%d" % i, FX + 0.01, FX + random.uniform(0.02, 0.06), FY - 0.001, FY, z, z + random.uniform(0.002, 0.006), flat("scuff%d" % i, (0.55, 0.53, 0.5), rough=0.8))

# lived-in wall: a framed picture and the wall clock
try:
    pass  # the empty picture frame read as a black TV; left out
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

# ---------- the family ----------
import leads, people as _pp
if MODE == "steps":
    _pg = float(os.environ.get("PGAP", "0.40")); him, her = couple((-_pg, -0.02, 0.0), math.radians(14), (_pg - 0.02, -0.02, 0.0), math.radians(-14))   # r54: at 0.50 her arms stuck straight out sideways (08b); refs: walking hand in hand, the child arm angles down-out   # side by side, the girl between them   # close enough to reach her (arms were pulled in at 1.8x length)
else:
    him, her = couple((FX + 0.5, FY - 0.36, 0.0), math.radians(-124), (FX - 0.8, FY - 0.65, 0.0), math.radians(55))
for o in her.children_recursive:
    if "sweater" in o.name: recolor(o, (0.55, 0.47, 0.38))
for o in him.children_recursive:
    if "casualsuit" in o.name: recolor(o, (0.16, 0.2, 0.26))
# the daughter: ONE fixed model in every still (girl.py spec: age 8, 1.28 m, 6 heads; the director Dec 24 00:12)
import girl
kid_loc = (-0.02, float(os.environ.get("KIDY", "0.0")), 0.0) if MODE == "steps" else (FX + 0.045, FY - 0.11, 0.0)
kid = girl.make(loc=kid_loc, yaw=math.radians(0))
bpy.context.view_layer.update()
for rig in (him, her):
    rig.location.z -= girl.measure(rig)["floor"]
bpy.context.view_layer.update()
kh = bw(kid, "head")
if MODE == "steps":
    # a walk at home, her between her parents holding both their hands (replaces the toddler's first steps: one girl, one age)
    for s_, par in (("l", None), ("r", None)):
        pass
    for par in (him, her):
        ps = bw(par, "spine_02"); ks = bw(kid, "spine_02")
        toward = (ps - ks); toward.z = 0; toward.normalize()
        ksd = "l" if (bw(kid, "upperarm_l") - ks).dot(toward) > (bw(kid, "upperarm_r") - ks).dot(toward) else "r"
        psd = "l" if (bw(par, "upperarm_l") - ps).dot(-toward) > (bw(par, "upperarm_r") - ps).dot(-toward) else "r"
        ksh = bw(kid, "upperarm_" + ksd)
        psh = bw(par, "upperarm_" + psd)
        # refs (parent and child walking hand in hand, side-by-side photos): the adult arm hangs almost straight, a little out
        # toward the child; the child reaches up and her hand closes round the adult's fingers
        PW = psh + toward * float(os.environ.get("PWOUT", "0.16")) + Vector((0, -0.12, -0.50 - (0.10 if par is him else 0.0)))   # r55: his hand hid behind her (precheck HANDHIDDEN him l behind kid.body) and sat high (0.96 m: her arm went horizontal); r53: further out toward her and a little forward, so the joined hands sit in front of his leg (08b showed her arm ending behind it)
        arm_to(par, psd, PW, ps + Vector((0, 0.4, -0.6)), frac=0.97)
        bpy.context.view_layer.update()
        pw = bw(par, "hand_" + psd); pt = bw(par, "hand_" + psd, tail=True)
        T = pw + (pt - pw) * float(os.environ.get("KHT", "0.55")) - toward * 0.02 + Vector((0, -0.04, 0))   # her hand closes round the middle of his hand (0.9 = past his fingertips: stub)
        arm_to(kid, ksd, T, ks + toward * 0.1 + Vector((0, 0.3, -0.3)), frac=0.97)
        fr = "l" if psd == "r" else "r"
        th = bw(par, "thigh_" + fr); o_ = (th - bw(par, "pelvis")); o_.z = 0; o_.normalize()
        arm_to(par, fr, th + o_ * 0.10 + Vector((0, 0, -0.04)), ps + o_ * 0.3 + Vector((0, 0.5, -0.2)), frac=0.97)   # free arm hangs (0.13 / -0.10 put the hand on her hip, r41)
        print("WALKHANDS", par.name, psd, "kid", ksd, tuple(round(c, 3) for c in T))
    look(him, kh + Vector((0.0, -0.6, 0.15))); look(her, kh + Vector((0.0, -0.6, 0.15)))   # both smile down at her, faces open to the lens (no eyes-shut look)
else:
    # the height mark: she stands back to the frame, he pencils the line on top of her head; her mother watches
    mk = Vector((FX + 0.04, FY - 0.01, girl.measure(kid)["top"] + 0.005))
    arm_to(him, "l", mk + Vector((-0.02, -0.03, 0.0)), bw(him, "spine_02") + Vector((0.3, -0.3, -0.5)))
    bpy.context.view_layer.update()
    tube("pencil", [tuple(bw(him, "hand_l", tail=True)), tuple(mk)], 0.0035, flat("pencil", (0.85, 0.65, 0.12), rough=0.5), res=6)
    look(him, mk); look(her, kh + Vector((0, 0, 0.1)))
    girl.relax_arms(kid, 0.13)   # r41: the clip left her hands clasped over her lap
    # mum stands relaxed, arms hanging naturally (the stand clip left her hands clasped on her belly, r2 09a)
    girl.relax_arms(her, 0.10)   # the shared relaxed arms (r41: her hand sat on her hip)
mid = (bw(him, "head") + bw(her, "head") + bw(kid, "head")) / 3

# ---------- morning light: low warm sun from a window on the right, soft fill ----------
light("SUN", "sun", (0, 0, 10), float(os.environ.get("SUN", "1.4")), (1.0, 0.8, 0.6), size=2.0,
      rot=(math.radians(68), 0, math.radians(float(os.environ.get("SUNZ", "60")))))
light("AREA", "fill", mid + Vector((-0.6, -2.2, 0.4)), float(os.environ.get("FILL", "25")), (1.0, 0.9, 0.8), size=2.0, look=tuple(mid))
c0 = Vector(tuple(float(v) for v in os.environ.get("CAM", "0.25,-3.4,1.05" if MODE == "steps" else "0.55,-2.6,1.05").split(",")))
aim = Vector(tuple(float(v) for v in os.environ.get("AIM", "0.0,0.0,0.82" if MODE == "steps" else "0.85,0.1,1.0").split(",")))
if MODE == "steps" and os.environ.get("KIDLOOKCAM", "0") == "1":   # r20 (his rule: no face-hiding angles): the toddler turns her face toward us
    look(kid, c0.lerp(bw(kid, "head"), float(os.environ.get("KIDLOOKMIX", "0.35"))))
cam, cd = camera(tuple(c0), tuple(aim), lens=float(os.environ.get("LENS", "32")), fstop=2.8, focus=(mid - c0).length)
girl.check(kid, her, him)
render()
