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
    him, her = couple((0.36, -0.12, 0.0), math.radians(-60), (-0.38, -0.32, 0.0), math.radians(40))   # close enough to reach her (arms were pulled in at 1.8x length)
else:
    him, her = couple((FX + 0.5, FY - 0.36, 0.0), math.radians(-124), (FX - 0.8, FY - 0.65, 0.0), math.radians(55))
for o in her.children_recursive:
    if "sweater" in o.name: recolor(o, (0.55, 0.47, 0.38))
for o in him.children_recursive:
    if "casualsuit" in o.name: recolor(o, (0.16, 0.2, 0.26))
# the daughter: the same face family as her mother, child proportions (small body, larger head, short neck)
KS, HS_, HAIRL = (0.5, 1.22, 0.16) if MODE == "steps" else (0.76, 1.0, 0.26)
os.environ["HAIRLEN"] = str(HAIRL)
kid_loc = (0.05, -0.25, 0.0) if MODE == "steps" else (FX + 0.045, FY - 0.11, 0.0)
kid_yaw = math.radians(-35) if MODE == "steps" else math.radians(0)
kid = _pp.person("girl", loc=kid_loc, yaw=kid_yaw, pose="stand", suffix="kid", scale=1.0, val=0.58, tint=(1.0, 0.97, 0.92))
bpy.context.view_layer.update()
print("KIDPARTS", [o.name for o in kid.children_recursive])
_kbody = [o for o in kid.children_recursive if o.name.endswith(".body")][0]
leads.skin_polish(_kbody)
_keye = [o for o in kid.children_recursive if o.name.endswith("high-poly")]
if _keye: leads.new_eyes(kid, _keye[0], iris=(0.035, 0.02, 0.009), iris2=(0.15, 0.085, 0.035))   # her mother's brown eyes
for o in kid.children_recursive:
    n = o.name.lower()
    if o.type != "MESH" or ".body" in n or "eye" in n or "hair" in n or "brow" in n or "lash" in n or "teeth" in n or "tongue" in n: continue
    if any(k in n for k in ("shoe", "boot", "sneaker")): recolor(o, (0.5, 0.03, 0.04))
    elif any(k in n for k in ("pant", "jean", "trouser", "short", "skirt", "legging")): recolor(o, (0.86, 0.84, 0.8))
    else: recolor(o, (0.5, 0.03, 0.04))       # the little red sweater-dress
LEG = 0.82 if MODE == "steps" else 1.0
_sc = {"head": (HS_, HS_, HS_), "neck_01": (1.0, 0.8, 1.0), "thigh_l": (1.08, LEG, 1.08), "thigh_r": (1.08, LEG, 1.08)}
for bn in kid.pose.bones.keys():
    if "breast" in bn.lower(): _sc[bn] = (0.3, 0.3, 0.3)
print("KIDBONES", [b for b in kid.pose.bones.keys() if "breast" in b.lower()])
for bn, sc_ in _sc.items():
    pb = kid.pose.bones.get(bn)
    if not pb: continue
    pb.scale = sc_
    for fr in (0, 1, 60, 200): pb.keyframe_insert("scale", frame=fr)
# ---- age proportions (the director Dec 23 00:45: 'the girl looks 30: long legs, tiny body, odd head'). Refs: child growth / figure-drawing
# proportion charts: ~1.5 y = 4 heads tall, legs ~40 % of height, chubby limbs, short neck; ~9 y = 6 heads, legs ~47 %.
def _measure():
    bpy.context.view_layer.update(); dg_ = bpy.context.evaluated_depsgraph_get(); kb_ = [o for o in kid.children_recursive if o.name.endswith(".body")][0]
    ke_ = kb_.evaluated_get(dg_); km_ = ke_.to_mesh(); Z = np.array([(ke_.matrix_world @ v.co).z for v in km_.vertices]); ke_.to_mesh_clear()
    gi = kb_.vertex_groups.get("head"); 
    hz = np.array([(ke_.matrix_world @ kb_.data.vertices[i].co).z for i in range(0)])
    H = Z.max() - Z.min(); top = Z.max()
    neck = (kid.matrix_world @ kid.pose.bones["head"].head).z            # head bone root = base of the skull / jaw line
    head_h = (top - neck) * 1.15                                        # chin sits a little below the head bone root
    hip = (kid.matrix_world @ kid.pose.bones["thigh_l"].head).z - Z.min()
    return H, head_h, hip
