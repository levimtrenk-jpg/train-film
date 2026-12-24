import json, math
"""stylize2.py BLEND OUT LOOK  (the director Dec 22 17:59: pick between 'hand-drawn anime' and 'stylized 3D feature').
Not only a shader swap: hair becomes sculpted masses, skin one clean tone, faces simplified, light restyled.
anime   : cel shading (2 tones + thin rim), thin coloured line art (Freestyle), painted sunset outside the windows,
          hair as solid masses with one hard highlight band (refs: Makoto Shinkai / Ghibli stills: flat cel
          characters over a rich painted background, warm low sun).
feature : stylized 3D feature film (refs: Pixar/Disney 3D): real soft lighting (Cycles GI), smooth subsurface skin
          without pores/blotches, clothes as soft single-colour fabric, hair as thick smooth clumps with soft
          sheen, eyes 15 % larger, warm key + cool fill + rim."""
import bpy, sys, os
import numpy as np
from mathutils import Vector, Matrix
sys.path.insert(0, "/home/claude/train"); sys.path.insert(0, "/home/claude/anim-engine/films/violin")
import leads   # importing it builds a fresh scene: must come BEFORE the saved blend is opened
blend, OUT, LOOK = sys.argv[-3], sys.argv[-2], sys.argv[-1]
if os.environ.get("SPLITGST") == "1" and os.environ.get("GSTLAYER") != "only":   # guest layer first, in its own process (memory freed before this one loads the scene)
    import subprocess as _sp
    _env = dict(os.environ); _env.pop("SPLITGST"); _env["GSTLAYER"] = "only"
    _sp.run([sys.executable, os.path.abspath(__file__), *sys.argv[-3:]], env=_env, check=False)
VARIANT = os.environ.get("VARIANT", "")   # anime sub-looks: wash (watercolour background), ink (thick brush lines)
OUTNAME = LOOK + ("_" + VARIANT if VARIANT else "")
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene; cam = sc.camera
os.makedirs(OUT, exist_ok=True)
W = int(os.environ.get("W", "960")); sc.render.resolution_x = W; sc.render.resolution_y = W * 9 // 16
sc.render.resolution_percentage = 100; sc.render.use_border = False
if os.environ.get("BORDER"):   # region render for fixes (the director 21:28: shorten every loop): fractions x0,y0,x1,y1 from bottom-left
    _b = [float(x) for x in os.environ["BORDER"].split(",")]; sc.render.use_border = True; sc.render.use_crop_to_border = True
    sc.render.border_min_x, sc.render.border_min_y, sc.render.border_max_x, sc.render.border_max_y = _b
sc.cycles.samples = int(os.environ.get("SMP", "24")); sc.cycles.use_denoising = True
sc.view_settings.view_transform = "AgX" if LOOK in ("feature", "clay") else "Standard"; sc.view_settings.look = "None"
sc.view_settings.exposure = float(os.environ.get("EXPO2", "0.0"))
for o in bpy.data.objects:   # stylized needs no fine subdivision (Freestyle ran out of memory on it)
    for md in getattr(o, "modifiers", []):
        if md.type == "SUBSURF": md.render_levels = min(md.render_levels, 1); md.levels = min(md.levels, 1)
        if md.type == "MULTIRES": md.render_levels = 0

# ---- his APPROVED haircut (test 20): run the taper branch of face_him_v2 on the saved rig ----
him = bpy.data.objects["him"]; hb = bpy.data.objects["him.body"]
for o in bpy.data.objects:   # every copy of his old hair (CI builds carry .001 duplicates and density copies that drew a brown fin behind his head, r6/r7 05b)
    if o.name.startswith(("him_short_hair", "him.short02", "him.hair_strands", "him.hair_dup", "him_scalp_dark")): o.hide_render = True   # scalp_dark = the realistic cut's scalp shading shell: in anime it drew the brown fin (r6-r9 05b/07c)
print("HIMVIS", sorted(o.name for o in bpy.data.objects if o.name.startswith("him") and not o.hide_render and o.type in ("MESH", "CURVES")))
src = open("/home/claude/train/face_him_v2.py").read().splitlines()
blk = ["import hairclump, math, os as _os"] + [l[4:] for l in src[10:81]]
os.environ["HIMN"] = os.environ.get("HIMN", "90000")
try:
    exec("\n".join(blk), dict(chars=leads, rig=him, body=hb, bpy=bpy, os=os))
    print("HAIRCUT approved taper OK")
except Exception as e:
    import traceback; traceback.print_exc(); print("HAIRCUT FAIL", e)
for o in bpy.data.objects:   # the cut's scalp shell can be (re)made by the exec above
    if o.name.startswith("him_scalp_dark") and LOOK == "anime": o.hide_render = True
# r19 'skin stripes in his fringe': the anime crop is thin, so forehead skin shows between strands. Keep the dark
# scalp shell under the FRONT of the hair only (its back half was the brown fin, r6-r9): cut it behind the ear line.
_sd = [o for o in bpy.data.objects if o.name.startswith("him_scalp_dark") and o.type == "MESH"]
_eyes = [o for o in bpy.data.objects if o.name.startswith("him_eyeball")]
if _sd and _eyes and LOOK == "anime" and os.environ.get("HIMSCALP", "1") == "1" and os.environ.get("STAGE") != "old":   # grey hair: a dark shell shows through as holes (r19 10b)
    import bmesh
    from mathutils import Vector as _V
    bpy.context.view_layer.update()
    _hd = him.matrix_world @ him.pose.bones["head"].head; _hd = _hd + (him.matrix_world @ him.pose.bones["head"].tail - _hd) * 0.6
    _ey = sum((e.matrix_world.translation for e in _eyes), _V()) / len(_eyes)
    _fw = _ey - _hd; _fw.z = 0; _fw.normalize()
    for _o in _sd:
        _bm = bmesh.new(); _bm.from_mesh(_o.data); _mw = _o.matrix_world
        _kill = [v for v in _bm.verts if (_mw @ v.co - _hd).dot(_fw) < float(os.environ.get("HIMSCALPCUT", "0.045"))]
        bmesh.ops.delete(_bm, geom=_kill, context="VERTS"); _bm.to_mesh(_o.data); _bm.free()
        _o.hide_render = False; print("HIMSCALP front kept", len(_o.data.vertices))

# extra shots from the same built scene (the director Dec 23 01:04: more shots per stage): REFRAME="heads:her,him" | "hands:him,her" | "head:her"
# keeps the camera's viewing direction, moves in on the named bones and fits them with a longer lens
if os.environ.get("REFRAME"):
    import math as _m
    kind, who = os.environ["REFRAME"].split(":"); pts = []
    for rn in who.split(","):
        r = bpy.data.objects.get(rn)
        if not r: continue
        bones = {"heads": ["head"], "head": ["head"], "hands": ["hand_l", "hand_r"], "hand_l": ["hand_l"], "hand_r": ["hand_r"], "chest": ["spine_03", "head"]}[kind]
        for bn in bones:
            pb = r.pose.bones.get(bn)
            if pb: pts.append(r.matrix_world @ ((pb.head + pb.tail) / 2))
    if pts:
        ctr = sum(pts, Vector()) / len(pts); fwd = (cam.matrix_world.to_3x3() @ Vector((0, 0, -1))).normalized()
        if os.environ.get("REYAW"):   # swing the view round the subject (hands hidden behind a body from the original angle)
            fwd = (Matrix.Rotation(_m.radians(float(os.environ["REYAW"])), 3, "Z") @ fwd).normalized()
        if os.environ.get("REDIR"):   # optional new view direction "dx,dy,dz" (world)
            fwd = Vector([float(x) for x in os.environ["REDIR"].split(",")]).normalized()
        spread = max([(p - ctr).length for p in pts] + [0.0]) * 2
        size = max(spread, {"heads": 0.34, "head": 0.30, "hands": 0.28, "hand_l": 0.22, "hand_r": 0.22, "chest": 0.6}[kind]) * float(os.environ.get("REPAD", "1.6"))
        cam.data.lens = float(os.environ.get("RELENS", "70")); fov = cam.data.angle
        dist = (size / 2) / _m.tan(fov / 2)
        cam.location = ctr - fwd * dist + Vector((0, 0, float(os.environ.get("RELIFT", "0.0"))))
        cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.dof.use_dof = False
        bpy.context.view_layer.update(); print("REFRAME", kind, who, "dist", round(dist, 2), "size", round(size, 2))
KEY = (cam.matrix_world.to_3x3() @ Vector((0.75, 0.35, 0.45))).normalized()   # low sun from the window side

def mat_colour(m, n):
    n = n.lower()
    if "kid_tie" in n: return (0.72, 0.03, 0.06)   # her hair ties: red motif (they fell to the default pale grey)
    if n.startswith("seam_tube"): return (0.07, 0.035, 0.04)
    if "bag" in n or "leather" in n: return (0.62, 0.05, 0.07)
    if "glass" in n or "window" in n: return None
    if "eyebrow" in n and os.environ.get("STAGE") == "old": return (0.6, 0.58, 0.56)   # old age: silver brows (dark brows kept them young)
    if any(k in n for k in ("eyebrow", "eyelash")): return (0.1, 0.06, 0.045) if ("woman" in n or "her" in n or "kid" in n) and "eyebrow" in n else (0.05, 0.03, 0.025)   # her brows softer
    if n.startswith("gstcloth_"):
        try: return tuple(float(x) for x in n.split(" ")[0].split("_")[-3:])
        except Exception: pass
    if "chair" in n: return (0.9, 0.88, 0.84)   # white ceremony chairs
    if " gst" in n and any(k in n.split(" gst")[-1] + n for k in ("ponytail", "bob", "bun", "braid", "afro", "curly", "long0", "short0", "updo")): return (0.09, 0.06, 0.045)
    if "hair" in n or "strand" in n or "short" in n: return (0.07, 0.045, 0.035) if "him" in n else (0.05, 0.03, 0.025)
    if "sweater" in n and "her" in n: return (0.55, 0.12, 0.14)       # her sweater: deep red-rose (bag stays the brighter red)
    if "pants" in n and "her" in n: return (0.18, 0.2, 0.28)
    if "suit" in n and "him" in n: return (0.14, 0.15, 0.19) if LOOK == "anime" else (0.05, 0.055, 0.08)
    if "shoe" in n: return (0.08, 0.06, 0.05)
    if ".body" in n or "skin" in n or "high-poly" in n: return (0.85, 0.6, 0.48) if "her" in n else (0.8, 0.55, 0.42)
    if "eye" in n: return (0.92, 0.92, 0.9)
    if not m or not m.use_nodes: return (0.5, 0.5, 0.5)
    b = next((x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)
    if b and not b.inputs["Base Color"].is_linked: return tuple(b.inputs["Base Color"].default_value[:3])
    for x in m.node_tree.nodes:
        if x.type == "TEX_IMAGE" and x.image and x.image.size[0] > 0:
            try:
                im = x.image.copy(); im.scale(8, 8); px = np.array(im.pixels[:]).reshape(-1, 4)[:, :3]; bpy.data.images.remove(im); return tuple(px.mean(0))
            except Exception: pass
    return (0.5, 0.5, 0.52)

def sky_mat(m):
    """windows: a painted dusk sky (vertical gradient orange -> rose -> violet)"""
    nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new("ShaderNodeOutputMaterial")
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Window"], sep.inputs[0])
    r = nt.nodes.new("ShaderNodeValToRGB"); cr = r.color_ramp
    if os.environ.get("NIGHT") == "1" and LOOK == "anime":   # night windows: deep navy with a faint warm horizon (last station, wake-up)
        cr.elements[0].position = 0.2; cr.elements[0].color = (0.08, 0.05, 0.06, 1)
        e = cr.elements.new(0.45); e.color = (0.03, 0.035, 0.09, 1); cr.elements[-1].position = 0.95; cr.elements[-1].color = (0.01, 0.012, 0.04, 1)
        nt.links.new(sep.outputs["Y"], r.inputs["Fac"]); em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(r.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], o.inputs[0]); return
    pal = {"pencil": ((0.97, 0.96, 0.93), (0.9, 0.89, 0.86), (0.8, 0.8, 0.78)), "noir": ((0.55, 0.55, 0.55), (0.3, 0.3, 0.3), (0.08, 0.08, 0.08)),
           "water": ((1.0, 0.6, 0.2), (0.95, 0.35, 0.35), (0.45, 0.25, 0.6)), "paper": ((1.0, 0.55, 0.15), (0.95, 0.3, 0.3), (0.3, 0.18, 0.5))}.get(LOOK, ((1.0, 0.5, 0.12), (0.95, 0.3, 0.32), (0.32, 0.18, 0.52)))
    cr.elements[0].position = 0.25; cr.elements[0].color = (*pal[0], 1)
    e = cr.elements.new(0.6); e.color = (*pal[1], 1)
    cr.elements[2].position = 0.95; cr.elements[2].color = (*pal[2], 1)
    nt.links.new(sep.outputs["Y"], r.inputs["Fac"])
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 3.0 if LOOK == "feature" else 1.0
    nt.links.new(r.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], o.inputs[0])

def cel(m, col, hair=False, skin=False):
    nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial")
    geo = nt.nodes.new("ShaderNodeNewGeometry"); key = nt.nodes.new("ShaderNodeCombineXYZ")
    key.inputs[0].default_value, key.inputs[1].default_value, key.inputs[2].default_value = KEY
    dot = nt.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    nt.links.new(geo.outputs["Normal"], dot.inputs[0]); nt.links.new(key.outputs[0], dot.inputs[1])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -1; mr.inputs["From Max"].default_value = 1
    nt.links.new(dot.outputs["Value"], mr.inputs["Value"])
    r = nt.nodes.new("ShaderNodeValToRGB"); cr = r.color_ramp; cr.interpolation = "CONSTANT"
    b = np.clip(np.array(col) * np.array((1.06, 0.98, 0.9)), 0, 1); shade = b * np.array((0.62, 0.5, 0.78))   # warm base, violet-blue shadow (refs: coloured shadows, never grey)
    cr.elements[0].position = 0.0; cr.elements[0].color = (*shade, 1)
    cr.elements[1].position = float(os.environ.get("SKINSHADOW", "0.32")) if skin else 0.52; cr.elements[1].color = (*b, 1)   # faces mostly lit (anime faces: little shadow, no half-face split)
    lit = np.clip(b * np.array((1.22, 1.0, 0.78)) + np.array((0.08, 0.03, 0.0)), 0, 1)
    if float(np.dot(b, (0.3, 0.59, 0.11))) < 0.12 and b[2] > b[0]:   # dark cool cloth (his navy suit): the orange lit band turned it brown (r41 07b-d). Keep the hue, lift it
        lit = np.clip(b * np.array((1.35, 1.3, 1.22)) + np.array((0.03, 0.02, 0.02)), 0, 1)   # polish: orange sunset light inside the carriage
    e = cr.elements.new(0.8); e.color = (*lit, 1)
    if not skin and not hair and os.environ.get("CLOTHBAND", "1") == "1":   # r27 (the director 19:27: folds and small wrinkles): a second shadow tone so cloth folds read as shapes, not one flat colour
        e2 = cr.elements.new(0.44); e2.color = (*np.clip(shade * 0.55 + b * 0.45, 0, 1), 1)
    if skin and os.environ.get("SKINLIT", "0") != "1":   # r27 02/03: the lit band split her face into a pale half and a tan half; anime faces are one flat tone + a small shadow
        e.color = (*np.clip(b * 1.04, 0, 1), 1)
    if hair:   # dark hair keeps its own hue when lit: the +0.08 offsets turned his hair skin-tan (looked like bald patches)
        e.color = (*np.clip(b * np.array((1.35, 1.2, 1.05)), 0, 1), 1)
        h = cr.elements.new(0.93); h.color = (*np.clip(np.minimum(b * 2.1, b + 0.22), 0, 1), 1)   # one narrow hard highlight band (capped: silver hair blew out to white blotches, old 10)
    nt.links.new(mr.outputs["Result"], r.inputs["Fac"])
    c_ = r.outputs[0]
    if os.environ.get("RICH", "1") == "1":   # the director Dec 23 00:31: real shading. Refs (Shinkai / Hosoda / Violet Evergarden): coloured shadows,
        L = nt.links                          # a warm rim on the sun side, a soft top-to-bottom gradient, contact shadows in the creases
        lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
        rmr = nt.nodes.new("ShaderNodeMapRange"); rmr.inputs["From Min"].default_value = 0.62; rmr.inputs["From Max"].default_value = 0.66   # hard-edged rim band
        L.new(lw.outputs["Facing"], rmr.inputs["Value"])
        sun = nt.nodes.new("ShaderNodeMapRange"); sun.inputs["From Min"].default_value = 0.45; sun.inputs["From Max"].default_value = 0.6
        L.new(mr.outputs["Result"], sun.inputs["Value"])   # only on the side that faces the key light
        rm = nt.nodes.new("ShaderNodeMath"); rm.operation = "MULTIPLY"; L.new(rmr.outputs["Result"], rm.inputs[0]); L.new(sun.outputs["Result"], rm.inputs[1])
        rk = nt.nodes.new("ShaderNodeMath"); rk.operation = "MULTIPLY"; rk.inputs[1].default_value = float(os.environ.get("RIMK", "0.55")) * (0.25 if hair and float(np.mean(b)) > 0.3 else 1.0); L.new(rm.outputs[0], rk.inputs[0])   # warm rim on silver hair read as orange specks
        rmix = nt.nodes.new("ShaderNodeMix"); rmix.data_type = "RGBA"; rmix.blend_type = "SCREEN"; rmix.inputs["B"].default_value = (1.0, 0.72, 0.42, 1)
        L.new(rk.outputs[0], rmix.inputs["Factor"]); L.new(c_, rmix.inputs["A"]); c_ = rmix.outputs["Result"]
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = 0.08; ao.samples = 8
        aor = nt.nodes.new("ShaderNodeMapRange"); aor.inputs["From Min"].default_value = 0.0; aor.inputs["From Max"].default_value = 0.85
        aor.inputs["To Min"].default_value = 0.62; aor.inputs["To Max"].default_value = 1.0; L.new(ao.outputs["AO"], aor.inputs["Value"])
        aom = nt.nodes.new("ShaderNodeMix"); aom.data_type = "RGBA"; aom.blend_type = "MULTIPLY"; aom.inputs["Factor"].default_value = 1.0
        aoc = nt.nodes.new("ShaderNodeCombineColor"); L.new(aor.outputs["Result"], aoc.inputs[0]); L.new(aor.outputs["Result"], aoc.inputs[1]); L.new(aor.outputs["Result"], aoc.inputs[2])
        L.new(c_, aom.inputs["A"]); L.new(aoc.outputs[0], aom.inputs["B"]); c_ = aom.outputs["Result"]
        tc = nt.nodes.new("ShaderNodeTexCoord"); sp = nt.nodes.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Window"], sp.inputs[0])
        gr = nt.nodes.new("ShaderNodeMapRange"); gr.inputs["To Min"].default_value = 0.88; gr.inputs["To Max"].default_value = 1.07; L.new(sp.outputs["Y"], gr.inputs["Value"])
        gm = nt.nodes.new("ShaderNodeMix"); gm.data_type = "RGBA"; gm.blend_type = "MULTIPLY"; gm.inputs["Factor"].default_value = 1.0
        gc = nt.nodes.new("ShaderNodeCombineColor"); L.new(gr.outputs["Result"], gc.inputs[0]); L.new(gr.outputs["Result"], gc.inputs[1]); L.new(gr.outputs["Result"], gc.inputs[2])
        L.new(c_, gm.inputs["A"]); L.new(gc.outputs[0], gm.inputs["B"]); c_ = gm.outputs["Result"]
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(c_, em.inputs[0]); nt.links.new(em.outputs[0], out.inputs[0])

