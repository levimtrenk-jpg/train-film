"""Model sheet for the one fixed daughter (the director Dec 24 00:12): VIEW=front|q3|side|back alone, VIEW=lineup between her parents."""
import os, math
from dreamlib import *  # noqa
import girl
VIEW = os.environ.get("VIEW", "lineup"); SUBJ = os.environ.get("SUBJ", "kid")   # kid | him | her
world(hdri=os.environ.get("HDRI", "kiara_interior"), hdri_strength=0.6, hdri_visible=False)
box("floor", -8, 8, -8, 8, -0.05, 0.0, flat("floor", (0.78, 0.74, 0.68), rough=0.8))
box("back", -8, 8, 1.2, 1.3, 0.0, 5.0, flat("back", (0.86, 0.83, 0.78), rough=0.9))
# height lines every 0.25 m on the backdrop (scale reference)
for i in range(1, 8):
    box("hl%d" % i, -2.0, 2.0, 1.195, 1.2, 0.25 * i, 0.25 * i + 0.004, flat("hl%d" % i, (0.6, 0.56, 0.5), rough=0.9))
yaw = {"face": 0, "front": 0, "q3": 42, "side": 90, "back": 180}.get(VIEW, 0)
LU = VIEW == "lineup"
kid = girl.make(loc=(0, 0, 0) if SUBJ == "kid" else (40, 0, 0), yaw=math.radians(yaw)) if (SUBJ == "kid" or LU) else None
if True:   # stylize2 needs both leads in the file: off-camera for the single views
    him, her = couple((-0.62 if LU else (0 if SUBJ == "him" else -30), 0.05, 0.0), math.radians(8 if LU else yaw), (0.6 if LU else (0 if SUBJ == "her" else 30), 0.05, 0.0), math.radians(-8 if LU else yaw))
    for o in her.children_recursive:
        if "sweater" in o.name: recolor(o, (0.55, 0.47, 0.38))
    for o in him.children_recursive:
        if "casualsuit" in o.name: recolor(o, (0.16, 0.2, 0.26))
    bpy.context.view_layer.update()
    for rig in (him, her):
        girl.neutral(rig); girl.relax_arms(rig, 0.17, float(os.environ.get("HANDTWIST", "-60")))
        m = girl.measure(rig); rig.location.z -= m["floor"]
if kid is not None: girl.relax_arms(kid, 0.15, float(os.environ.get("HANDTWIST", "-60")))
girl.check(kid, her, him)
CAMP = Vector((0, -(6.0 if LU else 4.2), 1.0))
SUB = {"kid": kid, "him": him, "her": her}[SUBJ]
for rig in ((kid, him, her) if LU else (SUB,)):
    if rig is None: continue
    if VIEW in ("front", "lineup", "face"): look(rig, CAMP if VIEW != "face" else Vector((0, -2.0, 1.2)))
H = 1.95 if (LU or SUBJ != "kid") else 1.4
light("SUN", "sun", (0, 0, 10), 1.2, (1.0, 0.85, 0.7), size=2.0, rot=(math.radians(55), 0, math.radians(-30)))
light("AREA", "fill", (0.5, -3.0, 1.6), 40, (1.0, 0.93, 0.85), size=3.0, look=(0, 0, 0.9))
_hz = bw(SUB, "head").z + 0.05
light("AREA", "key_face", (0.12, -1.6, _hz + 0.2), 30, (1.0, 0.95, 0.88), size=1.2, look=(0, 0, _hz))   # soft frontal key: the top sun left dark eye sockets
dist = 6.0 if (LU or SUBJ != "kid") else 4.2
if VIEW == "face":
    eyes = [o for o in bpy.data.objects if o.name.startswith(SUBJ + "_eyeball")]
    bpy.context.view_layer.update()
    if len(eyes) >= 2:
        e0, e1 = [Vector(o.matrix_world.translation) for o in eyes[:2]]
        ec = (e0 + e1) / 2; across = (e1 - e0); across.z = 0; fw = across.cross(Vector((0, 0, 1))).normalized()
        if fw.y > 0: fw = -fw
        print("FACEFWD", tuple(round(c, 3) for c in fw))
        cam, cd = camera(tuple(ec + fw * 1.7 + Vector((0, 0, 0.01))), tuple(ec + Vector((0, 0, -0.09))), lens=85, fstop=8, focus=1.7)
    else:
        hz = bw(kid, "head").z + 0.07
        cam, cd = camera((0, -1.7, hz), (0, 0, hz - 0.08), lens=85, fstop=8, focus=1.7)
else:
    cam, cd = camera((0, -dist, H * 0.5 + 0.05), (0, 0, H * 0.5), lens=float(os.environ.get("LENS", "50")), fstop=8, focus=dist)
render()
