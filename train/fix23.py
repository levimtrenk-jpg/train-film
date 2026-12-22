"""Still 2/3 fix on the saved sim: move her bag out from behind her hand (it must read clearly: the ending's setup)
and tuck her chest under the sweater (skin spike). No cloth re-sim."""
import bpy, os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, "/home/claude/anim-engine/films/violin")
from mathutils import Vector
import bag2, leads   # import BEFORE opening: lib clears the scene on import
bpy.ops.wm.open_mainfile(filepath=os.environ["BLEND"])
root = bpy.data.objects["her_bag"]; mw = root.matrix_world.copy()
for o in [o for o in bpy.data.objects if o.name.startswith("her_bag")]: bpy.data.objects.remove(o, do_unlink=True)
loc, rot, _ = mw.decompose(); yaw = rot.to_euler().z
rig = [o for o in bpy.data.objects if o.type == "ARMATURE" and any("sweater" in c.name and "her" in c.name for c in o.children_recursive)][0]
pel = rig.matrix_world @ rig.pose.bones["pelvis"].head
out = Vector((loc.x - pel.x, loc.y - pel.y, 0)).normalized()
nl = Vector(loc) + out * float(os.environ.get("BAGPUSH", "0.2"))
bag2.make_crossbody(tuple(nl), yaw + math.radians(float(os.environ.get("BAGROT", "18"))), mode="lean")
# skin poking through the sweater: a probe ray from camera 2 hit her.body at P (Dec 22). Pull the body in there:
# find the evaluated verts near P with only the armature active (so indices match), then a shape key moves those
# rest verts inward along their normal, 10 mm with a soft falloff
body = [c for c in rig.children_recursive if c.name.endswith(".body")][0]
_P = Vector(tuple(float(v) for v in os.environ.get("POKE", "0.844,-1.016,0.934").split(",")))
_saved = [(m, m.show_render, m.show_viewport) for m in body.modifiers if m.type != "ARMATURE"]
for m, _, _ in _saved: m.show_viewport = False; m.show_render = False
dg = bpy.context.evaluated_depsgraph_get(); ev = body.evaluated_get(dg).to_mesh()
near = {}
for v in ev.vertices:
    d = (body.matrix_world @ v.co - _P).length
    if d < 0.035: near[v.index] = d
body.evaluated_get(dg).to_mesh_clear()
for m, r, vv in _saved: m.show_render = r; m.show_viewport = vv
if not body.data.shape_keys: body.shape_key_add(name="Basis")
sk = body.shape_key_add(name="poke_fix", from_mix=False)
for i, d in near.items():
    w = 0.5 + 0.5 * math.cos(math.pi * d / 0.035)
    sk.data[i].co = body.data.vertices[i].co - body.data.vertices[i].normal * (0.01 * w)
sk.value = 1.0
print("POKEFIX verts", len(near))
# the "poke" is a slit in the sweater mesh (after the 10 mm tuck it only got darker): give the body faces behind it the
# sweater's own knit material, so whatever shows through the slit IS sweater
_sw = [c for c in rig.children_recursive if "sweater" in c.name and c.type == "MESH"][0]
_sm = _sw.data.materials[0]
if _sm.name not in [m.name for m in body.data.materials if m]: body.data.materials.append(_sm)
_mi = [i for i, m in enumerate(body.data.materials) if m and m.name == _sm.name][0]
_nf = 0
_ns = set(near.keys())
for f in body.data.polygons:
    if any(v in _ns for v in f.vertices): f.material_index = _mi; _nf += 1
print("SLITFILL faces", _nf)
# fix2 1535: a dark line still showed: the slit is an OPEN SEAM in the sweater mesh (its inner side is in shadow,
# whatever colour is behind it). Close it: Weld modifier (2-6 mm) limited to a vertex group 3 cm round the slit,
# first in the stack so the armature/cloth deform the closed mesh
if os.environ.get("SLITWELD", "1") == "1":
    _sinv = _sw.matrix_world.inverted(); _Pl = _sinv @ _P
    _vg = _sw.vertex_groups.new(name="slit_weld")
    # fix2b: rest-pose coords vs the POSED slit point matched only 3 verts. Measure on the deformed (evaluated) mesh
    _dg = bpy.context.evaluated_depsgraph_get(); _ev = _sw.evaluated_get(_dg); _em = _ev.to_mesh()
    if len(_em.vertices) == len(_sw.data.vertices):
        _ids = [v.index for v in _em.vertices if (_ev.matrix_world @ v.co - _P).length < 0.03]
    else:
        print("SLITWELD eval count differs", len(_em.vertices), len(_sw.data.vertices))
        _ids = [v.index for v in _sw.data.vertices if (v.co - _Pl).length < 0.03 / max(_sw.matrix_world.to_scale())]
    _ev.to_mesh_clear()
    _vg.add(_ids, 1.0, "REPLACE")
    _wm = _sw.modifiers.new("slit_weld", "WELD"); _wm.merge_threshold = float(os.environ.get("WELDD", "0.012")) / max(_sw.matrix_world.to_scale()); _wm.vertex_group = "slit_weld"
    while _sw.modifiers.find("slit_weld") > 0: bpy.ops.object.modifier_move_up({"object": _sw}, modifier="slit_weld") if False else _sw.modifiers.move(_sw.modifiers.find("slit_weld"), 0)
    print("SLITWELD verts", len(_ids))
# the stray hair on her sweater is one of the hairclump FLYAWAYS (a whole strand that wanders off toward its tip):
# switch flyaways off for these close shots (removing strands by region took out 37k strands: wrong frame)
hob = bpy.data.objects.get("her_long_hair")
if hob and os.environ.get("HAIRCLEAN", "1") == "1":
    n = 0
    for md in hob.modifiers:
        if md.type == "NODES" and md.node_group:
            for nd in md.node_group.nodes:
                if nd.type == "MATH" and nd.operation == "GREATER_THAN" and 0.8 < nd.inputs[1].default_value < 1.0:
                    nd.inputs[1].default_value = 2.0; n += 1
    print("HAIRCLEAN flyaway nodes off", n)
sc = bpy.context.scene
sc.render.image_settings.media_type = "IMAGE" if hasattr(sc.render.image_settings, "media_type") else None
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "16"
os.makedirs(os.environ["OUT"], exist_ok=True)
for o in [o for o in bpy.data.objects if o.type == "CAMERA"]:
    k = {52: "2", 85: "3"}.get(int(round(o.data.lens)))
    if not k or k not in os.environ.get("SHOTSEL", "2,3").split(","): continue   # one shot per process: two in one ran out of memory
    sc.camera = o; bpy.ops.render.render(write_still=False)
    bpy.data.images["Render Result"].save_render(os.path.join(os.environ["OUT"], "shot_%s.png" % k), scene=sc)
    print("CAM_DONE", k)