def soft3d(m, col, kind):
    nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial")
    if kind == "hair":
        h = nt.nodes.new("ShaderNodeBsdfHairPrincipled"); h.parametrization = "COLOR"
        h.inputs["Color"].default_value = (*col, 1); h.inputs["Roughness"].default_value = 0.45
        try: h.inputs["Radial Roughness"].default_value = 0.6
        except Exception: pass
        nt.links.new(h.outputs[0], out.inputs[0]); return
    b = nt.nodes.new("ShaderNodeBsdfPrincipled"); b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = {"skin": 0.48, "eye": 0.05}.get(kind, 0.75)
    if kind == "skin":
        b.inputs["Subsurface Weight"].default_value = 0.35; b.inputs["Subsurface Radius"].default_value = (1.0, 0.35, 0.2)
        b.inputs["Subsurface Scale"].default_value = 0.02
    if kind == "cloth":
        b.inputs["Sheen Weight"].default_value = 0.4
    nt.links.new(b.outputs[0], out.inputs[0])

def hair_to_mass(o, every=4, r=0.0025, voxel=0.0035):
    """Stylized hair = one sculpted surface (feature films / anime model sheets), not strands:
    every Nth strand -> tube (Curve to Mesh) -> voxel remesh (fuses the tubes) -> smooth -> new mesh at the same parent."""
    ng = bpy.data.node_groups.new("hair_tubes", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi = ng.nodes.new("NodeGroupInput"); go = ng.nodes.new("NodeGroupOutput")
    idx = ng.nodes.new("GeometryNodeInputIndex"); md = ng.nodes.new("ShaderNodeMath"); md.operation = "MODULO"; md.inputs[1].default_value = every
    cmp = ng.nodes.new("FunctionNodeCompare"); cmp.data_type = "FLOAT"; cmp.operation = "NOT_EQUAL"; cmp.inputs[1].default_value = 0
    dl = ng.nodes.new("GeometryNodeDeleteGeometry"); dl.domain = "CURVE"
    ci = ng.nodes.new("GeometryNodeCurvePrimitiveCircle"); ci.inputs["Resolution"].default_value = 4; ci.inputs["Radius"].default_value = r
    c2m = ng.nodes.new("GeometryNodeCurveToMesh")
    L = ng.links
    L.new(idx.outputs[0], md.inputs[0]); L.new(md.outputs[0], cmp.inputs[0])
    L.new(gi.outputs[0], dl.inputs["Geometry"]); L.new(cmp.outputs[0], dl.inputs["Selection"])
    rs = ng.nodes.new("GeometryNodeResampleCurve"); rs.inputs["Count"].default_value = 10   # OOM: fewer points per tube
    L.new(dl.outputs[0], rs.inputs["Curve"]); L.new(rs.outputs[0], c2m.inputs["Curve"]); L.new(ci.outputs[0], c2m.inputs["Profile Curve"]); L.new(c2m.outputs[0], go.inputs[0])
    m = o.modifiers.new("tubes", "NODES"); m.node_group = ng
    try:
        return _mass(o, m, voxel)
    finally:
        if o.modifiers.get("tubes"): o.modifiers.remove(o.modifiers["tubes"])   # a failed build must not render millions of tubes

def _mass(o, m, voxel):
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg)
    gs_ = ev.evaluated_geometry(); gm = gs_.mesh   # keep gs_ alive: its mesh is freed with it. new_from_object refuses a curves object ('no geometry data')
    nv = len(gm.vertices); co = np.zeros(nv * 3, np.float32); gm.vertices.foreach_get("co", co)
    nl = len(gm.loops); lv = np.zeros(nl, np.int32); gm.loops.foreach_get("vertex_index", lv)
    npo = len(gm.polygons); ls_ = np.zeros(npo, np.int32); lt = np.zeros(npo, np.int32)
    gm.polygons.foreach_get("loop_start", ls_); gm.polygons.foreach_get("loop_total", lt)
    me = bpy.data.meshes.new(o.name + "_massmesh")
    me.vertices.add(nv); me.vertices.foreach_set("co", co); me.loops.add(nl); me.loops.foreach_set("vertex_index", lv)
    me.polygons.add(npo); me.polygons.foreach_set("loop_start", ls_); me.polygons.foreach_set("loop_total", lt)
    me.update(); me.validate()
    del gs_
    mo = bpy.data.objects.new(o.name + "_mass", me); sc.collection.objects.link(mo)
    mo.parent = o.parent; mo.parent_type = o.parent_type; mo.parent_bone = o.parent_bone
    mo.matrix_parent_inverse = o.matrix_parent_inverse.copy(); mo.matrix_basis = o.matrix_basis.copy()
    rm = mo.modifiers.new("fuse", "REMESH"); rm.mode = "VOXEL"; rm.voxel_size = voxel; rm.adaptivity = 0.0
    sm = mo.modifiers.new("soft", "SMOOTH"); sm.factor = 1.0; sm.iterations = int(os.environ.get("HSMOOTH", "30"))
    o.hide_render = True
    print("HAIRMASS", o.name, "verts", len(me.vertices))
    return mo

def hair_locks(o, every=40, r=0.007, res=6):
    """anime short hair (research Dec 22): big pointed clumps flowing from the crown, short hair lifts, fringe falls on the brow.
    every Nth strand of the approved cut -> tapered tube (radius r at the root -> 0 at the tip) = one pointed lock; no remesh, so tips stay sharp."""
    ng = bpy.data.node_groups.new("hair_locks", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes; L = ng.links; gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    idx = N.new("GeometryNodeInputIndex"); md = N.new("ShaderNodeMath"); md.operation = "MODULO"; md.inputs[1].default_value = every
    cmp = N.new("FunctionNodeCompare"); cmp.data_type = "FLOAT"; cmp.operation = "NOT_EQUAL"; cmp.inputs[1].default_value = 0
    dl = N.new("GeometryNodeDeleteGeometry"); dl.domain = "CURVE"
    rs = N.new("GeometryNodeResampleCurve"); rs.inputs["Count"].default_value = 8
    sp = N.new("GeometryNodeSplineParameter"); inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 0.8
    mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = r
    sr = N.new("GeometryNodeSetCurveRadius")
    ci = N.new("GeometryNodeCurvePrimitiveCircle"); ci.inputs["Resolution"].default_value = res; ci.inputs["Radius"].default_value = 1.0
    c2m = N.new("GeometryNodeCurveToMesh")
    pass
    L.new(idx.outputs[0], md.inputs[0]); L.new(md.outputs[0], cmp.inputs[0])
    sl = N.new("GeometryNodeSplineLength"); lc = N.new("FunctionNodeCompare"); lc.data_type = "FLOAT"; lc.operation = "GREATER_THAN"
    lc.inputs[1].default_value = float(os.environ.get("LKMAXLEN", "0.07"))   # a few stray strands span 2 m (bbox 2.16 m -> OOM): drop any lock longer than 7 cm
    orr = N.new("FunctionNodeBooleanMath"); orr.operation = "OR"
    L.new(sl.outputs["Length"], lc.inputs[0]); L.new(cmp.outputs[0], orr.inputs[0]); L.new(lc.outputs[0], orr.inputs[1])
    L.new(gi.outputs[0], dl.inputs["Geometry"]); L.new(orr.outputs[0], dl.inputs["Selection"])
    L.new(dl.outputs[0], rs.inputs["Curve"]); L.new(sp.outputs["Factor"], inv.inputs[1]); L.new(inv.outputs[0], pw.inputs[0])
    ad = N.new("ShaderNodeMath"); ad.operation = "ADD"; ad.inputs[1].default_value = 0.15   # tips never reach 0: degenerate tips blew up Freestyle (OOM)
    L.new(pw.outputs[0], ad.inputs[0]); L.new(ad.outputs[0], mul.inputs[0])
    L.new(rs.outputs[0], sr.inputs["Curve"]); L.new(mul.outputs[0], sr.inputs["Radius"])
    if "Scale" in c2m.inputs:   # Blender 5: Curve to Mesh ignores the radius attribute -> profile radius 1 m (bbox 2 m, OOM). Feed the taper into Scale.
        L.new(mul.outputs[0], c2m.inputs["Scale"])
    L.new(sr.outputs[0], c2m.inputs["Curve"]); L.new(ci.outputs[0], c2m.inputs["Profile Curve"]); L.new(c2m.outputs[0], go.inputs[0])
    m = o.modifiers.new("locks", "NODES"); m.node_group = ng
    try:
        dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg); gs_ = ev.evaluated_geometry(); gm = gs_.mesh
        nv = len(gm.vertices); co = np.zeros(nv * 3, np.float32); gm.vertices.foreach_get("co", co)
        nl = len(gm.loops); lv = np.zeros(nl, np.int32); gm.loops.foreach_get("vertex_index", lv)
        npo = len(gm.polygons); ls_ = np.zeros(npo, np.int32); lt = np.zeros(npo, np.int32)
        gm.polygons.foreach_get("loop_start", ls_); gm.polygons.foreach_get("loop_total", lt)
        me = bpy.data.meshes.new(o.name + "_locksmesh"); me.vertices.add(nv); me.vertices.foreach_set("co", co)
        me.loops.add(nl); me.loops.foreach_set("vertex_index", lv); me.polygons.add(npo)
        me.polygons.foreach_set("loop_start", ls_); me.polygons.foreach_set("loop_total", lt); me.update(calc_edges=True); me.validate(); del gs_   # no edges = corrupt mesh -> Freestyle OOM
        mo = bpy.data.objects.new(o.name + "_locks", me); sc.collection.objects.link(mo)
        mo.parent = o.parent; mo.parent_type = o.parent_type; mo.parent_bone = o.parent_bone
        mo.matrix_parent_inverse = o.matrix_parent_inverse.copy(); mo.matrix_basis = o.matrix_basis.copy()
        vx = float(os.environ.get("LKVOX", "0.0018"))
        if vx > 0:   # open thin tubes made Freestyle's view map grow until OOM: fuse into one closed surface, keep the points (small voxel, light smooth)
            rm = mo.modifiers.new("fuse", "REMESH"); rm.mode = "VOXEL"; rm.voxel_size = vx; rm.adaptivity = 0.0
            sm = mo.modifiers.new("soft", "SMOOTH"); sm.factor = 0.8; sm.iterations = int(os.environ.get("LKSM", "4"))
        print("HAIRLOCKS", o.name, "verts", nv); return mo
    finally:
        if o.modifiers.get("locks"): o.modifiers.remove(o.modifiers["locks"])

# hair colour per life stage: old age = silver-white (the realistic grey was lost when hair became painted masses)
HAIRC = {"her": (0.045, 0.028, 0.022), "him": (0.07, 0.045, 0.03)}
if os.environ.get("STAGE") == "old": HAIRC = {"her": (0.40, 0.385, 0.40), "him": (0.36, 0.35, 0.345)}   # r24: 0.62 rendered as a flat white sheet (10c); darker grey keeps the toon shading bands
masses = []
for o in list(bpy.data.objects):   # wedding guests: their strand hair ran the runner out of memory and draws nothing useful in anime; the proxy hair mesh under it stays and is painted hair-dark
    if o.type == "CURVES" and o.name.startswith("gst") and LOOK == "anime":
        if o.name.endswith("hair_strands") and os.environ.get("GSTMASS") == "1":   # men guests: a short painted mass (hiding it left them bald, r17 test)
            try:
                mo = hair_to_mass(o, every=1, r=0.0045, voxel=0.006); mat = bpy.data.materials.new(o.name + "_massmat")   # guest strands were thinned to 8 % in the build: use them all; mat.use_nodes = True
                mo.data.materials.clear(); mo.data.materials.append(mat); masses.append((mo, mat, (0.07, 0.05, 0.04))); continue
            except Exception as e: print("GSTHAIR fail", e)
        o.hide_render = True
for o in bpy.data.objects:   # men guests: their proxy hair mesh (short02) is the anime cut; the strand mass read as pale bald patches (r17 07a)
    if o.type == "MESH" and o.name.startswith("gst") and ".short0" in o.name and LOOK == "anime": o.hide_render = False
    if o.type == "MESH" and o.name.startswith("gst") and os.environ.get("NORACEHAIR") == "1" and o.data.shape_keys and "race_fit" in o.data.shape_keys.key_blocks and (".short0" in o.name or "ponytail" in o.name):
        o.data.shape_keys.key_blocks["race_fit"].value = 0.0   # test: race refit of the hair card
    if o.type == "MESH" and o.name.startswith("gst") and ".short0" in o.name and LOOK == "anime" and os.environ.get("GHAIRPUSH", "0.008") != "0":
        _dm = o.modifiers.new("hair_out", "DISPLACE"); _dm.strength = float(os.environ.get("GHAIRPUSH", "0.008")); _dm.mid_level = 0.0   # varied skulls poke through the tight hair card (pale crowns, r18)
_GPAL = [(0.55, 0.65, 0.85), (0.85, 0.55, 0.6), (0.4, 0.55, 0.45), (0.9, 0.8, 0.55), (0.55, 0.45, 0.7), (0.25, 0.3, 0.45),
         (0.75, 0.75, 0.78), (0.6, 0.4, 0.3), (0.45, 0.65, 0.7), (0.85, 0.65, 0.45), (0.3, 0.35, 0.3), (0.7, 0.5, 0.65)]