import numpy as np
HEADS = 4.0 if MODE == "steps" else float(os.environ.get("MARKHEADS", "5.4")); LEGF = 0.40 if MODE == "steps" else 0.47
hs, ls = 1.0, 1.0
for it in range(4):
    H, hh, hip = _measure()
    hs *= ((H / HEADS) / hh) ** 0.9; ls *= (LEGF / (hip / H)) ** 0.9
    hs = max(0.8, min(hs, float(os.environ.get("HSCAP", "1.85"))))   # 2.2 made a balloon head that read older (r1-08b); ls = max(0.55, min(ls, 1.2))
    for bn, v in (("head", (hs, hs, hs)), ("neck_01", (1.0, 0.6 if MODE == "steps" else 0.8, 1.0)),
                  ("thigh_l", (1.15 if MODE == "steps" else 1.05, ls, 1.15 if MODE == "steps" else 1.05)), ("thigh_r", (1.15 if MODE == "steps" else 1.05, ls, 1.15 if MODE == "steps" else 1.05)),
                  ("calf_l", (1.1, ls, 1.1)), ("calf_r", (1.1, ls, 1.1)),
                  ("upperarm_l", (1.15 if MODE == "steps" else 1.0, 0.85 if MODE == "steps" else 0.95, 1.15 if MODE == "steps" else 1.0)),
                  ("upperarm_r", (1.15 if MODE == "steps" else 1.0, 0.85 if MODE == "steps" else 0.95, 1.15 if MODE == "steps" else 1.0)),
                  ("spine_01", (1.12 if MODE == "steps" else 1.0, 1.0, 1.12 if MODE == "steps" else 1.0))):
        pb = kid.pose.bones.get(bn)
        if pb:
            pb.scale = v
            for fr in (0, 1, 60, 200): pb.keyframe_insert("scale", frame=fr)
    print("KIDPROP it", it, "heads", round(H / hh, 2), "->", HEADS, "legs", round(hip / H, 2), "->", LEGF, "hs", round(hs, 2), "ls", round(ls, 2))
for o in kid.children_recursive:
    if "sweater" in o.name: recolor(o, (0.5, 0.03, 0.04))       # the little red dress
    if "pants" in o.name: recolor(o, (0.86, 0.84, 0.8))         # white tights
    if "shoe" in o.name: recolor(o, (0.5, 0.03, 0.04))
bpy.context.view_layer.update()
# real child height: measure after all the bone scaling and fit the whole rig to it
bpy.context.view_layer.update()
_kb = [o for o in kid.children_recursive if o.name.endswith(".body")][0]
_dg = bpy.context.evaluated_depsgraph_get(); _ke = _kb.evaluated_get(_dg); _km = _ke.to_mesh()
_zs = [(_ke.matrix_world @ v.co).z for v in _km.vertices]; _ke.to_mesh_clear()
KH = float(os.environ.get("KIDH", "0.84" if MODE == "steps" else "1.33"))
_f = KH / (max(_zs) - min(_zs)); kid.scale = tuple(c * _f for c in kid.scale)
print("KIDHEIGHT", max(_zs) - min(_zs), "->", KH)
for _o in (her,):
    for _c in _o.children_recursive:
        for _m in getattr(_c, "modifiers", []):
            if _m.name == "hem_over_pants": _m.offset = 0.009
for _c in kid.children_recursive:
    for _m in getattr(_c, "modifiers", []):
        if _m.name == "hem_over_pants": _m.offset = 0.009
bpy.context.view_layer.update()
for rig in (him, her, kid):
    fz = min((rig.matrix_world @ rig.pose.bones[b].tail).z for b in ("foot_l", "foot_r"))
    rig.location.z += 0.02 - fz
