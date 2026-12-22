"""Swap her handbag in a saved scene.blend for the current bag.py and re-render the given cameras.
Usage: BLEND=.../scene.blend CAMS=cam_2 OUT=dir [BORDER=x0,y0,x1,y1] python3 rebag.py
A material/prop fix never re-runs the cloth sim (the director Dec 22: fix only the part)."""
import bpy, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.open_mainfile(filepath=os.environ["BLEND"])
import bag
root = bpy.data.objects.get("her_bag")
if root is None: print("NO_BAG"); raise SystemExit
mw = root.matrix_world.copy(); hd = any("_handle" in c.name and c.matrix_world.translation.z < 0 for c in root.children)
for c in list(root.children_recursive) + [root]: bpy.data.objects.remove(c, do_unlink=True)
loc, rot, _ = mw.decompose(); e = rot.to_euler()
new = bag.make_bag(tuple(loc), e.z, tilt=e.x, handles_down=os.environ.get("HDOWN", "0") == "1")
sc = bpy.context.scene
print("CAMERAS", [o.name for o in bpy.data.objects if o.type == "CAMERA"])
if os.environ.get("BORDER"):
    x0, y0, x1, y1 = [float(v) for v in os.environ["BORDER"].split(",")]
    sc.render.use_border = True; sc.render.use_crop_to_border = False
    sc.render.border_min_x, sc.render.border_min_y, sc.render.border_max_x, sc.render.border_max_y = x0, y0, x1, y1
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "16"
os.makedirs(os.environ["OUT"], exist_ok=True)
for cn in os.environ["CAMS"].split(","):
    sc.camera = bpy.data.objects[cn]
    bpy.ops.render.render(write_still=False)
    bpy.data.images["Render Result"].save_render(os.path.join(os.environ["OUT"], cn + ".png"), scene=sc)
    print("CAM_DONE", cn)