for o in bpy.data.objects:   # each guest in their own colours (all wore the same red sweater / grey suit, r17 test)
    if o.type == "MESH" and o.name.startswith("gst") and not any(k in o.name for k in ("body", "eye", "brow", "lash", "teeth", "tongue", "high-poly", "ponytail", "shoes", "short0", "hair")):
        try:
            k_ = int(o.name[3:].split(".")[0]); c_ = _GPAL[(k_ * 5 + (1 if "pants" in o.name else 0) * 3) % len(_GPAL)]
            if "pants" in o.name: c_ = tuple(v * 0.55 for v in c_)
            for sl in o.material_slots:
                if sl.material:
                    m2 = sl.material.copy(); m2.name = "gstcloth_%d_%s_%.2f_%.2f_%.2f" % (k_, o.name.split(".")[-1][:6], *c_); sl.material = m2
        except Exception as e: print("GPAL", e)
for o in list(bpy.data.objects):
    _PONY = os.environ.get("KIDPONY", "0") == "1" and (os.environ.get("KIDCROP") != "1" or os.environ.get("TODDLERPIGS", "0") == "1")
    if o.type == "CURVES" and not o.hide_render and o.name.startswith("kid") and (os.environ.get("KIDCROP") == "1" or _PONY) and LOOK == "anime":
        # toddler (12-18 months, refs: short soft wisps hugging the scalp, a little tuft on top, nothing sticking out behind):
        # the same scalp-cap + short tapered locks build as his crop, scaled down; the bob stuck out behind her like a dish (r6-r14 08b)
        try:
            kb_ = bpy.data.objects["kid.body"]; _mods = [(m_, m_.show_viewport) for m_ in kb_.modifiers if m_.type in ("MASK", "SUBSURF", "MULTIRES")]
            for m_, _ in _mods: m_.show_viewport = False   # same vertex order as the mesh (for the head weights)
            bpy.context.view_layer.update(); dg_ = bpy.context.evaluated_depsgraph_get(); ke_ = kb_.evaluated_get(dg_); km_ = ke_.to_mesh()
            M_ = np.array(kb_.matrix_world); nv_ = len(km_.vertices)
            V_ = np.zeros(nv_ * 3, np.float32); km_.vertices.foreach_get("co", V_); V_ = V_.reshape(-1, 3) @ M_[:3, :3].T + M_[:3, 3]
            N_ = np.zeros(nv_ * 3, np.float32); km_.vertices.foreach_get("normal", N_); N_ = N_.reshape(-1, 3) @ M_[:3, :3].T; N_ /= np.linalg.norm(N_, axis=1, keepdims=True) + 1e-9
            gi_ = kb_.vertex_groups.get("head").index; W_ = np.zeros(nv_)
            for v in kb_.data.vertices:
                for g in v.groups:
                    if g.group == gi_: W_[v.index] = g.weight
            kr_ = bpy.data.objects["kid"]; hb_ = kr_.pose.bones["head"]
            C_ = np.array(kr_.matrix_world @ hb_.head); U_ = np.array((kr_.matrix_world @ hb_.tail) - (kr_.matrix_world @ hb_.head)); U_ /= np.linalg.norm(U_)
            E_ = np.mean([np.array(ob.matrix_world.translation) for ob in bpy.data.objects if ob.name.startswith("kid_eyeball")], axis=0)
            F_ = E_ - C_; F_ -= U_ * (F_ @ U_); F_ /= np.linalg.norm(F_)
            d_ = V_ - C_; h_ = d_ @ U_; he_ = (E_ - C_) @ U_; fw_ = d_ @ F_ / (np.linalg.norm(d_, axis=1) + 1e-9)
            # hairline: a little above the brows in front, dropping to the nape behind and just above the ears at the sides
            line_ = he_ + float(os.environ.get("KCFRONT", "0.10" if _PONY else "0.035")) * np.clip(fw_, 0, 1) - float(os.environ.get("KCBACK", "0.15" if _PONY else "0.09")) * np.clip((-fw_ - float(os.environ.get("KCBK0", "0.55" if _PONY else "0"))) / (1 - float(os.environ.get("KCBK0", "0.55" if _PONY else "0"))), 0, 1)   # tied-up hair: only the true back drops to the nape; the sides behind the ears stay up (r1 sheet: a loose block hung by her cheeks)
            sel_ = (W_ > float(os.environ.get("KCW", "0.15"))) & (h_ > line_)
            idx_ = -np.ones(nv_, np.int64); idx_[sel_] = np.arange(sel_.sum())
            th_ = float(os.environ.get("KCTH", "0.0045" if _PONY else "0.007")); P_ = V_[sel_] + N_[sel_] * th_
            fs_ = [[int(idx_[i]) for i in p_.vertices] for p_ in km_.polygons if all(sel_[i] for i in p_.vertices)]
            ke_.to_mesh_clear()
            for m_, sv_ in _mods: m_.show_viewport = sv_
            me_ = bpy.data.meshes.new("kid_toddler_hair"); me_.from_pydata(P_.tolist(), [], fs_); me_.update(calc_edges=True)
            ah = bpy.data.objects.new("kid_toddler_hair", me_); sc.collection.objects.link(ah)
            so_ = ah.modifiers.new("shell", "SOLIDIFY"); so_.thickness = th_ * 0.9; so_.offset = -1
            rm_ = ah.modifiers.new("fuse", "REMESH"); rm_.mode = "VOXEL"; rm_.voxel_size = 0.004
            sm_ = ah.modifiers.new("soft", "SMOOTH"); sm_.factor = 0.8; sm_.iterations = 12
            mat = bpy.data.materials.new(o.name + "_massmat"); mat.use_nodes = True
            print("KIDCROP verts", int(sel_.sum()), "faces", len(fs_))
            ah.data.materials.append(mat); o.hide_render = True
            if _PONY:   # the director Dec 23 17:07: hair tied up. A high ponytail (kids' refs: gathered at the crown-back, a soft tapered tail with a slight S swing, a coloured hair tie)
                try:
                    S_ = np.cross(U_, F_); S_ /= np.linalg.norm(S_)
                    _dn = np.linalg.norm(P_ - C_, axis=1); print("KIDPONY cap dist pct", np.round(np.percentile(_dn, [5, 50, 95, 100]), 3))
                    P_ = P_[_dn < float(os.environ.get("CAPMAXR", "0.14"))]   # the cap selection also caught far vertices (33 cm wide): only the skull counts here
                    _sc = (P_ - C_) @ (float(os.environ.get("PONYUP", "1.6")) * U_ - 0.6 * F_); b0 = P_[np.argmax(_sc)] + (-F_) * 0.004   # relative to the head centre (absolute dot picked a far vertex)
                    print("KIDPONY cap", np.round(P_.min(0), 3), np.round(P_.max(0), 3), "C", np.round(C_, 3), "F", np.round(F_, 2), "U", np.round(U_, 2))
                    L_ = float(os.environ.get("PONYLEN", "0.21")); R0 = float(os.environ.get("PONYR", "0.034"))
                    nR, nS = 28, 14; ring = []; rs = []
                    for i in range(nR):
                        t = i / (nR - 1)
                        # out behind the crown, then arcing down with a small sideways swing
                        _pb = float(os.environ.get("PONYBACK", "0.10"))
                        if os.environ.get("PONYSIDE", "1") == "1":   # over one shoulder toward the camera (she stands with her back to the door frame: a tail hanging behind was hidden, r20 09a/b)
                            try: _cs = 1.0 if (np.array(sc.camera.matrix_world.translation) - C_) @ S_ > 0 else -1.0
                            except Exception: _cs = 1.0
                            if os.environ.get("PONYCS"): _cs = float(os.environ["PONYCS"])
                            c = b0 + (-F_) * (0.05 * math.sin(t * math.pi)) + S_ * _cs * (0.11 * t ** 0.8) + F_ * (0.07 * t * t) - U_ * (L_ * t * t * 0.95) + U_ * (0.03 * math.sin(min(1, t * 2.5) * math.pi))
                            ring.append(c); rs.append(R0 * (0.75 + 0.55 * math.sin(min(1, t * 2.2) * math.pi * 0.5)) * (1 - 0.82 * t ** 1.6)); continue
                        c = b0 + (-F_) * (_pb * math.sin(t * math.pi * 0.5) + 0.006 * t) - U_ * (L_ * t * t * 0.9 + 0.01 * t) + S_ * (float(os.environ.get("PONYSWING", "0.09")) * math.sin(t * math.pi * 0.7)) + U_ * (float(os.environ.get("PONYARC", "0.035")) * math.sin(min(1, t * 2.5) * math.pi))   # springs up off the crown first (a high pony shows above the head from the front)
                        ring.append(c); rs.append(R0 * (0.75 + 0.55 * math.sin(min(1, t * 2.2) * math.pi * 0.5)) * (1 - 0.82 * t ** 1.6))
                    ring = np.array(ring); verts = []; faces = []
                    for i in range(nR):
                        tg = ring[min(i + 1, nR - 1)] - ring[max(i - 1, 0)]; tg /= np.linalg.norm(tg) + 1e-9
                        a = np.cross(tg, S_); a /= np.linalg.norm(a) + 1e-9; b = np.cross(tg, a)
                        for j in range(nS):
                            ang = 2 * math.pi * j / nS; wob = 1 + 0.12 * math.sin(ang * 3 + i * 0.7)   # a few lock grooves, not a smooth tube
                            verts.append(ring[i] + (a * math.cos(ang) + b * math.sin(ang)) * rs[i] * wob)
                    for i in range(nR - 1):
                        for j in range(nS): faces.append((i * nS + j, i * nS + (j + 1) % nS, (i + 1) * nS + (j + 1) % nS, (i + 1) * nS + j))
                    verts.append(ring[-1] + (ring[-1] - ring[-2]) * 0.5); tip = len(verts) - 1
                    for j in range(nS): faces.append(((nR - 1) * nS + j, (nR - 1) * nS + (j + 1) % nS, tip))
                    pm = bpy.data.meshes.new("kid_pony"); pm.from_pydata([tuple(v) for v in verts], [], faces); pm.update(calc_edges=True)
                    po = bpy.data.objects.new("kid_pony", pm); sc.collection.objects.link(po); po.modifiers.new("sub", "SUBSURF").levels = 1
                    for pl in pm.polygons: pl.use_smooth = True
                    pmat = bpy.data.materials.new("kid_pony_massmat"); pmat.use_nodes = True; po.data.materials.append(pmat)
                    masses.append((po, pmat, (0.06, 0.035, 0.025)))
                    tg0 = ring[2] - ring[0]; tg0 /= np.linalg.norm(tg0)
                    bpy.ops.mesh.primitive_torus_add(major_radius=R0 * 1.05, minor_radius=0.007, location=tuple(ring[3]))
                    tie = bpy.context.active_object; tie.name = "kid_hairtie"; tie.rotation_mode = "QUATERNION"; tie.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(tuple(tg0)))
                    tm = bpy.data.materials.new("kid_tie"); tm.use_nodes = True; tie.data.materials.append(tm); cel(tm, (0.72, 0.03, 0.06))   # red ties: her motif colour, reads clearly on dark hair
                    print("KIDPONY base", np.round(b0, 3), "len", L_)
                    # two soft face-framing strands at the temples (girls' up-styles keep a few loose wisps; front view read as a boy's cut)
                    def _lock(pts, rr, nm, flat=1.6):
                        vv = []; ff = []; m8 = 8; n = len(pts)
                        for i, c in enumerate(pts):
                            tg = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]; tg /= np.linalg.norm(tg) + 1e-9
                            ou = c - C_; ou /= np.linalg.norm(ou) + 1e-9; a = np.cross(tg, ou); a /= np.linalg.norm(a) + 1e-9; b = np.cross(tg, a)
                            for j in range(m8):
                                ang = 2 * math.pi * j / m8; vv.append(c + (a * math.cos(ang) * flat + b * math.sin(ang) * 0.5) * rr[i])
                        for i in range(n - 1):
                            for j in range(m8): ff.append((i * m8 + j, i * m8 + (j + 1) % m8, (i + 1) * m8 + (j + 1) % m8, (i + 1) * m8 + j))
                        lm = bpy.data.meshes.new(nm); lm.from_pydata([tuple(v) for v in vv], [], ff); lm.update(calc_edges=True)
                        lo = bpy.data.objects.new(nm, lm); sc.collection.objects.link(lo); lo.data.materials.append(pmat)
                        for pl in lm.polygons: pl.use_smooth = True
                        masses.append((lo, pmat, (0.06, 0.035, 0.025)))
                    def _hug(p, off):   # project a point onto the cap surface (nearest cap vertex direction), then out by off
                        d = p - C_; d /= np.linalg.norm(d) + 1e-9; k = np.argmax((P_ - C_) @ d / (np.linalg.norm(P_ - C_, axis=1) + 1e-9))
                        r = np.linalg.norm(P_[k] - C_); return C_ + d * (r + off)
                    if os.environ.get("PIGTAILS", "1") == "1":   # r20: two tails tied at the sides, seen from the front too (the single high pony hid behind her head against the door frame)
                        po.hide_render = True; tie.hide_render = True; masses[:] = [m for m in masses if m[0] is not po]
                        for sg3 in (-1, 1):
                            bs = P_[np.argmax((P_ - C_) @ (sg3 * 0.85 * S_ + 0.35 * U_ - 0.3 * F_))]
                            pts = []; rr = []
                            for t in np.linspace(0, 1, 22):
                                q = bs + S_ * sg3 * (0.035 * math.sin(min(1, t * 1.6) * math.pi * 0.5) + 0.01 * t) - U_ * (float(os.environ.get("PIGLEN", "0.17")) * t ** 1.3) + U_ * (0.012 * math.sin(min(1, t * 3) * math.pi)) - F_ * 0.01 * t
                                pts.append(q); rr.append(float(os.environ.get("PIGR", "0.028")) * (0.7 + 0.6 * math.sin(min(1, t * 2.4) * math.pi * 0.5)) * (1 - 0.8 * t ** 1.5))
                            _lock(pts, rr, "kid_pig%d" % sg3, flat=1.0)
                            tg0 = pts[3] - pts[1]; tg0 /= np.linalg.norm(tg0)
                            bpy.ops.mesh.primitive_torus_add(major_radius=0.02, minor_radius=0.0085, location=tuple(pts[2]))
                            t2 = bpy.context.active_object; t2.name = "kid_tie%d" % sg3; t2.rotation_mode = "QUATERNION"; t2.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(tuple(tg0))); t2.data.materials.append(tm)
                        print("PIGTAILS")
                    if os.environ.get("KIDBANGS", "1") == "1":
                        # soft side-swept bang: from a side part across the forehead to the far temple, lying on the head
                        sp = os.environ.get("BANGSIDE", "1"); sg = 1.0 if sp == "1" else -1.0
                        a0 = C_ + U_ * 0.075 + F_ * 0.045 + S_ * sg * 0.03; a1 = C_ + U_ * 0.06 + F_ * 0.08 - S_ * sg * 0.005; a2 = C_ + U_ * 0.04 + F_ * 0.07 - S_ * sg * 0.058
                        for k_, dz in enumerate((0.0, -0.012, 0.012)):
                            pts = []
                            for t in np.linspace(0, 1, 16):
                                q = (1 - t) ** 2 * a0 + 2 * (1 - t) * t * a1 + t * t * a2 + U_ * dz * (1 - t)
                                pts.append(_hug(q, 0.002 + 0.004 * math.sin(t * math.pi)))
                            _lock(pts, [0.016 * (1 - 0.7 * t ** 1.4) for t in np.linspace(0, 1, 16)], "kid_bang%d" % k_, flat=1.6)
                        # loose strands at both temples, lying in front of the ears, down to the jaw
                        for sg2 in ((-1, 1) if os.environ.get("KIDTEMPLE", "0") == "1" else ()):   # off: read as sideburns (r20)
                            pts = []
                            for t in np.linspace(0, 1, 14):
                                q = C_ + F_ * (0.04 - 0.005 * t) + S_ * sg2 * 0.058 + U_ * (0.03 - 0.08 * t)
                                pts.append(_hug(q, 0.0015 + 0.002 * t))
                            _lock(pts, [0.011 * (1 - 0.75 * t ** 1.3) for t in np.linspace(0, 1, 14)], "kid_temple%d" % sg2, flat=1.5)
                        print("KIDBANGS")
                    for sg in ((-1, 1) if os.environ.get("KIDWISPS", "0") == "1" else ()):   # off: stiff, stuck out like headphones (r20 try 4)
                        st = P_[np.argmax((P_ - C_) @ (sg * 0.75 * S_ + 0.55 * F_ + 0.05 * U_))] + F_ * 0.002
                        pts = [st + (-U_) * (0.12 * t) + F_ * (0.012 + 0.01 * math.sin(t * math.pi)) + sg * S_ * (0.006 * t) for t in np.linspace(0, 1, 14)]
                        rr = [0.011 * (1 - 0.8 * t ** 1.3) for t in np.linspace(0, 1, 14)]
                        vv = []; ff = []; m8 = 8
                        for i, c in enumerate(pts):
                            tg = pts[min(i + 1, 13)] - pts[max(i - 1, 0)]; tg /= np.linalg.norm(tg) + 1e-9
                            a = np.cross(tg, F_); a /= np.linalg.norm(a) + 1e-9; b = np.cross(tg, a)
                            for j in range(m8):
                                ang = 2 * math.pi * j / m8; vv.append(c + (a * math.cos(ang) * 1.6 + b * math.sin(ang) * 0.6) * rr[i])   # flat ribbon-ish lock
                        for i in range(13):
                            for j in range(m8): ff.append((i * m8 + j, i * m8 + (j + 1) % m8, (i + 1) * m8 + (j + 1) % m8, (i + 1) * m8 + j))
                        lm = bpy.data.meshes.new("kid_wisp"); lm.from_pydata([tuple(v) for v in vv], [], ff); lm.update(calc_edges=True)
                        lo = bpy.data.objects.new("kid_wisp%d" % sg, lm); sc.collection.objects.link(lo); lo.data.materials.append(pmat)
                        for pl in lm.polygons: pl.use_smooth = True
                        masses.append((lo, pmat, (0.06, 0.035, 0.025)))
                    print("KIDWISPS")
                except Exception as e:
                    import traceback; traceback.print_exc(); print("KIDPONY fail", e)
            if not _PONY:
              try:   # a small pink bow clip on one side (toddler girl; short hair alone read as a boy)
                S_ = np.cross(U_, F_); S_ /= np.linalg.norm(S_); Pc_ = P_[np.argmax(P_ @ (0.55 * S_ + 0.45 * U_ + 0.25 * F_))]
                bm_ = bpy.data.materials.new("kid_bow"); bm_.use_nodes = True
                for k_, sg in enumerate((-1, 1)):
                    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.018, segments=16, ring_count=8, location=tuple(Pc_ + F_ * sg * 0.016))
                    bw_ = bpy.context.active_object; bw_.name = "kid_bow%d" % k_; bw_.scale = (1.0, 1.0, 0.55)
                    bw_.rotation_mode = "QUATERNION"; bw_.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(Vector(tuple(S_))); bw_.data.materials.append(bm_)
                cel(bm_, (0.9, 0.12, 0.38)); print("KIDBOW")
              except Exception as e: print("KIDBOW fail", e)
            for _ho in bpy.data.objects:   # the bob's own base mesh (a big cap shell) is what bulged out behind her head
                if _ho.type == "MESH" and _ho.name.startswith("kid.") and "bob" in _ho.name: _ho.hide_render = True
            masses.append((ah, mat, (0.8, 0.0, 0.0) if os.environ.get("PONYDBG") else (0.08, 0.05, 0.035))); print("KIDCROP toddler"); continue
        except Exception as e:
            import traceback; traceback.print_exc(); print("KIDCROP FAIL", e)
    if o.type == "CURVES" and not o.hide_render and o.name.startswith("kid"):   # the daughter: a tidy painted bob, not a huge strand helmet (r2 08b/09b)
        try:
            mo = hair_to_mass(o, every=10, r=0.003, voxel=0.004); mat = bpy.data.materials.new(o.name + "_massmat"); mat.use_nodes = True
            # the bob flared into a bell twice the head width (r4 08b/09b "helmet"): pull every vertex in toward the head axis,
            # soft-capped at KHR x the skull radius, and bring the hem up a little so it ends at the chin
            try:
                import numpy as _np; bpy.context.view_layer.update(); kb_ = bpy.data.objects.get("kid.body"); kr = bpy.data.objects.get("kid")
                hm = kr.matrix_world @ kr.pose.bones["head"].head; hv = (kr.matrix_world @ kr.pose.bones["head"].tail) - hm
                mw = mo.matrix_world; inv = mw.inverted(); vs = mo.data.vertices
                co = _np.array([tuple(mw @ v.co) for v in vs]); c = _np.array(tuple(hm)); ax = _np.array(tuple(hv.normalized()))
                bv = _np.array([tuple(kb_.matrix_world @ v.co) for v in kb_.data.vertices]); d0 = bv - c
                rad = _np.linalg.norm(d0 - _np.outer(d0 @ ax, ax), axis=1); top = (d0 @ ax) > 0.0
                rs_ = _np.percentile(rad[top & ((d0 @ ax) < hv.length * 1.2)], 90) if (top.sum() > 50) else 0.08
                d = co - c; h = d @ ax; rv = d - _np.outer(h, ax); r_ = _np.linalg.norm(rv, axis=1) + 1e-6
                hb_ = (h > 0.35 * h.max()) & (h < 0.6 * h.max()); rs_ = float(_np.percentile(r_[hb_], 35)) if hb_.sum() > 50 else rs_   # skull width from the hair's own temple band (body verts gave 0.37 m)
                lowf = _np.clip(-h / (0.5 * abs(h.min()) + 1e-6), 0, 1)   # 0 above the ears -> 1 at the hem: the curtains hang straight, no bell flare
                rmax = rs_ * (float(os.environ.get("KHR", "1.22")) * (1 - lowf) + float(os.environ.get("KHRLOW", "1.06")) * lowf)
                nr = _np.where(r_ > rs_, rs_ + (rmax - rs_) * _np.tanh((r_ - rs_) / (rmax - rs_)), r_)
                if os.environ.get("KHCUT"):   # toddler (steps): a short crop that ends near the ears; the long bob stuck out behind her tilted head like a dish
                    h = _np.maximum(h, -float(os.environ["KHCUT"]) * abs(h.min()))
                new = c + _np.outer(h, ax) + rv * (nr / r_)[:, None]
                if os.environ.get("KHWRAP", "0") == "1":   # hug the skull at a fixed thickness above the ears (a toddler's tilted head pushed the bob out behind like a dish, r6 08b)
                    from mathutils.bvhtree import BVHTree
                    dgk = bpy.context.evaluated_depsgraph_get(); kev = kb_.evaluated_get(dgk); kme = kev.to_mesh()
                    kmw = kb_.matrix_world; bvh = BVHTree.FromPolygons([tuple(kmw @ v.co) for v in kme.vertices], [tuple(p.vertices) for p in kme.polygons])
                    kev.to_mesh_clear(); th = float(os.environ.get("KHTHICK", "0.011")); hc = 0.25 * abs(h.min())
                    wgt = _np.clip((h + hc) / hc, 0, 1)   # 1 above the ears -> 0 a quarter of the way down the curtains
                    for i_ in _np.nonzero(wgt > 0)[0]:
                        loc, nrm, _, dist = bvh.find_nearest(Vector(new[i_]))
                        if loc is None or dist > 0.08: continue
                        out_ = _np.array(tuple(loc)) - c; out_ /= (_np.linalg.norm(out_) + 1e-9)   # outward from the head centre (face normals pointed in)
                        tgt = _np.array(tuple(loc)) + out_ * th
                        new[i_] = new[i_] * (1 - wgt[i_]) + tgt * wgt[i_]
                for v, q in zip(vs, new): v.co = inv @ Vector(q)
                print("KIDHAIR compress skull r", round(float(rs_), 3), "max r before", round(float(r_.max()), 3), "h range", round(float(h.min()), 3), round(float(h.max()), 3), "head len", round(hv.length, 3))
            except Exception as e: print("KIDHAIR compress fail", e)
            mo.data.materials.clear(); mo.data.materials.append(mat); masses.append((mo, mat, (0.06, 0.035, 0.025))); continue
        except Exception as e: print("KIDHAIR FAIL", e)
    if o.type == "CURVES" and not o.hide_render and (o.name.startswith("her") or o.name.startswith("him")):
        print("HAIRCURVE", o.name, len(o.data.curves))
        try:
            if o.name.startswith("him.hair_dup") and LOOK == "anime" and os.environ.get("AHAIR", "1") == "1":   # density copies of the old realistic hair (dream stills): the crop below replaces them
                o.hide_render = True; continue
            if ("shortcut" in o.name or o.name == "him.hair_strands") and os.environ.get("AHAIR", "1") == "1" and LOOK == "anime":   # researched anime crop (the director Dec 22 22:32); dream stills name it hair_strands (r4 05b showed the old mass as a cap)
                import anime_hair; mat = bpy.data.materials.new(o.name + "_massmat"); mat.use_nodes = True
                hb = bpy.data.objects.get("him"); ah = anime_hair.build(o, hb, sc, n_locks=int(os.environ.get("AHN", "320")))
                ah.data.materials.clear(); ah.data.materials.append(mat); o.hide_render = True
                masses.append((ah, mat, HAIRC["him"])); continue
            if "shortcut" in o.name and os.environ.get("HLOCKS", "0") == "1":   # his cut = anime locks only (the fused helmet looked odd to the director, Dec 22 22:32)
                mat = bpy.data.materials.new(o.name + "_massmat"); mat.use_nodes = True
                lk = hair_locks(o, every=int(os.environ.get("LKEVERY", "40")), r=float(os.environ.get("LKR", "0.007")))
                lk.data.materials.clear(); lk.data.materials.append(mat); o.hide_render = True
                masses.append((lk, mat, (0.07, 0.045, 0.03))); continue
            if o.name.startswith("her") and os.environ.get("STAGE") == "old" and os.environ.get("OLDLOCKS", "0") == "1":   # r33 10c: her grey hair read as one white sheet: separate tapered locks give strands and shading
                mat = bpy.data.materials.new(o.name + "_massmat"); mat.use_nodes = True
                lk = hair_locks(o, every=int(os.environ.get("OLDLKEVERY", "18")), r=float(os.environ.get("OLDLKR", "0.0055")))
                lk.data.materials.clear(); lk.data.materials.append(mat); o.hide_render = True
                masses.append((lk, mat, HAIRC["her"])); continue
            _old_her = o.name.startswith("her") and os.environ.get("STAGE") == "old"   # r33 10c: finer clumps so her grey hair has strands, not one smooth sheet
            mo = hair_to_mass(o, every=(7 if _old_her else 12) if o.name.startswith("her") else 4, r=(0.0026 if _old_her else 0.0035) if o.name.startswith("her") else 0.0022,
                              voxel=(0.0036 if _old_her else 0.005) if o.name.startswith("her") else 0.0045)
            mat = bpy.data.materials.new(o.name + "_massmat"); mat.use_nodes = True; mo.data.materials.clear(); mo.data.materials.append(mat)
            hc = HAIRC["her"] if o.name.startswith("her") else HAIRC["him"]
            masses.append((mo, mat, hc))

        except Exception as e:
            import traceback; traceback.print_exc(); print("HAIRMASS FAIL", o.name, e)