bpy.context.view_layer.update()
kh = bw(kid, "head")
if MODE == "steps":
    # first steps (refs: toddlers' first steps photos/clips): the toddler walks with arms raised out to the sides at shoulder
    # height ('high guard' balance), mum reaches both hands toward her, dad just let go and spots her from behind, hands low and open
    toher = (bw(her, "spine_02") - kh); toher.z = 0; toher.normalize()
    side = toher.cross(Vector((0, 0, 1))).normalized()
    for s_, sx in (("l", 1), ("r", -1)):
        sh_ = bw(kid, "upperarm_" + s_)
        _ka = float(os.environ.get("KIDARM", "0.24"))   # r20: the age-3 body has shorter arms; 0.24 out pulled the hands back to her face
        arm_to(kid, s_, sh_ + side * (sx * _ka * (1 if (sh_ - kh).dot(side) * sx >= 0 else -1)) + Vector((0, 0, float(os.environ.get("KIDARMZ", "0.02")))) + toher * 0.04, bw(kid, "spine_02") + Vector((0, 0, -0.3)), frac=float(os.environ.get("KIDARMF", "0.82")))
    bpy.context.view_layer.update()
    for s_, sx in (("l", 1), ("r", -1)):
        sp_ = bw(kid, "spine_02"); tgt = sp_ - toher * 0.12 + side * (0.13 if (bw(him, "upperarm_" + s_) - bw(him, "spine_02")).dot(side) >= 0 else -0.13)
        arm_to(him, s_, tgt, bw(him, "spine_02") + Vector((0.0, 0.0, -0.6)))
        mt = kh + toher * 0.22 + side * (0.12 if (bw(her, "upperarm_" + s_) - bw(her, "spine_02")).dot(side) >= 0 else -0.12) + Vector((0, 0, -0.05))
        if os.environ.get("MUMHANDS", "0") == "1":   # r20 (toddler rebuilt at 3, shorter): mum's hand landed on her face. First-steps refs: mum holds the toddler's raised hands
            _kh = [bw(kid, "hand_" + k_) for k_ in ("l", "r")]; _mine = (bw(her, "upperarm_" + s_) - bw(her, "spine_02")).dot(side)
            _pick = max(_kh, key=lambda h_: (h_ - kh).dot(side) * (1 if _mine >= 0 else -1))
            mt = bw(kid, "spine_03") + side * (0.085 if _mine >= 0 else -0.085) + toher * 0.02   # hold her under the arms (first-steps support refs)
        arm_to(her, s_, mt, bw(her, "spine_02") + Vector((0, 0, -0.6)))
    look(him, kh); look(her, kh + Vector((0, 0, 0.05)))
else:
    # the height mark: she stands back to the frame, he pencils the line on top of her head; her mother watches
    mk = Vector((FX + 0.04, FY - 0.01, kh.z + 0.16 * KS / 0.76))
    arm_to(him, "l", mk + Vector((-0.02, -0.03, 0.0)), bw(him, "spine_02") + Vector((0.3, -0.3, -0.5)))
    bpy.context.view_layer.update()
    tube("pencil", [tuple(bw(him, "hand_l", tail=True)), tuple(mk)], 0.0035, flat("pencil", (0.85, 0.65, 0.12), rough=0.5), res=6)
    look(him, mk); look(her, kh + Vector((0, 0, 0.1)))
    # mum stands relaxed, arms hanging naturally (the stand clip left her hands clasped on her belly, r2 09a)
    for s_, sx in (("l", 1), ("r", -1)):
        th = bw(her, "thigh_" + s_); arm_to(her, s_, th + (th - bw(her, "pelvis")).normalized() * 0.13 + Vector((0, 0, -0.10)), bw(her, "spine_02") + Vector((0, 0.5, -0.4)), frac=0.95)   # 0.82 pulled the hands in front of her belly (r9 09a)
mid = (bw(him, "head") + bw(her, "head") + bw(kid, "head")) / 3

# ---------- morning light: low warm sun from a window on the right, soft fill ----------
light("SUN", "sun", (0, 0, 10), float(os.environ.get("SUN", "1.4")), (1.0, 0.8, 0.6), size=2.0,
      rot=(math.radians(68), 0, math.radians(float(os.environ.get("SUNZ", "60")))))
light("AREA", "fill", mid + Vector((-0.6, -2.2, 0.4)), float(os.environ.get("FILL", "25")), (1.0, 0.9, 0.8), size=2.0, look=tuple(mid))
c0 = Vector(tuple(float(v) for v in os.environ.get("CAM", "0.15,-3.2,1.5" if MODE == "steps" else "0.55,-2.6,1.05").split(",")))
aim = Vector(tuple(float(v) for v in os.environ.get("AIM", "0.35,0.2,1.1" if MODE == "steps" else "0.85,0.1,1.0").split(",")))
if MODE == "steps" and os.environ.get("KIDLOOKCAM", "1") == "1":   # r20 (his rule: no face-hiding angles): the toddler turns her face toward us
    look(kid, c0.lerp(bw(kid, "head"), float(os.environ.get("KIDLOOKMIX", "0.35"))))
cam, cd = camera(tuple(c0), tuple(aim), lens=float(os.environ.get("LENS", "32")), fstop=2.8, focus=(mid - c0).length)
render()
