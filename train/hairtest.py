"""His new short cut: close front 3/4, side and back 3/4 (one light setup), to judge the haircut alone."""
import os, math
from dreamlib import *  # noqa
world(hdri=os.environ.get("HDRI", "winter_evening"), hdri_strength=0.8, hdri_visible=False)
him, her = couple((0.0, 0.0, 0.0), 0.0, (3.0, 3.0, 0.0), 0.0)
for o in [her] + list(her.children_recursive): o.hide_render = True
h = bw(him, "head") + Vector((0, 0, 0.09))
light("AREA", "key", h + Vector((0.9, -1.0, 0.6)), 60, (1.0, 0.93, 0.85), size=0.8, look=tuple(h))
light("AREA", "rim", h + Vector((-0.8, 0.9, 0.5)), 40, (0.85, 0.9, 1.0), size=0.6, look=tuple(h))
for _o in him.children_recursive:
    if not _o.hide_render: print("VIS", _o.name, _o.type, [m.name for m in getattr(getattr(_o, "data", None), "materials", []) if m][:3])
sc.render.resolution_x = 1200; sc.render.resolution_y = 900
for nm, off in (("front", (0.38, -0.78, 0.02)), ("side", (0.85, 0.05, 0.05)), ("back", (-0.45, 0.7, 0.12))):
    c = h + Vector(off)
    camera(tuple(c), tuple(h), lens=60, fstop=4.0, focus=(h - c).length)
    render(nm)