# faces: open the eyes wider (ARKit shape keys on these bodies) and, for the 3D feature look, a slightly bigger head
for nm in ("her.body", "him.body", "kid.body"):
    b = bpy.data.objects.get(nm)
    if b and b.data.shape_keys:
        kb = b.data.shape_keys.key_blocks
        for k in ("eyeWideLeft", "eyeWideRight"):
            if k in kb: kb[k].value = float(os.environ.get("EYEWIDE", "0.45"))
        print("EYEWIDE", nm, "eyeWideLeft" in kb)
        if nm == "her.body" and LOOK == "anime":   # the director Dec 23 00:11: her face a little prettier and more delicate (anime heroine refs: bigger soft eyes, gentle smile, soft brows)
            for k, v in (("eyeWideLeft", 0.62), ("eyeWideRight", 0.62), ("mouthSmileLeft", 0.16), ("mouthSmileRight", 0.16),
                         ("cheekSquintLeft", 0.08), ("cheekSquintRight", 0.08), ("browInnerUp", 0.1), ("mouthPucker", 0.06)):
                if k in kb: kb[k].value = float(os.environ.get("HF_" + k, v))
            print("HERFACE delicate")
        if nm == "him.body" and LOOK == "anime" and os.environ.get("HIMFACE", "1") == "1":   # the director Dec 23 09:48: make him more handsome (anime male lead refs: clear open eyes, lifted outer brows, firm jaw, hint of a smile)
            for k, v in (("eyeWideLeft", float(os.environ.get("HF_EW", "0.75"))), ("eyeWideRight", float(os.environ.get("HF_EW", "0.75"))), ("browOuterUpLeft", 0.18), ("browOuterUpRight", 0.18),
                         ("jawForward", float(os.environ.get("HF_JAW", "0.25"))), ("mouthSmileLeft", 0.12), ("mouthSmileRight", 0.12), ("cheekSquintLeft", 0.05), ("cheekSquintRight", 0.05), ("browDownLeft", 0.0), ("browDownRight", 0.0)):
                if k in kb: kb[k].value = v
            print("HIMFACE handsome")
        if nm in ("her.body", "him.body") and LOOK == "anime" and os.environ.get("STAGE") in ("date", "proposal", "wedding", "home"):
            for k, v in (("mouthSmileLeft", 0.38), ("mouthSmileRight", 0.38), ("cheekSquintLeft", 0.15), ("cheekSquintRight", 0.15)):   # happy stages: real smiles
                if k in kb: kb[k].value = max(kb[k].value, v)
        if nm == "kid.body" and LOOK == "anime" and os.environ.get("KIDFACE", "1") == "1" and os.environ.get("MODE", "") != "steps":
            # the director Dec 23 09:48 'the girl looks odd': child face refs (age 8-10): fuller cheeks, bigger eyes, smaller mouth, softer jaw
            for k, v in (("cheekPuff", float(os.environ.get("KF_CHEEK", "0.35"))), ("mouthPucker", 0.12), ("jawForward", -0.2)):
                if k in kb: kb[k].value = v
            print("KIDFACE child")
        if nm == "kid.body" and LOOK == "anime":   # a happy little girl, not a frowning adult face (r2): smile, round open eyes, raised brows
            _ks = float(os.environ.get("KIDSMILE", "0.5"))   # r20: 0.55 read as a serious face on the rebuilt 8-year-old: these face keys are weak, push past 1
            for k, v in (("mouthSmileLeft", 0.55 * _ks), ("mouthSmileRight", 0.55 * _ks), ("eyeWideLeft", 0.5), ("eyeWideRight", 0.5), ("browInnerUp", 0.35), ("cheekSquintLeft", 0.2 * _ks), ("cheekSquintRight", 0.2 * _ks), ("browDownLeft", 0.0), ("browDownRight", 0.0)):
                if k in kb: kb[k].slider_max = max(kb[k].slider_max, 2.0); kb[k].value = v
            _kj = float(os.environ.get("KIDJOY", "1.0"))   # r20 anime child smile refs: the joy reads from raised cheeks + softly squinted eyes, the mouth stays small
            for k, v in (("cheekSquintLeft", 0.6), ("cheekSquintRight", 0.6), ("eyeSquintLeft", 0.35), ("eyeSquintRight", 0.35), ("mouthDimpleLeft", 0.3), ("mouthDimpleRight", 0.3)):
                if k in kb and _kj > 0: kb[k].slider_max = max(kb[k].slider_max, 2.0); kb[k].value = v * _kj
            print("KIDFACE happy")
