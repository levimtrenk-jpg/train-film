"""Lab: her long hair rebuilt with Blender Hair Dynamics (gravity + collision) + Interpolate children.
She sits on a seat with a backrest she leans against; camera from the back-side and the front."""
import os, math
from dreamlib import *  # noqa
import leads
world(hdri=os.environ.get("HDRI", "winter_evening"), hdri_strength=0.8, hdri_visible=False)
him, her = couple((4.0, 4.0, 0.0), 0.0, (0.0, 0.0, 0.0), 0.0, her_pose="sit")
for o in [him] + list(him.children_recursive): o.hide_render = True
SEAT = 0.46
her.location.z += SEAT + 0.13 - bw(her, "pelvis").z
bpy.context.view_layer.update()
M = flat("seat_fab", (0.12, 0.16, 0.3), rough=0.8)
seat = box("seat", -0.4, 0.4, -0.25, 0.25, 0.0, SEAT, M, bev=0.01)
bk = box("seatback", -0.4, 0.4, 0.17, 0.27, SEAT, SEAT + 0.6, M, bev=0.01)
bpy.context.view_layer.update()
bodyo = [o for o in her.children_recursive if o.name.endswith(".body")][0]
gob = leads.her_hair_sim(her, bodyo, colliders=(seat, bk), frames=int(os.environ.get("SIMF", "24")), guides_every=int(os.environ.get("GEV", "100")))
h = bw(her, "head")
light("AREA", "key", h + Vector((1.0, -1.2, 0.6)), 80, (1.0, 0.93, 0.85), size=1.0, look=tuple(h))
light("AREA", "rim", h + Vector((-0.9, 1.0, 0.5)), 50, (0.85, 0.9, 1.0), size=0.8, look=tuple(h))
sc.render.resolution_x = 1280; sc.render.resolution_y = 960
for nm, off in (("back", (-0.9, 1.1, 0.1)), ("front", (0.5, -1.2, 0.0))):
    c = h + Vector(off) + Vector((0, 0, -0.15))
    camera(tuple(c), tuple(h + Vector((0, 0, -0.18))), lens=45, fstop=4.0, focus=(h - c).length)
    render(nm)
