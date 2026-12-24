"""Still 5: first dates. They dance in an empty snowy street at night under an iron street lamp.
Real winter-evening sky and surroundings (Poly Haven HDRI, visible) + snowy cobbles, a real lamp model, falling flakes."""
import os, math, random
from dreamlib import *  # noqa
random.seed(7)
world(hdri=os.environ.get("HDRI", "winter_evening"), hdri_strength=float(os.environ.get("HS", "0.6")), hdri_visible=True,
      rot=math.radians(float(os.environ.get("HROT", "0"))))

# snowy cobbles with a thin wet dark tyre track, fading into the backdrop
M_SN = flat("snow_ground", (0.78, 0.81, 0.87), rough=0.85, bump=0.5, bscale=40) if os.environ.get("GTEX", "flatsnow") == "flatsnow" else pbr("snow_ground", os.environ["GTEX"], size=3.0, bump=0.8)
box("ground", -40, 40, -40, 40, -0.05, 0.0, M_SN)
M_PRINT = flat("print", (0.5, 0.53, 0.6), rough=0.6)
def prints(x0, y0, x1, y1, n, tag):
    for k in range(n):
        t = k / n; x = x0 + (x1 - x0) * t; y = y0 + (y1 - y0) * t + (0.09 if k % 2 else -0.09)
        sphere("fp%s%d" % (tag, k), 0.06, (x, y, 0.002), mat=M_PRINT, sub=2, scale=(1.6, 0.8, 0.05))
prints(-6, -1.0, -0.5, -0.25, 14, "a"); prints(-6, 0.9, -0.5, 0.35, 14, "b")

lamp = import_gltf("street_lamp_01")
LX, LY = 0.9, 0.9
lamp.location = (LX, LY, 0.0)
bpy.context.view_layer.update()
l = light("POINT", "lamp_light", (LX, LY + 0.0, 3.55), float(os.environ.get("LAMP", "180")), (1.0, 0.68, 0.38), size=0.12)
# falling snow: small soft flakes in the air (defocused by the lens)
M_FLAKE = flat("flake", (0.95, 0.95, 1.0), rough=0.6)
for i in range(int(os.environ.get("SNOWN", "1600"))):   # 0 under a station roof (coord. r55: snow falling inside a hall)
    sphere("flake%d" % i, random.uniform(0.003, 0.007), (random.uniform(-4, 4), random.uniform(-4, 3), random.uniform(0.1, 4.5)), mat=M_FLAKE, sub=1)

# ---------- the couple, slow waltz hold ----------
# a slow dance stands ~0.28 m chest to chest; at 0.52 m every arm went dead straight and his hand cut her sweater (5, 12:33)
_gs = float(os.environ.get("GAPS", "0.55"))
him, her = couple((0.0, 0.25, 0.0), math.radians(10), (0.06 * _gs, 0.25 - 0.52 * _gs, 0.0), math.radians(190))
for rig in (him, her):
    fz = min((rig.matrix_world @ rig.pose.bones[b].tail).z for b in ("foot_l", "foot_r"))
    rig.location.z += 0.02 - fz
bpy.context.view_layer.update()
# SLOW DANCE HOLD (the director: the dancing hands looked broken): her forearms rest on his shoulders, hands at the back of
# his neck; his hands on her waist at the sides of her back. Every target in the owner's own frame, elbows bent.
HRm = her.matrix_world.to_3x3().normalized(); MRm = him.matrix_world.to_3x3().normalized()
_neck = bw(him, "neck_01")
# 5c: the side sign of her rig frame was wrong, so his near arm crossed in front of her belly to her far side.
# Pair sides by MEASURED distance: each of her hands goes to his shoulder nearest that hand's shoulder, each of his
# hands to her waist side nearest his shoulder. Poles point away from the partner (elbows out, down).
_mid = (bw(him, "spine_03") + bw(her, "spine_03")) / 2
for s_ in ("l", "r"):
    _hs = bw(her, "upperarm_" + s_)
    _ms_ = min(("l", "r"), key=lambda q: (bw(him, "upperarm_" + q) - _hs).length)
    # 5e: his shoulders are out of her reach (ratio 0.95, pulled in -> forearms through his chest). Her hands rest flat
    # on his chest, just outside the suit (0.13 m in front of his spine_03, toward her), either side of the lapels
    _tw = (bw(her, "spine_03") - bw(him, "spine_03")); _tw.z = 0; _tw.normalize()
    _t = bw(him, "spine_03").lerp(bw(him, "upperarm_" + _ms_), 0.45) + _tw * float(os.environ.get("HCHEST", "0.21")) + Vector((0, 0, -0.03))
    _out = (_hs - _mid); _out.z = 0; _out.normalize()
    arm_to(her, s_, _t, _hs + _out * 0.35 + Vector((0, 0, -0.35)))
for s_ in ("l", "r"):
    _hs = bw(him, "upperarm_" + s_)
    _sp = bw(her, "spine_01"); _side = (_hs - _sp); _side.z = 0
    _back = (bw(her, "spine_01") - bw(him, "spine_01")); _back.z = 0; _back.normalize()
    _side = _side - _back * _side.dot(_back); _side.normalize()
    _w = _sp + _side * float(os.environ.get("WSIDE", "0.17")) + _back * float(os.environ.get("WBACK", "0.08")) + Vector((0, 0, 0.03))
    _out = (_hs - _mid); _out.z = 0; _out.normalize()
    arm_to(him, s_, _w, _hs + _out * 0.4 + Vector((0, 0, -0.4)))
for _rg in (her, him):
    for _sd in ("l", "r"):
        try: people.hand_shape(_rg, _sd, 0.3)   # relaxed curled fingers resting on the body, not flat paddles
        except Exception as _e: print("GRIPSKIP", _e)
look(him, bw(her, "head") + Vector((0, 0, 0.06))); look(her, bw(him, "head") + Vector((0, 0, 0.06)))
import leads as _ld5; _ld5.slit_fill(her)
# the director Dec 22: the scarf is gone; her object is the small red crossbody bag
if os.environ.get("SCARFC", "0") == "1":
    scarf_cloth(her) if os.environ.get("SCARFC", "1") == "1" else scarf(her)


mid = (bw(him, "head") + bw(her, "head")) / 2
light("AREA", "face_fill", mid + Vector((1.5, 0.5, 0.7)), float(os.environ.get("FILL", "30")), (1.0, 0.82, 0.62), size=1.0, look=tuple(mid))
# r21 05c: a flake sat on his hair and read as a white stain: no flakes within 0.35 m of either head
_nfl = len([o for o in bpy.data.objects if o.name.startswith("flake")])
for _fo in [o for o in bpy.data.objects if o.name.startswith("flake")]:
    if min((_fo.location - bw(r_, "head", tail=t_)).length for r_ in (him, her) for t_ in (False, True)) < 0.5: bpy.data.objects.remove(_fo, do_unlink=True)   # head and crown, 0.5 m (0.35 from the neck missed the one on his crown)
print("FLAKES near heads removed", _nfl - len([o for o in bpy.data.objects if o.name.startswith("flake")]))
c0 = mid + Vector(tuple(float(v) for v in os.environ.get("CAM", "2.4,0.9,-0.4").split(",")))
cam, cd = camera(tuple(c0), tuple(mid + Vector((0, 0, -0.3))), lens=float(os.environ.get("LENS", "35")), fstop=2.0, focus=(mid - c0).length)
render()