# r20 sculpted smile (try 6): a new shape key made on her own face, in rest space (no posed/evaluated positions to drift):
# mouth corners = lateral extremes of BOTH lips (dot test), lifted up and back with a smooth falloff; cheeks above them lifted.
if LOOK == "anime" and os.environ.get("KIDSCULPT", "1") == "1" and bpy.data.objects.get("kid.body"):
    try:
        import numpy as _np
        _kb = bpy.data.objects["kid.body"]; _k = _kb.data.shape_keys.key_blocks; _n = len(_kb.data.vertices)
        _B = _np.zeros(_n * 3, _np.float32); _k["Basis"].data.foreach_get("co", _B); _B = _B.reshape(-1, 3)
        def _dl(nm):
            a = _np.zeros(_n * 3, _np.float32); _k[nm].data.foreach_get("co", a); return _np.linalg.norm(a.reshape(-1, 3) - _B, axis=1)
        _lip = _np.maximum(_dl("mouthRollLower"), _dl("mouthRollUpper")); _L = _B[_lip > _lip.max() * 0.45]
        _cL = _B[int(_np.argmax(_dl("mouthSmileLeft")))]; _cR = _B[int(_np.argmax(_dl("mouthSmileRight")))]   # true corners (r20 test: lip-roll extremes sat ~2 cm inside)
        _mid = (_cL + _cR) / 2; _fwd = _np.sign((_mid - _B.mean(0))[1]) or -1.0   # face side along y in MPFB rest
        R = float(os.environ.get("KSR", "0.02")); LIFT = float(os.environ.get("KSL", "0.011"))
        D = _np.zeros_like(_B)
        for c in (_cL, _cR):
            d = _np.linalg.norm(_B - c, axis=1); f = _np.clip(1 - d / R, 0, 1) ** 2
            D[:, 2] += LIFT * f; D[:, 1] -= _fwd * LIFT * 0.4 * f   # up and a little back into the cheek
            ck = c + _np.array((0, 0, 0.012)); d2 = _np.linalg.norm(_B - ck, axis=1); f2 = _np.clip(1 - d2 / 0.016, 0, 1) ** 2
            D[:, 2] += LIFT * 0.5 * f2; D[:, 1] += _fwd * LIFT * 0.3 * f2   # apple of the cheek rises and rounds out
        sk = _kb.shape_key_add(name="smile_sculpt", from_mix=False); sk.data.foreach_set("co", (_B + D).astype(_np.float32).ravel()); sk.value = 1.0
        print("KIDSCULPT corners", _np.round(_cL, 3), _np.round(_cR, 3), "w", round(float(_np.linalg.norm(_cL - _cR)), 3), "moved", int((D[:, 2] > 1e-4).sum()))
    except Exception as _e3:
        import traceback; traceback.print_exc(); print("KIDSCULPT fail", _e3)
if os.environ.get("DBGKIDONLY") == "1":   # debug turnaround: hide everything that is not the kid
    for _o in bpy.data.objects:
        if _o.type in ("MESH", "CURVES") and not _o.name.startswith("kid"): _o.hide_render = True
# r20: open, bright eyes for the kid (the half-closed lids read as sly): eyes wide, brows up, no squint
if LOOK == "anime" and bpy.data.objects.get("kid.body") and float(os.environ.get("KIDWIDE", "0.7")) > 0:
    _w = float(os.environ.get("KIDWIDE", "0.7")); _kk = bpy.data.objects["kid.body"].data.shape_keys.key_blocks
    for _nm, _v in (("eyeWideLeft", _w), ("eyeWideRight", _w), ("browInnerUp", 0.6 * _w), ("browOuterUpLeft", 0.4 * _w), ("browOuterUpRight", 0.4 * _w),
                    ("eyeSquintLeft", 0.0), ("eyeSquintRight", 0.0), ("eyeBlinkLeft", -0.6 * _w * float(os.environ.get("KWB", "1"))), ("eyeBlinkRight", -0.6 * _w * float(os.environ.get("KWB", "1"))), ("browDownLeft", -0.5 * _w), ("browDownRight", -0.5 * _w)):
        if _nm in _kk: _kk[_nm].slider_max = max(_kk[_nm].slider_max, 1.0); _kk[_nm].slider_min = -10.0; _kk[_nm].value = _v   # negative blink = lids open wider
    print("KIDWIDE", _w, [n for n in ("eyeWideLeft", "browInnerUp") if n in _kk])
