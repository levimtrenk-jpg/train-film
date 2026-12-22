"""Portrait lab for the leads: front + three-quarter close-ups in soft studio light, fast."""
import os
from dreamlib import *  # noqa
import leads as chars
WHO = os.environ.get("WHO", "woman"); SUF = "her" if WHO == "woman" else "him"
rig = people.person(WHO, loc=(0, 0, 0), yaw=0.0, pose="stand", suffix=SUF, val=0.55, tint=(1.0, 0.97, 0.92))
bpy.context.view_layer.update()
eye = [o for o in rig.children_recursive if o.name.endswith("high-poly")][0]
body = [o for o in rig.children_recursive if o.name.endswith(".body")][0]
if os.environ.get("EYES", "1") == "1":
    chars.new_eyes(rig, eye, iris=(0.03, 0.018, 0.008), iris2=(0.13, 0.08, 0.035)) if WHO == "man" else chars.new_eyes(rig, eye, iris=(0.035, 0.02, 0.009), iris2=(0.15, 0.085, 0.035), R=0.0119)
if os.environ.get("SKIN", "1") == "1":
    chars.skin_polish(body)
if os.environ.get("FACEFILE"):
    exec(open(os.environ["FACEFILE"]).read())
head = bw(rig, "head") + Vector((0, 0, 0.09))
world(top=(0.03, 0.03, 0.035), strength=1.0)
light("AREA", "key", head + Vector((-0.9, -1.2, 0.5)), 60, (1.0, 0.95, 0.9), size=0.45, look=tuple(head))
light("AREA", "fill", head + Vector((1.2, -1.0, 0.0)), 18, (0.9, 0.95, 1.0), size=1.5, look=tuple(head))
light("AREA", "rim", head + Vector((0.6, 1.0, 0.6)), 40, (1.0, 0.9, 0.8), size=0.8, look=tuple(head))
views = {"front": Vector((0, -1.25, 0.0)), "q34": Vector((-0.8, -0.95, 0.05)), "prof": Vector((-1.2, -0.05, 0.0))}
for k, off in views.items():
    c = head + off
    cam, cd = camera(tuple(c), tuple(head + Vector((0, 0, -0.02))), lens=85, fstop=5.6, focus=(off).length)
    sc.camera = cam
    render(k)