# r20 anime child smile (refs: anime/stylized 3D kids draw the mouth as a clean curved line; the MPFB face keys are too weak
# to make one, shape keys past 1.6 broke the mouth). A thin dark curve in a smile arc, just in front of her lips, bound to her head.
if LOOK == "anime" and os.environ.get("KIDMOUTH", "0") == "1" and bpy.data.objects.get("kid.body"):
    try:
        import numpy as _np
        from mathutils import Vector as _V
        _kb = bpy.data.objects["kid.body"]; _kr = bpy.data.objects["kid"]; _k = _kb.data.shape_keys.key_blocks
        _n = len(_kb.data.vertices); _b0 = _np.zeros(_n * 3, _np.float32); _k["Basis"].data.foreach_get("co", _b0)
        def _dl(nm):
            a = _np.zeros(_n * 3, _np.float32); _k[nm].data.foreach_get("co", a); return _np.linalg.norm((a - _b0).reshape(-1, 3), axis=1)
        _lip = _np.maximum(_dl("mouthRollLower"), _dl("mouthRollUpper")); _sel = _lip > _lip.max() * float(os.environ.get("KMTH", "0.3"))   # 0.7 kept one side of the lips only: the line sat 1 cm off centre (dot test r20)
        _mm = [(m_, m_.show_viewport) for m_ in _kb.modifiers if m_.type in ("MASK", "SUBSURF", "MULTIRES")]
        for m_, _ in _mm: m_.show_viewport = False   # keep the vertex order (as KIDCROP does)
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); ev = _kb.evaluated_get(dg); me = ev.to_mesh()
        for m_, v_ in _mm: m_.show_viewport = v_
        if len(me.vertices) == _n:
            P = _np.array([_kb.matrix_world @ v.co for v in me.vertices]); ev.to_mesh_clear()
            # mouth corners = the vertices the smile keys move most (the lip-roll centroid sat under the nose, r20)
            # try 3: corners = the two lateral extremes of the lip vertices (smile-key argmax picked a cheek vertex, w=10 cm)
            _hd0 = _np.array(_kr.matrix_world @ _kr.pose.bones["head"].head); _lp = P[_sel]
            _f0 = _lp.mean(0) - _hd0; _f0[2] = 0; _f0 /= _np.linalg.norm(_f0) + 1e-9; _lt0 = _np.cross(_np.array((0, 0, 1.0)), _f0)
            _s = _lp @ _lt0; _cl = _lp[int(_np.argmax(_s))]; _cr = _lp[int(_np.argmin(_s))]
            _zl = _np.median(_lp[:, 2]); c = (_cl + _cr) / 2; c[2] = min(c[2], _zl); w = float(_np.linalg.norm(_cl - _cr))
            _e = [o for o in bpy.data.objects if o.name.startswith("kid") and "high-poly" in o.name]
            hd = _np.array(_kr.matrix_world @ _kr.pose.bones["head"].head)
            em = _np.array(sum((o.matrix_world @ _V(o.data.vertices[0].co) for o in _e), _V())) / max(1, len(_e)) if _e else c + _np.array((0, -0.05, 0.04))
            fw = c - hd; fw[2] = 0; fw /= _np.linalg.norm(fw) + 1e-9; up = _np.array((0, 0, 1.0)); lt = (_cl - _cr) / (_np.linalg.norm(_cl - _cr) + 1e-9)
            cu = bpy.data.curves.new("kid_mouth_line", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = float(os.environ.get("KMW", "0.0011"))
            sp = cu.splines.new("POLY"); N = 9; sp.points.add(N - 1); hw = w * float(os.environ.get("KMS", "0.55"))
            for i in range(N):
                t = i / (N - 1) * 2 - 1
                q = c + lt * (t * hw) + up * (float(os.environ.get("KMC", "0.0045")) * t * t - 0.0005) + fw * (float(os.environ.get("KMF", "0.004")) - 0.003 * t * t)
                sp.points[i].co = (q[0], q[1], q[2], 1)
            mo = bpy.data.objects.new("kid_mouth_line", cu); bpy.context.scene.collection.objects.link(mo)
            # bone-parent to her head so it follows any later pose change in this script (the line was placed at an earlier pose)
            pass   # bone parenting hid the line (r20); the dot test showed world placement is right
            mat = bpy.data.materials.new("kid_mouth_line"); mat.use_nodes = True; _nt = mat.node_tree
            for _x in list(_nt.nodes):
                if _x.type != "OUTPUT_MATERIAL": _nt.nodes.remove(_x)
            _em = _nt.nodes.new("ShaderNodeEmission"); _em.inputs[0].default_value = (0.32, 0.12, 0.12, 1)
            _nt.links.new(_em.outputs[0], next(x for x in _nt.nodes if x.type == "OUTPUT_MATERIAL").inputs[0]); cu.materials.append(mat)   # stills: placed at the posed mouth, no constraint
            print("KIDMOUTH line", _np.round(c, 3), round(float(w), 3))
        else:
            ev.to_mesh_clear(); print("KIDMOUTH skip vertex count")
    except Exception as _e2:
        import traceback; traceback.print_exc(); print("KIDMOUTH fail", _e2)
if LOOK == "feature":
    for rn in ("her", "him"):
        r = bpy.data.objects.get(rn)
        if r and "head" in r.pose.bones: r.pose.bones["head"].scale = (1.08, 1.08, 1.08)

ALT = ("water", "pencil", "paper", "noir")
def alt(m, col, hair=False, isbag=False):
    """more looks (the director 19:27): watercolour, pencil + red bag, paper cut-out, noir + red bag"""
    nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial"); L = nt.links
    geo = nt.nodes.new("ShaderNodeNewGeometry"); key = nt.nodes.new("ShaderNodeCombineXYZ")
    key.inputs[0].default_value, key.inputs[1].default_value, key.inputs[2].default_value = KEY
    dot = nt.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    L.new(geo.outputs["Normal"], dot.inputs[0]); L.new(key.outputs[0], dot.inputs[1])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -1; mr.inputs["From Max"].default_value = 1
    L.new(dot.outputs["Value"], mr.inputs["Value"])
    b = np.array(col, float); lum = float(b @ np.array((0.3, 0.59, 0.11)))
    r = nt.nodes.new("ShaderNodeValToRGB"); cr = r.color_ramp
    if LOOK == "water":
        b = np.clip(b * 1.05, 0, 1)            # pastel, light like wet paper
        cr.interpolation = "EASE"; cr.elements[0].position = 0.2; cr.elements[0].color = (*(b * np.array((0.7, 0.7, 0.85))), 1)
        cr.elements[1].position = 0.75; cr.elements[1].color = (*np.clip(b * 1.08, 0, 1), 1)
    elif LOOK == "pencil":
        g = 1.0 - (1.0 - lum) * 0.55                                    # graphite value on white paper
        base = b if isbag else np.array((g, g, g * 0.97))
        cr.interpolation = "CONSTANT"; cr.elements[0].position = 0.0; cr.elements[0].color = (*(base * 0.72), 1)
        cr.elements[1].position = 0.5; cr.elements[1].color = (*base, 1)
    elif LOOK == "paper":
        cr.interpolation = "CONSTANT"; cr.elements[0].position = 0.0; cr.elements[0].color = (*(b * 0.8), 1)
        cr.elements[1].position = 0.45; cr.elements[1].color = (*b, 1)
    else:   # noir
        g = np.clip((lum - 0.15) * 1.8 + 0.15, 0.03, 0.95); base = b if isbag else np.array((g, g, g))
        cr.interpolation = "CONSTANT"; cr.elements[0].position = 0.0; cr.elements[0].color = (*(base * 0.25), 1)
        cr.elements[1].position = 0.55; cr.elements[1].color = (*base, 1)
        if hair: e = cr.elements.new(0.88); e.color = (0.75, 0.75, 0.75, 1)
    L.new(mr.outputs["Result"], r.inputs["Fac"]); c = r.outputs["Color"]
    # paper / brush texture
    tex = {"water": ("noise", 18, 0.28), "pencil": ("wave", 900, 0.18), "paper": ("noise", 260, 0.10), "noir": ("noise", 400, 0.05)}[LOOK]
    if tex[0] == "wave":   # pencil hatching only in the shadow side: diagonal strokes
        tx = nt.nodes.new("ShaderNodeTexWave"); tx.inputs["Scale"].default_value = tex[1] / 100; tx.inputs["Distortion"].default_value = 2
        tc = nt.nodes.new("ShaderNodeTexCoord"); L.new(tc.outputs["Window"], tx.inputs["Vector"]); tx.inputs["Scale"].default_value = 160
    else:
        tx = nt.nodes.new("ShaderNodeTexNoise"); tx.inputs["Scale"].default_value = tex[1]; tx.inputs["Detail"].default_value = 8
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY" if LOOK in ("pencil", "water") else "OVERLAY"
    mx.inputs["Factor"].default_value = tex[2]; L.new(c, mx.inputs["A"]); L.new(tx.outputs[1] if tex[0] != "wave" else tx.outputs["Color"], mx.inputs["B"])
    em = nt.nodes.new("ShaderNodeEmission"); L.new(mx.outputs["Result"], em.inputs[0]); L.new(em.outputs[0], out.inputs[0])

NEWL = ("clay", "spider", "woodblock", "glass", "lowpoly")
def newlook(m, col, hair=False, isbag=False):
    """the director 19:44: styles that make the film look completely different, all vivid and warm."""
    nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial"); L = nt.links
    b = np.array(col, float)
    if LOOK == "clay":   # stop-motion plasticine: matte, soft sheen, fingerprint dents (Voronoi + noise bump)
        p = nt.nodes.new("ShaderNodeBsdfPrincipled"); p.inputs["Base Color"].default_value = (*b, 1)
        p.inputs["Roughness"].default_value = 0.55; p.inputs["Subsurface Weight"].default_value = 0.15
        p.inputs["Subsurface Radius"].default_value = (1, 0.5, 0.3); p.inputs["Subsurface Scale"].default_value = 0.01
        v = nt.nodes.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value = 90
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 40; n.inputs["Detail"].default_value = 3
        mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "ADD"; L.new(v.outputs["Distance"], mx.inputs[0]); L.new(n.outputs["Fac"], mx.inputs[1])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25; bp.inputs["Distance"].default_value = 0.002
        L.new(mx.outputs[0], bp.inputs["Height"]); L.new(bp.outputs[0], p.inputs["Normal"]); L.new(p.outputs[0], out.inputs[0]); return
    geo = nt.nodes.new("ShaderNodeNewGeometry"); key = nt.nodes.new("ShaderNodeCombineXYZ")
    key.inputs[0].default_value, key.inputs[1].default_value, key.inputs[2].default_value = KEY
    dot = nt.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    L.new(geo.outputs["Normal"], dot.inputs[0]); L.new(key.outputs[0], dot.inputs[1])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -1; mr.inputs["From Max"].default_value = 1
    L.new(dot.outputs["Value"], mr.inputs["Value"])
    r = nt.nodes.new("ShaderNodeValToRGB"); cr = r.color_ramp; cr.interpolation = "CONSTANT"
    lit = np.clip(b * np.array((1.15, 1.02, 0.85)) + 0.04, 0, 1)
    if LOOK == "woodblock":   # ukiyo-e: one flat colour per area, no shading at all
        cr.elements[0].color = (*b, 1); cr.elements[1].color = (*b, 1)
    elif LOOK == "glass":
        cr.elements[0].position = 0.0; cr.elements[0].color = (*(b * 0.7), 1); cr.elements[1].position = 0.5; cr.elements[1].color = (*lit, 1)
    else:   # spider / lowpoly: 2 tones, warm light side
        cr.elements[0].position = 0.0; cr.elements[0].color = (*(b * np.array((0.55, 0.45, 0.7))), 1); cr.elements[1].position = 0.5; cr.elements[1].color = (*lit, 1)
    L.new(mr.outputs["Result"], r.inputs["Fac"]); c = r.outputs["Color"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    if LOOK == "spider":   # halftone dots in the shadow side (screen space), printed-comic look
        sp = nt.nodes.new("ShaderNodeVectorMath"); sp.operation = "MULTIPLY"; sp.inputs[1].default_value = (1.0, 0.5625, 1.0)
        L.new(tc.outputs["Window"], sp.inputs[0])
        vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 140; vo.inputs["Randomness"].default_value = 0.0
        L.new(sp.outputs[0], vo.inputs["Vector"])
        th = nt.nodes.new("ShaderNodeMapRange"); th.inputs["From Min"].default_value = 0.0; th.inputs["From Max"].default_value = 0.5
        th.inputs["To Min"].default_value = 0.42; th.inputs["To Max"].default_value = 0.0; L.new(mr.outputs["Result"], th.inputs["Value"])
        lt = nt.nodes.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; L.new(vo.outputs["Distance"], lt.inputs[0]); L.new(th.outputs["Result"], lt.inputs[1])
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs["B"].default_value = (*(b * 0.25), 1)
        L.new(lt.outputs[0], mx.inputs["Factor"]); L.new(c, mx.inputs["A"]); c = mx.outputs["Result"]
    if LOOK == "woodblock":   # wood grain printed into the colour + paper fibres
        wv = nt.nodes.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 6; wv.inputs["Distortion"].default_value = 6; wv.inputs["Detail"].default_value = 4
        L.new(tc.outputs["Window"], wv.inputs["Vector"])
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 0.18
        L.new(c, mx.inputs["A"]); L.new(wv.outputs["Color"], mx.inputs["B"]); c = mx.outputs["Result"]
    if LOOK == "glass":   # lead came: black lines on Voronoi cell edges, colour glows
        vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = 9
        L.new(tc.outputs["Object"], vo.inputs["Vector"])
        lt = nt.nodes.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = 0.035; L.new(vo.outputs["Distance"], lt.inputs[0])
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs["B"].default_value = (0.02, 0.02, 0.02, 1)
        L.new(lt.outputs[0], mx.inputs["Factor"]); L.new(c, mx.inputs["A"]); c = mx.outputs["Result"]
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.25 if LOOK == "glass" else 1.0
    L.new(c, em.inputs[0]); L.new(em.outputs[0], out.inputs[0])

if LOOK == "lowpoly":
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.hide_render and len(o.data.polygons) > 200:
            d = o.modifiers.new("lowpoly", "DECIMATE"); d.ratio = 0.04 if len(o.data.polygons) > 5000 else 0.25
            for pl in o.data.polygons: pl.use_smooth = False
        for md in getattr(o, "modifiers", []):
            if md.type == "SUBSURF": md.show_render = False

def _is_person(o):
    p = o
    while p is not None:
        if p.name in ("her", "him"): return True
        p = p.parent
    return o.name.startswith(("her", "him"))

def wash(m, col):
    """watercolour background (Ghibli/Shinkai backgrounds): soft gradient light, pigment blooms, paper grain."""
    nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial"); L = nt.links
    b = np.clip(np.array(col, float) * 1.05, 0, 1)
    geo = nt.nodes.new("ShaderNodeNewGeometry"); key = nt.nodes.new("ShaderNodeCombineXYZ")
    key.inputs[0].default_value, key.inputs[1].default_value, key.inputs[2].default_value = KEY
    dot = nt.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    L.new(geo.outputs["Normal"], dot.inputs[0]); L.new(key.outputs[0], dot.inputs[1])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -1; mr.inputs["From Max"].default_value = 1
    L.new(dot.outputs["Value"], mr.inputs["Value"])
    r = nt.nodes.new("ShaderNodeValToRGB"); cr = r.color_ramp; cr.interpolation = "EASE"
    cr.elements[0].position = 0.1; cr.elements[0].color = (*(b * np.array((0.6, 0.55, 0.85))), 1)
    cr.elements[1].position = 0.9; cr.elements[1].color = (*np.clip(b * np.array((1.2, 1.05, 0.85)) + 0.05, 0, 1), 1)
    L.new(mr.outputs["Result"], r.inputs["Fac"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise"); n1.inputs["Scale"].default_value = 3.5; n1.inputs["Detail"].default_value = 6; n1.inputs["Distortion"].default_value = 1.5
    L.new(tc.outputs["Window"], n1.inputs["Vector"])
    m1 = nt.nodes.new("ShaderNodeMix"); m1.data_type = "RGBA"; m1.blend_type = "OVERLAY"; m1.inputs["Factor"].default_value = 0.6
    L.new(r.outputs[0], m1.inputs["A"]); L.new(n1.outputs["Color"], m1.inputs["B"])
    n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 300; L.new(tc.outputs["Window"], n2.inputs["Vector"])
    m2 = nt.nodes.new("ShaderNodeMix"); m2.data_type = "RGBA"; m2.blend_type = "MULTIPLY"; m2.inputs["Factor"].default_value = 0.22
    L.new(m1.outputs["Result"], m2.inputs["A"]); L.new(n2.outputs["Fac"], m2.inputs["B"])
    em = nt.nodes.new("ShaderNodeEmission"); L.new(m2.outputs["Result"], em.inputs[0]); L.new(em.outputs[0], out.inputs[0])

if LOOK == "anime":
    for o in bpy.data.objects:
        if o.type == "MESH" and not o.hide_render and _is_person(o) and any(k in o.name.lower() for k in ("suit", "sweater", "pants", "shirt")):
            sm = o.modifiers.new("fold_soften", "CORRECTIVE_SMOOTH"); sm.factor = 0.9; sm.iterations = int(os.environ.get("FOLDSMOOTH", "25" if "sweater" in o.name else "12"))   # her ribbed cuffs drew line clumps
            sm.smooth_type = "LENGTH_WEIGHTED"; sm.use_only_smooth = True
            print("FOLDSOFT", o.name)
            if "sweater" in o.name:   # ribbed cuffs folded into many tiny silhouettes (line clumps at her wrists): relax the surface itself
                lp = o.modifiers.new("cuff_relax", "SMOOTH"); lp.factor = 0.8; lp.iterations = 6
                ifl = o.modifiers.new("skin_clear", "DISPLACE"); ifl.strength = float(os.environ.get("SWEATERPUFF", "0.006")); ifl.mid_level = 0.0   # her hips/belly poked through the knit (r13 09a): puff the sweater out a few mm

# ---- hand recipes (the director Dec 22 23:41: frozen, unnatural fingers; book not gripped). Root cause: every finger joint had the same
# 30-40 deg curl from the base pose = a 'claw'. Real relaxed hands (anatomy / figure-drawing refs): curl cascades - index least,
# pinky most; middle joint bends most, tip least; fingers fan slightly; thumb follows its own arc.
# HANDS="her_r=mcp,pip,dip,casc,thumb,spread;..." (degrees). Presets: relax (resting on a thigh/knee), book (thumb on the page, fingers behind).
HPRE = {"relax": (12, 22, 10, 6, 10, 4), "book": (55, 60, 30, 5, 5, 3), "hold": (35, 45, 20, 6, 20, 3)}
def apply_hands(spec):
    import math
    for item in filter(None, spec.split(";")):
        who, val = item.split("="); rn, side = who.split("_")
        r = bpy.data.objects.get(rn)
        if not r: continue
        v = HPRE[val] if val in HPRE else tuple(float(x) for x in val.split(","))
        mcp, pip, dip, casc, th, spr = v[:6]
        if len(v) > 6:   # wrist bend: lay the palm on the knee/thigh instead of letting the fingers hang off it
            hb = r.pose.bones.get("hand_" + side)
            if hb:   # the hand copies the rotation of its IK target: turn the target about the wrist's own X axis
                import mathutils
                ax = (r.matrix_world.to_3x3() @ hb.matrix.to_3x3()).col[0].normalized(); Rm = mathutils.Matrix.Rotation(math.radians(v[6]), 4, ax)
                for c in hb.constraints:
                    if c.type == "COPY_ROTATION" and c.target:
                        t = c.target
                        if c.subtarget:
                            tb = t.pose.bones[c.subtarget]; Mw = t.matrix_world @ tb.matrix; Mn = Rm.to_3x3().to_4x4() @ Mw; Mn.translation = Mw.translation
                            tb.matrix = t.matrix_world.inverted() @ Mn; tb.keyframe_insert("rotation_quaternion" if tb.rotation_mode == "QUATERNION" else "rotation_euler", frame=sc.frame_current)
                        else:
                            Mw = t.matrix_world.copy(); Mn = Rm.to_3x3().to_4x4() @ Mw; Mn.translation = Mw.translation; t.matrix_world = Mn
                            if t.animation_data and t.animation_data.action: t.keyframe_insert("rotation_euler" if t.rotation_mode != "QUATERNION" else "rotation_quaternion", frame=sc.frame_current)
                        print("WRIST", rn, side, v[6], t.name, c.subtarget)
        for k, fn in enumerate(("index", "middle", "ring", "pinky")):
            for j, a in enumerate((mcp, pip, dip)):
                b = r.pose.bones.get("%s_%02d_%s" % (fn, j + 1, side))
                if b:
                    b.rotation_mode = "XYZ"; b.rotation_euler = (math.radians(a + casc * k), 0, math.radians((k - 1.5) * spr) if j == 0 else 0)
                    b.keyframe_insert("rotation_euler", frame=sc.frame_current)   # the rig's action overrides plain pose edits at render
        for j in range(3):
            b = r.pose.bones.get("thumb_%02d_%s" % (j + 1, side))
            if b: b.rotation_mode = "XYZ"; b.rotation_euler = (0, 0, math.radians(th * (1 + 0.5 * j))); b.keyframe_insert("rotation_euler", frame=sc.frame_current)
        print("HANDS", rn, side, v)
def apply_hpose(spec):
    # named hand poses from hand_poses.json (hand lab Dec 23). Root cause of the old 'distorted hands': the thumb was curled on X,
    # which folds it over the back of the hand; the MPFB thumb bends on Z. Pose = per-finger mcp/pip/dip/spread + thumb [x1, z1, c2, c3, axis].
    P = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "hand_poses.json")))
    sc = bpy.context.scene
    for item in [x for x in spec.replace(",", ";").split(";") if x]:
        key, name = item.split("="); rn, side = key.split("_"); r = bpy.data.objects.get(rn); p = P[name]
        if not r: continue
        for fn, (a1, a2, a3, spr) in p["fingers"].items():
            for j, a in enumerate((a1, a2, a3)):
                b = r.pose.bones.get("%s_%02d_%s" % (fn, j + 1, side))
                if b: b.rotation_mode = "XYZ"; b.rotation_euler = (math.radians(a), 0, math.radians(spr) if j == 0 else 0); b.keyframe_insert("rotation_euler", frame=sc.frame_current)
        t = p["thumb"]
        for j in range(3):
            b = r.pose.bones.get("thumb_%02d_%s" % (j + 1, side))
            if not b: continue
            b.rotation_mode = "XYZ"
            b.rotation_euler = (math.radians(t[0]), 0, math.radians(t[1])) if j == 0 else (0, 0, math.radians(t[1 + j]))
            b.keyframe_insert("rotation_euler", frame=sc.frame_current)
        print("HPOSE", rn, side, name)
apply_hands(os.environ.get("HANDS", "him_l=18,28,12,6,12,3,-18;him_r=18,28,12,6,12,3,-40;her_l=4,6,4,2,5,3;her_r=28,40,20,6,12,2"))   # carriage still: tuned in region renders hd1-hd9
if os.environ.get("HPOSE"): apply_hpose(os.environ["HPOSE"])

# ---- wardrobe per life stage (the director Dec 22 22:32: research real outfits per stage, match hair + clothes) ----
# train meeting = 'modern commute look' (menswear refs): camel overshirt, navy knit, pale-blue shirt collar, dark indigo jeans, white sneakers;
# her: red knit sweater (motif) + light-wash straight jeans + white sneakers + red crossbody bag.
def _srgb(*v): return tuple(((x / 255) ** 2.2) for x in v)
WARD = {
    # dream stages (refs: date-night winter outfits, autumn park, classic wedding, cosy home knitwear, older couples' everyday clothes)
    "date":     {"him_jacket": _srgb(38, 52, 84), "him_knit": _srgb(232, 222, 200), "him_collar": _srgb(232, 222, 200), "him_jeans": _srgb(58, 58, 66), "him_shoes": _srgb(92, 60, 40), "her_pants": _srgb(120, 150, 195)},
    "proposal": {"him_jacket": _srgb(98, 104, 62), "him_knit": _srgb(236, 230, 214), "him_collar": _srgb(236, 230, 214), "him_jeans": _srgb(48, 64, 100), "him_shoes": _srgb(120, 80, 50), "her_top": _srgb(238, 226, 200), "her_pants": _srgb(110, 140, 185)},
    "wedding":  {"her_top": _srgb(246, 243, 236), "him_jacket": _srgb(34, 46, 82), "him_knit": _srgb(245, 245, 242), "him_collar": _srgb(34, 46, 82), "him_jeans": _srgb(34, 46, 82), "him_shoes": _srgb(40, 28, 22)},   # collar = suit navy: the white lapels read as a fur winter coat (coord. r50)
    "home":     {"him_jacket": _srgb(126, 140, 156), "him_knit": _srgb(126, 140, 156), "him_collar": _srgb(126, 140, 156), "him_jeans": _srgb(70, 80, 100), "him_shoes": _srgb(110, 90, 70), "her_top": _srgb(120, 158, 150), "her_pants": _srgb(232, 222, 205), "kid_top": _srgb(246, 196, 72), "kid_pants": _srgb(96, 132, 192)},   # sage knit + cream trousers (beige top read as bare skin, r1-08a)
    "old":      {"him_jacket": _srgb(196, 170, 130), "him_knit": _srgb(150, 140, 125), "him_collar": _srgb(236, 230, 214), "him_jeans": _srgb(110, 85, 60), "him_shoes": _srgb(70, 50, 35), "her_top": _srgb(170, 150, 175), "her_pants": _srgb(90, 85, 95)},
    "train": {"him_jacket": _srgb(190, 135, 85), "him_knit": _srgb(38, 50, 88), "him_collar": _srgb(170, 195, 225),
                  "him_jeans": _srgb(55, 78, 120), "him_shoes": _srgb(235, 232, 225), "her_pants": _srgb(120, 150, 195), "her_shoes": _srgb(235, 232, 225)}}
STAGE = os.environ.get("STAGE", "train"); WD = WARD.get(STAGE, {})
if os.environ.get("WARDDBG") == "1": WD = dict(WD); WD.update({"him_jacket": (0.0, 0.8, 0.0), "him_knit": (0.9, 0.0, 0.0), "him_collar": (0.0, 0.0, 0.9), "him_jeans": (0.9, 0.9, 0.0)}); print("WARDDBG on")   # debug: which suit island is where
if STAGE == "wedding":   # her wool trousers showed through the dress as a blue patch
    for _o in bpy.data.objects:
        if _o.name.startswith("her.") and "pants" in _o.name: _o.hide_render = True
if LOOK == "anime" and WD:
    from bpy_extras import mesh_utils
    su = bpy.data.objects.get("him.male_casualsuit05")
    if su and not su.hide_render:
        me = su.data; base = su.material_slots[0].material
        mats = {}
        for nm in ("him_jacket", "him_knit", "him_collar", "him_jeans"):
            mm = base.copy(); mm.name = "ward_" + nm; me.materials.append(mm); mats[nm] = len(me.materials) - 1
        CEN = {"him_jeans": [(0.155, 0.225), (0.455, 0.225)], "him_knit": [(0.75, 0.81), (0.355, 0.835), (0.635, 0.845), (0.90, 0.60)],   # + both lapel facings (one read navy, one brown)
               "him_collar": [(0.705, 0.405), (0.11, 0.80)]}
        uvl = me.uv_layers.active.data; cnt = {}
        for fs in mesh_utils.mesh_linked_uv_islands(me):
            uv = np.array([uvl[l].uv[:] for f in fs for l in me.polygons[f].loop_indices]); c0 = (uv.min(0) + uv.max(0)) / 2
            lab = "him_jacket"
            for k, cs in CEN.items():
                if any(np.hypot(*(c0 - np.array(cc))) < 0.04 for cc in cs): lab = k
            for f in fs: me.polygons[f].material_index = mats[lab]
            cnt[lab] = cnt.get(lab, 0) + len(fs)
        print("WARDROBE suit", cnt)
    for nm, slot in (("him.shoes05", "him_shoes"), ("her.toigo_wool_pants", "her_pants"), ("her.shoes06", "her_shoes"), ("her.toigo_fisherman_sweater", "her_top"), ("kid.toigo_basic_tucked_t-shirt", "kid_top"), ("kid.toigo_wool_pants", "kid_pants")):   # the daughter in a sunny yellow tee + jeans (grey tee read dull, r4)
        if slot not in WD: continue
        ob = bpy.data.objects.get(nm)
        if ob and ob.material_slots and ob.material_slots[0].material:
            mm = ob.material_slots[0].material.copy(); mm.name = "ward_" + slot; ob.material_slots[0].material = mm
def ward_col(m):
    return WD.get(m.name[5:]) if m.name.startswith("ward_") else None

done = set()
for o in bpy.data.objects:
    if o.hide_render or o.type not in ("MESH", "CURVES"): continue
    for sl in o.material_slots:
        m = sl.material
        if not m or m.name in done: continue
        done.add(m.name); m.use_nodes = True
        key = (m.name + " " + o.name).lower()
        if "eye" in key and not any(k in key for k in ("brow", "lash", "eyeshadow")) and LOOK == "feature":
            continue
        if "eye" in key and not any(k in key for k in ("brow", "lash", "eyeshadow")) and LOOK == "anime":
            # polish: real iris + pupil from the eye texture, shown flat (anime eyes), slightly brighter
            nt = m.node_tree; pb = next((x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"), None)
            if pb and pb.inputs["Base Color"].is_linked:   # procedural iris/pupil (eyeball.*): keep its colour network, show it flat
                srcs = pb.inputs["Base Color"].links[0].from_socket; out = next(x for x in nt.nodes if x.type == "OUTPUT_MATERIAL")
                em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.1
                nt.links.new(srcs, em.inputs[0]); nt.links.new(em.outputs[0], out.inputs["Surface"]); print("EYE_PROC", m.name); continue
            tx = next((x for x in m.node_tree.nodes if x.type == "TEX_IMAGE" and x.image), None)
            if tx:
                img = tx.image; nt = m.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial")
                t2 = nt.nodes.new("ShaderNodeTexImage"); t2.image = img; uv = nt.nodes.new("ShaderNodeUVMap")
                nt.links.new(uv.outputs[0], t2.inputs[0]); em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.15
                nt.links.new(t2.outputs[0], em.inputs[0]); nt.links.new(em.outputs[0], out.inputs[0]); print("EYE_TEX", m.name); continue   # keep the real iris/pupil texture (a flat colour left blank white eyes)
        c = ward_col(m) or mat_colour(m, key)
        if c is None: sky_mat(m); continue
        if o.name.startswith("cup"): c = (0.62, 0.42, 0.24)
        if "rose_red" in key or o.name.startswith("rose"): c = (0.8, 0.06, 0.09)   # brighter: 0.62 read brown under the sunset grade (coord. review r50)   # deep red roses (the bouquet read grey)
        if os.environ.get("STAGE") == "wedding" and "her_under" in key: c = (0.9, 0.88, 0.84)   # gaps at the waist showed skin-tone bands on the dress
        elif "her_under" in key and "her_top" in WD: c = tuple(WD["her_top"][:3])   # same for her knit at home (r13 09a bare band at the waist)   # kraft paper coffee cup (it rendered bright red; red = her motif only)
        if os.environ.get("NIGHT") == "1" and not _is_person(o):
            if o.name.startswith(("hwin", "lamp", "light", "clock_face")):   # lit windows / lamps glow warm (Shinkai night refs)
                nt = m.node_tree; nt.nodes.clear(); out_ = nt.nodes.new("ShaderNodeOutputMaterial"); em_ = nt.nodes.new("ShaderNodeEmission")
                em_.inputs[0].default_value = (1.0, 0.72, 0.38, 1) if not o.name.startswith("clock") else (1.0, 0.95, 0.85, 1); em_.inputs[1].default_value = 2.2
                nt.links.new(em_.outputs[0], out_.inputs[0]); continue
            c = tuple(np.array(c) * np.array((0.5, 0.5, 0.68)))   # night: deep blue-violet world, warm light only from lamps/windows
        # the director 19:34: vibrant, saturated, warm, alive colours for the whole film (never pale/hazy)
        _wd = m.name.startswith("ward_") or "bag" in key   # bag: VIVID 1.7 clipped G,B to 0 -> flat (255,0,0) blob with no shading (coord. review of sample v1); researched wardrobe colours are already final: a light boost only (1.7 turned camel into safety orange)
        _c = np.array(c, float); _l = _c.mean(); _c = np.clip(_l + (_c - _l) * (1.1 if _wd else float(os.environ.get("VIVID", "1.7"))), 0, 1)
        _c = np.clip(_c * (np.array((1.03, 1.0, 0.96)) if _wd else np.array((1.08, 1.0, 0.88))), 0, 1)
        c = tuple(_c)
        hair = o.type == "CURVES" or "hair" in key or "strand" in key
        if LOOK in NEWL: newlook(m, c, hair=hair, isbag=("bag" in key or "leather" in key))
        elif LOOK in ALT: alt(m, c, hair=hair, isbag=("bag" in key or "leather" in key))
        elif LOOK == "anime" and VARIANT == "wash" and not _is_person(o): wash(m, c)
        elif LOOK == "anime": cel(m, c, hair=hair, skin=(".body" in key or "skin" in key) and "eye" not in key)
        else:
            kind = "hair" if o.type == "CURVES" else ("skin" if (".body" in key or "skin" in key) else ("eye" if "eye" in key and "brow" not in key and "lash" not in key else "cloth"))
            soft3d(m, c, kind)
    if o.type == "CURVES":   # hair as masses: thick strands that merge into sculpted clumps
        att = o.data.attributes.get("radius") or o.data.attributes.new("radius", "FLOAT", "POINT")
        rr = 0.0009 if LOOK == "anime" else 0.0006
        att.data.foreach_set("value", np.full(len(att.data), rr, np.float32))
for mo, mat, c in masses:
    if LOOK in NEWL: newlook(mat, c, hair=True)
    elif LOOK in ALT: alt(mat, c, hair=True)
    elif LOOK == "anime": cel(mat, c, hair=True)
    else:
        nt = mat.node_tree; nt.nodes.clear(); out = nt.nodes.new("ShaderNodeOutputMaterial"); b = nt.nodes.new("ShaderNodeBsdfPrincipled")
        b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = 0.38
        b.inputs["Sheen Weight"].default_value = 0.3; nt.links.new(b.outputs[0], out.inputs[0])
if os.environ.get("STAGE") == "old" and os.environ.get("OLDGLASSES", "1") == "1":   # old age read young in close shots: thin round reading glasses on him (anime shorthand for age)
    try:
        import bmesh; _r = bpy.data.objects.get("him"); _eyes = [bpy.data.objects.get(n) for n in ("him_eyeball1", "him_eyeball-1")]
        _hp = _r.matrix_world @ _r.pose.bones["head"].head; _ec = [e.matrix_world.translation.copy() for e in _eyes if e]
        if len(_ec) == 2:
            _mid = (_ec[0] + _ec[1]) / 2; _fw = (_mid - _hp); _fw = (_fw - (_fw.dot((_r.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized())) * Vector((0, 0, 0))).normalized()
            gm = bpy.data.materials.new("glasses_frame"); gm.use_nodes = True
            for k_, ec in enumerate(_ec):
                bpy.ops.mesh.primitive_torus_add(major_radius=0.019, minor_radius=0.0016, major_segments=32, minor_segments=6, location=ec + _fw * 0.022)
                t_ = bpy.context.active_object; t_.name = "him_glasses%d" % k_
                t_.rotation_mode = "QUATERNION"; t_.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(_fw)
                t_.data.materials.append(gm); t_.parent = None
            a_, b_ = [e + _fw * 0.022 for e in _ec]; d_ = (b_ - a_); br = d_.normalized()
            bpy.ops.mesh.primitive_cylinder_add(radius=0.0014, depth=max(0.001, d_.length - 0.038), location=(a_ + b_) / 2)
            c_ = bpy.context.active_object; c_.name = "him_glasses_bridge"; c_.rotation_mode = "QUATERNION"; c_.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(br); c_.data.materials.append(gm)
            cel(gm, (0.35, 0.22, 0.12)); print("OLDGLASSES on")
    except Exception as e: print("OLDGLASSES fail", e)
print("STYLED", len(done))
try:   # what sits around his head (CI-only brown fin behind it, r6-r8 05b/07c)
    _hr = bpy.data.objects.get("him"); _hp = _hr.matrix_world @ _hr.pose.bones["head"].tail
    for _o in bpy.data.objects:
        if _o.hide_render or _o.type not in ("MESH", "CURVES"): continue
        _bb = [(_o.matrix_world @ Vector(c)) for c in _o.bound_box]; _c = sum(_bb, Vector()) / 8
        if min((b - _hp).length for b in _bb + [_c]) < 0.2: print("NEARHEAD", _o.name, _o.type, round((_c - _hp).length, 3), [m.type for m in _o.modifiers][:4])
except Exception as e: print("NEARHEAD fail", e)
# brows thinner and softer (draft 02 front view: thick dark bars = stern). The brow cards lost their alpha texture, so
# squash each brow mesh toward its own centre line (local Z) instead.
if LOOK == "anime":
    for ob in bpy.data.objects:
        if ob.type == "MESH" and "eyebrow" in ob.name and not ob.hide_render and ob.name.split(".")[0] in ("her", "him", "kid"):
            try:
                me_ = ob.data; n_ = len(me_.vertices); co_ = np.zeros(n_ * 3, np.float32); me_.vertices.foreach_get("co", co_); co_ = co_.reshape(-1, 3)
                kz = float(os.environ.get("BROWZ_" + ob.name.split(".")[0], ("0.28" if ob.name.startswith("kid") else "0.4") if ob.name.startswith(("her", "kid")) else "0.75"))
                for side in (co_[:, 0] >= 0, co_[:, 0] < 0):
                    if side.any():
                        cz = co_[side, 2].mean(); co_[side, 2] = cz + (co_[side, 2] - cz) * kz
                if me_.shape_keys:
                    for kb2 in me_.shape_keys.key_blocks:
                        c2 = np.zeros(n_ * 3, np.float32); kb2.data.foreach_get("co", c2); c2 = c2.reshape(-1, 3)
                        for side in (c2[:, 0] >= 0, c2[:, 0] < 0):
                            if side.any(): cz = c2[side, 2].mean(); c2[side, 2] = cz + (c2[side, 2] - cz) * kz
                        kb2.data.foreach_set("co", c2.ravel())
                if ob.name.startswith("kid") and float(os.environ.get("KIDBROWUP", "0.004")) > 0:   # r20: kid brows lifted, inner ends most (a frown read as sly/angry)
                    _bu = float(os.environ.get("KIDBROWUP", "0.004")); _xm = np.abs(co_[:, 0]).max() + 1e-9; _inner = 1 - np.abs(co_[:, 0]) / _xm
                    co_[:, 2] += _bu * (0.6 + 1.2 * _inner)
                    if me_.shape_keys:
                        for kb2 in me_.shape_keys.key_blocks:
                            c2 = np.zeros(n_ * 3, np.float32); kb2.data.foreach_get("co", c2); c2 = c2.reshape(-1, 3); c2[:, 2] += _bu * (0.6 + 1.2 * (1 - np.abs(c2[:, 0]) / (np.abs(c2[:, 0]).max() + 1e-9))); kb2.data.foreach_set("co", c2.ravel())
                me_.vertices.foreach_set("co", co_.ravel()); me_.update(); print("BROWS thinner", ob.name, kz)
            except Exception as _e:
                print("BROWS FAIL", ob.name, _e)

# her face, delicate (the director Dec 23 00:11): soft pink lips + light anime blush, painted as per-vertex weights on her body
try:
  for _pfx in (("her",) + (("kid",) if os.environ.get("KIDBLUSH", "1") == "1" else ())):   # r20: the girls get the same soft lips + cheek blush (front view read as a boy)
      if LOOK == "anime" and os.environ.get("HERBLUSH", "1") == "1":
          hb_ = bpy.data.objects.get(_pfx + ".body"); hr_ = bpy.data.objects.get(_pfx)
          eyes_ = [o for o in bpy.data.objects if o.name.startswith(_pfx + "_eyeball") and not o.hide_render]
          if hb_ and hr_ and len(eyes_) == 2:
              dg_ = bpy.context.evaluated_depsgraph_get()
              E = [np.array(o.matrix_world.translation) for o in eyes_]; Em = (E[0] + E[1]) / 2
              pb_ = hr_.pose.bones["head"]; Mw_ = hr_.matrix_world; U_ = np.array((Mw_ @ pb_.tail) - (Mw_ @ pb_.head)); U_ /= np.linalg.norm(U_)
              Hc = (np.array(Mw_ @ pb_.head) + np.array(Mw_ @ pb_.tail)) / 2; Fw = Em - Hc; Fw -= (Fw @ U_) * U_; Fw /= np.linalg.norm(Fw)   # forward = head centre -> eyes
              # lips / cheeks straight from her own face rig: the vertices that the mouthPucker / cheekPuff shape keys move are exactly
              # the lips and the cheeks (the eye-offset guess put the pink under the nose seen from the front, draft 02)
              kb_ = hb_.data.shape_keys.key_blocks; nvv = len(hb_.data.vertices)
              def _delta(k):
                  if k not in kb_: return np.zeros(nvv)
                  a_ = np.zeros(nvv * 3, np.float32); kb_[k].data.foreach_get("co", a_); b_ = np.zeros(nvv * 3, np.float32); kb_["Basis"].data.foreach_get("co", b_)
                  d_ = np.linalg.norm((a_ - b_).reshape(-1, 3), axis=1); return d_ / (d_.max() + 1e-9)
              _lt = 0.3 if _pfx == "her" else 0.22   # the kid's roll keys are one-sided above ~0.5 (dot test r20): lower cut keeps both halves of the lips
              lipw = np.clip((np.maximum(_delta("mouthRollLower"), _delta("mouthRollUpper")) - _lt) / 0.25, 0, 1)   # roll keys move only the lips (pucker/funnel move ~1000 verts: pink smear, r1-02)
              try:   # r16 03: the roll keys also move the chin, so the pink smeared below the mouth: keep only what lies close to the mouth itself
                  b0_ = np.zeros(nvv * 3, np.float32); kb_["Basis"].data.foreach_get("co", b0_); P_ = b0_.reshape(-1, 3)
                  ctr_ = (P_ * (lipw > 0.8)[:, None]).sum(0) / max(1, (lipw > 0.8).sum()); ctr_[0] = 0.0; dd_ = np.linalg.norm(P_ - ctr_, axis=1)
                  lipw = lipw * np.clip((float(os.environ.get("LIPR", "0.017" if _pfx == "her" else "0.011")) - dd_) / 0.005, 0, 1); print("LIPS kept", int((lipw > 0.5).sum()))
                  if os.environ.get("LIPMIRROR", "1") == "1":   # r29: the roll keys are one-sided on these faces, the pink sat on one half of the mouth: mirror it across the face centre line (x = 0 in rest space)
                      from mathutils import kdtree as _kdt
                      _kd = _kdt.KDTree(nvv)
                      for _i, _pp in enumerate(P_): _kd.insert(_pp, _i)
                      _kd.balance(); _lm = lipw.copy()
                      for _i in np.nonzero(lipw > 0.05)[0]:
                          _q = P_[_i].copy(); _q[0] = -_q[0]; _co, _j, _dd = _kd.find(_q)
                          if _dd < 0.004: _lm[_j] = max(_lm[_j], lipw[_i])
                      lipw = _lm; print("LIPS mirrored", int((lipw > 0.5).sum()))
              except Exception as e: print("LIPS fail", e)
              bw = np.clip((np.maximum(_delta("cheekSquintLeft"), _delta("cheekSquintRight")) - 0.45) / 0.4, 0, 1) * (1 - np.clip(lipw * 3, 0, 1))
              try: bw = bw * np.clip((dd_ - 0.04) / 0.012, 0, 1)   # no blush round the mouth/chin (read as a pink smudge under her lips, r16 03)
              except Exception: pass
              try:   # r19 02/03: pink patches on her nose: blush only on the cheeks, i.e. off to the side of the nose line
                  Lw_ = np.cross(Fw, U_); lat_ = np.abs((P_ - ctr_) @ Lw_)
                  bw = bw * np.clip((lat_ - 0.026) / 0.01, 0, 1)
              except Exception as e: print("BLUSHSIDE fail", e)
              if True:
                  for nm_, w_ in (("lipw", lipw), ("blushw", bw)):
                      at = hb_.data.attributes.get(nm_) or hb_.data.attributes.new(nm_, "FLOAT", "POINT"); at.data.foreach_set("value", w_.astype(np.float32))
                  for sl in hb_.material_slots:
                      m_ = sl.material
                      if not m_ or not m_.use_nodes: continue
                      nt = m_.node_tree; em = next((x for x in nt.nodes if x.type == "EMISSION"), None)
                      if not em or not em.inputs[0].is_linked: continue
                      src = em.inputs[0].links[0].from_socket
                      for nm_, col_, k_ in (("blushw", (1.0, 0.5, 0.55, 1), 0.22), ("lipw", (0.85, 0.35, 0.4, 1), float(os.environ.get("LIPK", "0.6")))):
                          at_ = nt.nodes.new("ShaderNodeAttribute"); at_.attribute_name = nm_
                          mu = nt.nodes.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = k_
                          mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY" if nm_ == "lipw" else "MIX"
                          mx.inputs["B"].default_value = col_
                          nt.links.new(at_.outputs["Fac"], mu.inputs[0]); nt.links.new(mu.outputs[0], mx.inputs["Factor"]); nt.links.new(src, mx.inputs["A"]); src = mx.outputs["Result"]
                      nt.links.new(src, em.inputs[0]); print("HERBLUSH mat", m_.name)
                  print("HERBLUSH lips", int((lipw > 0.3).sum()), "cheeks", int((bw > 0.3).sum()))
except Exception as _e:
    import traceback; traceback.print_exc(); print("HERBLUSH FAIL", _e)

# eyes 15 % larger for the feature look (scaled about each eyeball's own centre)
if LOOK == "feature":
    for o in bpy.data.objects:
        if "eyeball" in o.name.lower() and not o.hide_render:
            o.scale = o.scale * 1.15
# hide the photo-real eyelashes (a drawn/sculpted look has none at this size)
for o in bpy.data.objects:
    if "eyelashes" in o.name.lower(): o.hide_render = not (LOOK == "anime" and (o.name.startswith("her") or (o.name.startswith("kid") and os.environ.get("KIDLASH", "1") == "1")))   # anime: her lash line reads as the dark upper eyeliner
# lights
for o in bpy.data.objects:
    if o.type == "LIGHT": o.hide_render = LOOK not in ("feature", "clay")
w = sc.world
HDRI = None   # dream stills see a real sky/park/garden HDRI: keep it as a separately rendered, PAINTED backdrop (refs: Shinkai/Ghibli
if w and w.use_nodes:   # painted backgrounds full of detail) instead of the flat mauve it became (draft 06)
    _env = next((n for n in w.node_tree.nodes if n.type == "TEX_ENVIRONMENT" and n.image), None)
    if _env: HDRI = _env.image; print("HDRI backdrop", HDRI.name)
if w:
    if HDRI and LOOK == "anime":
        _wc = w.copy(); _wc.name = "world_hdri_keep"
    w.use_nodes = True; w.node_tree.nodes.clear(); bg = w.node_tree.nodes.new("ShaderNodeBackground"); wo = w.node_tree.nodes.new("ShaderNodeOutputWorld")
    bg.inputs["Color"].default_value = (0.35, 0.3, 0.45, 1) if os.environ.get("NIGHT") != "1" else (0.04, 0.05, 0.14, 1); bg.inputs["Strength"].default_value = 0.3 if os.environ.get("NIGHT") != "1" else 1.0
    w.node_tree.links.new(bg.outputs[0], wo.inputs[0])
if LOOK in ("feature", "clay"):
    def area(nm, loc_cam, power, col, size):
        L = bpy.data.lights.new(nm, "AREA"); L.energy = power; L.color = col; L.size = size
        ob = bpy.data.objects.new(nm, L); sc.collection.objects.link(ob)
        ob.location = cam.matrix_world @ Vector(loc_cam)
        tgt = cam.matrix_world @ Vector((0, 0, -3.0)); d = (tgt - ob.location)
        ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    area("sun_key", (2.5, 0.8, -1.0), 900, (1.0, 0.62, 0.32), 1.5)   # vivid: stronger orange sunset inside the carriage     # warm low sun from the windows
    area("fill", (-2.0, 0.3, 0.5), 120, (0.65, 0.72, 1.0), 3.0)
    area("rim", (0.5, 1.8, -4.5), 300, (1.0, 0.7, 0.6), 1.0)
# line art for anime
if LOOK in ("anime", "pencil", "noir", "water", "paper", "spider", "woodblock", "glass", "lowpoly"):
    sc.render.use_freestyle = os.environ.get("NOFS") != "1"; sc.render.line_thickness_mode = "ABSOLUTE"; sc.render.line_thickness = {"anime": 1.1, "pencil": 1.0, "noir": 2.0, "water": 0.8, "paper": 1.6, "spider": 2.4, "woodblock": 2.0, "glass": 3.0, "lowpoly": 0.8}[LOOK] * W / 960
    vl = sc.view_layers[0]; vl.use_freestyle = True; fs = vl.freestyle_settings
    ls = fs.linesets[0] if fs.linesets else fs.linesets.new("lines")
    ls.select_by_visibility = True; ls.select_silhouette = True; ls.select_external_contour = False; ls.select_border = True; ls.select_crease = False
    if ls.linestyle is None: ls.linestyle = bpy.data.linestyles.new("ink")
    if LOOK == "anime" and os.environ.get("LINEDIST", "1") == "1" and "dist" not in ls.linestyle.thickness_modifiers:
        # people sheets r1: on full-figure shots the face lines were as thick as on close-ups and broke the small faces
        # (her eyes read as sunglasses). Anime practice: line weight falls off with distance.
        dm = ls.linestyle.thickness_modifiers.new("dist", "DISTANCE_FROM_CAMERA"); dm.range_min = 1.6; dm.range_max = 7.0
        dm.mapping = "LINEAR"; dm.value_min = 1.0; dm.value_max = float(os.environ.get("LINEFAR", "0.4")); dm.blend = "MULTIPLY"
    if LOOK == "anime" and VARIANT == "ink":
        sc.render.line_thickness = 2.2 * W / 960
        ta = ls.linestyle.thickness_modifiers.new("taper", "ALONG_STROKE"); ta.mapping = "CURVE"
        nz = ls.linestyle.thickness_modifiers.new("brush", "NOISE"); nz.amplitude = 0.7; nz.period = 80
    if LOOK == "anime" and VARIANT == "wash":
        pc = bpy.data.collections.new("bg_noline")
        for o in bpy.data.objects:
            if o.type == "MESH" and not o.hide_render and not _is_person(o) and "bag" not in o.name.lower(): pc.objects.link(o)
        ls.select_by_collection = True; ls.collection = pc; ls.collection_negation = "EXCLUSIVE"
    ls.linestyle.color = {"anime": (0.2, 0.1, 0.12), "pencil": (0.25, 0.25, 0.26), "noir": (0.0, 0.0, 0.0), "water": (0.35, 0.25, 0.25), "paper": (0.98, 0.96, 0.9), "spider": (0, 0, 0), "woodblock": (0.08, 0.1, 0.22), "glass": (0.02, 0.02, 0.02), "lowpoly": (0.15, 0.08, 0.1)}[LOOK]
    if LOOK in ("pencil", "water"):
        tm = ls.linestyle.thickness_modifiers.new("n", "NOISE"); tm.amplitude = 1.2; tm.period = 18
    # no lines on eyeballs (they turned into black 'sunglasses' in the comic test)
    col = bpy.data.collections.new("noline")
    for o in bpy.data.objects:
        if any(k in o.name.lower() for k in ("snow", "flake", "particle", "petal", "leaf_fall", "dust")) or o.name.startswith(("gst", "aflow")) or "chair" in o.name.lower() or "eyeball" in o.name.lower() or o.name.lower().endswith(("eye", "eyes")): col.objects.link(o)
    for o in bpy.data.objects:   # model sheet r1: at small size the lash + eye-mesh outlines closed into black 'sunglasses'
        if o.type == "MESH" and (o.name.endswith("high-poly") or "eyelash" in o.name.lower() or "cornea" in o.name.lower()) and o.name not in col.objects: col.objects.link(o)
    ls.select_by_collection = True; ls.collection = col; ls.collection_negation = "EXCLUSIVE"
    if LOOK == "anime" and os.environ.get("SEAMS", "1") == "1":
        try:
            import garment_detail; garment_detail.apply(sc)
        except Exception as _e:
            import traceback; traceback.print_exc(); print("SEAMS fail", _e)
else:
    sc.render.use_freestyle = False
if os.environ.get("SAVEONLY"):
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in sc.objects:
        if ob.hide_render or ob.type not in ("MESH","CURVES"): continue
        e = ob.evaluated_get(dg)
        n = len(e.data.vertices) if ob.type == "MESH" else len(e.data.points)
        if n > 50000 or ob.name.endswith("_locks"): print("BIG", ob.name, ob.type, n, tuple(round(x,2) for x in ob.dimensions))
    sys.exit(0)
PAINT = HDRI is not None and LOOK == "anime" and os.environ.get("PAINTBG", "1") == "1"
if PAINT: sc.render.film_transparent = True
GSTP = None
if PAINT and (os.environ.get("SPLITGST") == "1" or os.environ.get("GSTLAYER") == "only"):
    # many wedding guests + chairs ran Freestyle out of memory (it builds its view map over every edge in the scene): the guests are
    # rendered in a separate process as their own layer without Freestyle, outlined from the layer's alpha, laid over the couple layer
    _gst = [o for o in bpy.data.objects if not o.hide_render and o.type in ("MESH", "CURVES") and (o.name.startswith(("gst", "aflow")) or "chair" in o.name.lower() or (os.environ.get("GSTBEHIND") == "1" and o.name.startswith(("ground", "petal"))))]   # reverse shots: the lawn goes under the guests, not over them
    if os.environ.get("GSTLAYER") == "only":
        for o in bpy.data.objects:
            if not o.hide_render and o.type in ("MESH", "CURVES", "CURVE") and o not in _gst: o.hide_render = True
        sc.render.use_freestyle = False; bpy.ops.render.render(write_still=False)
        sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_mode = "RGBA"; sc.render.image_settings.color_depth = "8"
        bpy.data.images["Render Result"].save_render(os.path.join(OUT, OUTNAME + "_gst.png"), scene=sc); print("GSTLAYER saved"); sys.exit(0)
    GSTP = os.path.join(OUT, OUTNAME + "_gst.png")
    if not os.path.exists(GSTP): GSTP = None
    for o in _gst: o.hide_render = True
    print("SPLITGST", len(_gst), "guest objects on their own layer", GSTP)
if sc.camera and os.environ.get("FLAKECLEAR", "1") == "1":   # r26 05b/05c: a flake between the lens and his head read as a white stain on his hair
    try:
        _cpos = sc.camera.matrix_world.translation; _hd = []
        for _rn in ("him", "her", "kid"):
            _r = bpy.data.objects.get(_rn)
            if _r and _r.type == "ARMATURE" and "head" in _r.pose.bones: _hd.append(_r.matrix_world @ _r.pose.bones["head"].tail)
        _nh = 0
        for _fo in bpy.data.objects:
            if not _fo.name.startswith("flake") or _fo.hide_render: continue
            for _h in _hd:
                _seg = _h - _cpos; _t = max(0.0, min(1.0, (_fo.location - _cpos).dot(_seg) / max(_seg.length_squared, 1e-9)))
                if (_fo.location - (_cpos + _seg * _t)).length < 0.06 + 0.12 * _t: _fo.hide_render = True; _nh += 1; break
        print("FLAKECLEAR", _nh)
    except Exception as _e: print("FLAKECLEAR fail", _e)
if LOOK == "anime" and os.environ.get("KIDEYECAM", "1") == "1" and sc.camera:   # r20: her eyes slid sideways (read as sly): both eyeballs look into the lens
    try:
        _ebs = [o for o in bpy.data.objects if o.name.startswith("kid_eyeball") and not o.hide_render]
        if len(_ebs) == 2:
            _kr = bpy.data.objects["kid"]; _hc = _kr.matrix_world @ _kr.pose.bones["head"].head
            _fw = ((_ebs[0].matrix_world.translation + _ebs[1].matrix_world.translation) / 2 - _hc).normalized()
            for _eb in _ebs:
                _m3 = _eb.matrix_world.to_3x3().normalized(); _best = None
                for _ax, _v in (("TRACK_X", (1, 0, 0)), ("TRACK_Y", (0, 1, 0)), ("TRACK_Z", (0, 0, 1)), ("TRACK_NEGATIVE_X", (-1, 0, 0)), ("TRACK_NEGATIVE_Y", (0, -1, 0)), ("TRACK_NEGATIVE_Z", (0, 0, -1))):
                    _d = (_m3 @ Vector(_v)).dot(_fw)
                    if _best is None or _d > _best[0]: _best = (_d, _ax)
                _c = _eb.constraints.new("DAMPED_TRACK"); _c.target = sc.camera; _c.track_axis = _best[1]; _c.influence = float(os.environ.get("KIDEYEINF", "0.85"))
            print("KIDEYECAM", _best)
    except Exception as _e: print("KIDEYECAM fail", _e)
try:
    _kb9 = bpy.data.objects.get("kid.body")
    if _kb9: print("PRERENDER kid keys", [(k.name, round(k.value, 2)) for k in _kb9.data.shape_keys.key_blocks if k.name in ("eyeBlinkLeft", "smile_sculpt", "eyeWideLeft")], "show_only", _kb9.show_only_shape_key, "hide", _kb9.hide_render)
except Exception as _e: print("PRERENDER", _e)
def _render_one(OUTNAME):
    try:
        import precheck_people; precheck_people.run(sc)
    except SystemExit: raise
    except Exception as _e: print("PRECHECK error", _e)
    bpy.ops.render.render(write_still=False)
    try: sc.render.image_settings.media_type = "IMAGE"
    except Exception: pass
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "8"
    if PAINT: sc.render.image_settings.color_mode = "RGBA"
    bpy.data.images["Render Result"].save_render(os.path.join(OUT, OUTNAME + ".png"), scene=sc)
    if PAINT:
        _st = {o.name: o.hide_render for o in bpy.data.objects}; _wd = sc.world; _ft = sc.render.film_transparent; _fs = sc.render.use_freestyle; _sm = sc.cycles.samples
        fgp = os.path.join(OUT, OUTNAME + "_fg.png"); os.replace(os.path.join(OUT, OUTNAME + ".png"), fgp)
        sc.world = bpy.data.worlds["world_hdri_keep"]; sc.render.film_transparent = False; sc.render.use_freestyle = False; sc.cycles.samples = 4
        for o in bpy.data.objects:
            if o.type in ("MESH", "CURVES", "LIGHT"): o.hide_render = True
        bpy.ops.render.render(write_still=False); sc.render.image_settings.color_mode = "RGB"
        bgp = os.path.join(OUT, OUTNAME + "_bg.png"); bpy.data.images["Render Result"].save_render(bgp, scene=sc)
        import subprocess; subprocess.run([sys.executable if not sys.executable.endswith("blender") else "python3", "/home/claude/train/post/paint_bg.py", fgp, bgp, os.path.join(OUT, OUTNAME + ".png")] + ([GSTP] if (GSTP and os.environ.get("GSTBEHIND") == "1") else []), check=False)
        if GSTP and os.environ.get("GSTBEHIND") != "1":
            import cv2 as _cv
            _o = _cv.imread(os.path.join(OUT, OUTNAME + ".png")); _g = _cv.imread(GSTP, _cv.IMREAD_UNCHANGED)
            _a = _g[..., 3:4].astype(np.float32) / 255; _o = (_g[..., :3] * _a + _o * (1 - _a)).astype(np.uint8)
            _m = (_g[..., 3] > 128).astype(np.uint8); _k = max(1, int(round(W / 900)))
            _edge = _cv.dilate(_m, np.ones((2 * _k + 1, 2 * _k + 1), np.uint8)) - _cv.erode(_m, np.ones((3, 3), np.uint8))
            _o[_edge > 0] = (30, 26, 51)   # BGR of the anime line colour
            _cv.imwrite(os.path.join(OUT, OUTNAME + ".png"), _o); print("SPLITGST composited")

    if PAINT:   # restore for the next frame (animation)
        for _n, _h in _st.items():
            if _n in bpy.data.objects: bpy.data.objects[_n].hide_render = _h
        sc.world = _wd; sc.render.film_transparent = _ft; sc.render.use_freestyle = _fs; sc.cycles.samples = _sm
        try: sc.render.image_settings.color_mode = "RGBA"
        except Exception: pass

# face expressions above were plain value edits; any shape-key action on the face (rig build keys) overrides them at render time,
# which is why faces read serious/angry in every still (coord. review r50 #9). Key every face value at the render frame.
for _o in bpy.data.objects:
    _sk = _o.data.shape_keys if _o.type == "MESH" and _o.data and _o.data.shape_keys else None
    if _sk is not None and _sk.animation_data and _sk.animation_data.action:
        for _k in _sk.key_blocks[1:]: _k.keyframe_insert("value", frame=sc.frame_current)
        print("FACEKEYS", _o.name)
if os.environ.get("SAMPLE") == "1":   # 10 s sample (dream language from story-v3: slow dolly, life in the faces, train lights sliding past)
    import sample_anim
    if os.environ.get("ANIM") == "generic": sample_anim.setup_generic(sc)
    else: sample_anim.setup(sc)
    if os.environ.get("SAVESTYL"): bpy.ops.wm.save_as_mainfile(filepath=os.environ["SAVESTYL"]); raise SystemExit(0)
_FR = os.environ.get("FRAMES")
if _FR:
    if "," in _FR or "-" not in _FR: _fl = [int(x) for x in _FR.split(",")]   # spot-check list, e.g. FRAMES=1,12,24,36,48,72,120
    else:
        _a, _b = [int(x) for x in _FR.split("-")]; _fl = range(_a, _b + 1, int(os.environ.get("FRAMESTEP", "1")))
    for _f in _fl:   # anime 'on twos': every 2nd frame, each held twice
        sc.frame_set(_f); _render_one(OUTNAME + "_%04d" % _f); print("FRAME", _f)
else:
    _render_one(OUTNAME)
print("SAVED", LOOK)
