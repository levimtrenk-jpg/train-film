"""Stills 8 and 9: home, the daughter (MODE=steps: first steps, MODE=mark: height mark at about 9). Old header: Morning light, the fixed kitchen angle (used again for the timelapse).
He pencils the first height mark on the door frame; she holds the baby (cream knit blanket, tiny red hat: the red echo).
Real room backdrop (Poly Haven interior HDRI, visible), parquet floor, real table, clock and vase models."""
import os, math, random
from dreamlib import *  # noqa
random.seed(8)
os.environ.setdefault("HIMBEARD", "1")   # years after the wedding: short trimmed stubble (the director)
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
    box("mark%d" % i, FX + 0.004, FX + 0.08 + 0.008 * (i % 2), FY - 0.0015, FY, mz, mz + 0.0045, M_PEN)
    box("date%d" % i, FX + 0.012, FX + 0.05, FY - 0.0015, FY, mz + 0.008, mz + 0.016, flat("pencil_grey%d" % i, (0.35, 0.35, 0.36), rough=0.7))
# old scuffs and a chip on the trim (real imperfections)
for i in range(6):
    z = random.uniform(0.2, 1.6)
    box("scuff%d" % i, FX + 0.01, FX + random.uniform(0.02, 0.06), FY - 0.001, FY, z, z + random.uniform(0.002, 0.006), flat("scuff%d" % i, (0.55, 0.53, 0.5), rough=0.8))

# her red crossbody on the hook rail by the door (the director Dec 22: the bag recurs through the film, hung at the entrance)
if os.environ.get("HOOKBAG", "1") == "1":
    import bag2
    _hx = FX + float(os.environ.get("HOOKX", "-0.32")); _hz = 1.62; _wy = FY + 0.06
    _oak = flat("hook_rail", (0.32, 0.2, 0.11), rough=0.55, bump=0.3, bscale=200)
    box("hook_rail", _hx - 0.22, _hx + 0.22, _wy - 0.022, _wy, _hz - 0.04, _hz + 0.04, _oak, bev=0.004)
    _brass = bpy.data.materials.get("bag_gold") or flat("brass", (0.7, 0.5, 0.25), rough=0.3)
    for _k, _dx in enumerate((-0.15, 0.0, 0.15)):
        tube("hook%d" % _k, [(_hx + _dx, _wy - 0.02, _hz), (_hx + _dx, _wy - 0.05, _hz - 0.005), (_hx + _dx, _wy - 0.06, _hz + 0.02)], 0.004, _brass, res=6)
    bag2.make_crossbody(yaw=math.radians(4), mode="hang", hook=(_hx, _wy - 0.055, _hz + 0.008), name="her_bag_hook")
# lived-in wall: a framed picture and the wall clock
try:
    pass  # the empty picture frame read as a black TV; left out
    wc = import_gltf("wall_clock"); wc.location = (0.45, FY + 0.05, 1.95); wc.rotation_euler = (0, 0, 0)
except Exception as e:
    print("NOWALLDECO", e)
# ---------- lived-in room (the director: the room was empty and flat). Minimum: furniture against the wall, 2+ photos,
# a rug, toys on the floor, a warm practical lamp ----------
PH = "/home/claude/anim-engine/films/violin/assets/photos/"
def photo(name, img, x, z, w, h, y=FY + 0.055):
    m, nt, b = new_mat(name); ti = nt.nodes.new("ShaderNodeTexImage"); ti.image = bpy.data.images.load(PH + img)
    nt.links.new(ti.outputs[0], b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.35
    box(name + "_frame", x - w / 2 - 0.025, x + w / 2 + 0.025, y - 0.02, y, z - 0.025, z + h + 0.025, flat(name + "_wood", (0.25, 0.16, 0.1), rough=0.5))
    import bmesh as _bm
    me = bpy.data.meshes.new(name); bm = _bm.new(); uv = bm.loops.layers.uv.new("UVMap")
    vs = [bm.verts.new(v) for v in ((x - w / 2, y - 0.021, z), (x + w / 2, y - 0.021, z), (x + w / 2, y - 0.021, z + h), (x - w / 2, y - 0.021, z + h))]
    f = bm.faces.new(vs)
    for lp, c in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): lp[uv].uv = c
    bm.to_mesh(me); ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob); me.materials.append(m)
    return ob
photo("ph_a", "photo0.jpg", -0.55, 1.45, 0.3, 0.22); photo("ph_b", "photo1.jpg", -0.15, 1.52, 0.22, 0.28); photo("ph_c", "photo2.jpg", 0.35, 1.48, 0.26, 0.2)
for _nm, _loc, _rz in (("wooden_bookshelf_worn", (-1.7, FY - 0.12, 0.0), 0), ("drawer_cabinet", (-0.85, FY - 0.15, 0.0), 0), ("potted_plant_01", (-0.25, FY - 0.12, 0.0), 0)):   # along the wall, clear of the people
    try:
        _ob = import_gltf(_nm)
        if _ob: _ob.location = _loc; _ob.rotation_euler = (0, 0, math.radians(_rz))
    except Exception as e: print("NOPROP", _nm, e)
bpy.context.view_layer.update()
try:
    _dc = bpy.data.objects.get("drawer_cabinet")
    _dtop = max((_dc.matrix_world @ Vector(c)).z for c in _dc.bound_box) if _dc else 0.8
    _lm = import_gltf("desk_lamp_arm_01"); _lm.location = (-0.7, FY - 0.2, _dtop)
    light("POINT", "lamp_warm", (-0.7, FY - 0.3, _dtop + 0.35), 18, (1.0, 0.72, 0.45), size=0.06)
    _sf = import_gltf("standing_picture_frame_01"); _sf.location = (-1.0, FY - 0.2, _dtop)
except Exception as e: print("NOLAMP", e)
M_RUG = flat("rug", (0.42, 0.18, 0.12), rough=0.95, bump=0.6, bscale=700)
box("rug", -0.6, 0.9, -1.3, -0.1, 0.0, 0.008, M_RUG, bev=0.003)
_toy = [((0.62, -0.75), 0.075, (0.85, 0.65, 0.08)), ((-0.3, -0.95), 0.05, (0.15, 0.4, 0.75))]
for _i, ((_x, _y), _r, _c) in enumerate(_toy): sphere("toyball%d" % _i, _r, (_x, _y, 0.008 + _r), mat=flat("toy%d" % _i, _c, rough=0.4), sub=3)
for _i in range(4):   # a few wooden blocks, one toppled
    _x = 0.1 + 0.07 * _i + random.uniform(-0.02, 0.02); _y = -1.0 + random.uniform(-0.05, 0.05)
    _b = box("block%d" % _i, _x, _x + 0.05, _y, _y + 0.05, 0.008, 0.058, flat("blk%d" % _i, random.choice([(0.7, 0.1, 0.08), (0.1, 0.35, 0.6), (0.85, 0.7, 0.2), (0.2, 0.5, 0.25)]), rough=0.6), bev=0.004)
    _b.rotation_euler.z = random.uniform(0, 0.8)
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
    # first steps: he stands right BEHIND her (same facing), bent over, holding her raised hands; she walks toward her mother.
    # (beside her at 0.34 m his hands could not reach down to her and met her mother's hands instead)
    _db = float(os.environ.get("DADBACK", "0.2"))
    him, her = couple((0.05 + 0.866 * _db, -0.25 + 0.5 * _db, 0.0), math.radians(-60), (-0.6, -0.62, 0.0), math.radians(118))
else:
    him, her = couple((FX + float(os.environ.get("DADX", "0.34")), FY - 0.14, 0.0), math.radians(float(os.environ.get("DADYAW", "-72"))), (FX - 0.8, FY - 0.65, 0.0), math.radians(55))   # he stands beside her, side-on: his face toward the camera, not his back
for o in her.children_recursive:
    if "sweater" in o.name: recolor(o, (0.17, 0.21, 0.36))   # a deep blue sweater this year; dark like her trousers, so nothing light can show at the hips
for o in him.children_recursive:
    if "casualsuit" in o.name:
        # at home, not a suit (the director): the top becomes a soft knit cardigan, the trousers jeans
        _knit = knit_wool("dad_cardigan", (0.42, 0.35, 0.27))   # oatmeal shawl cardigan: warm light knit reads as home wear, a grey-green one read as a blazer
        for _n in _knit.node_tree.nodes:
            if _n.type == "MAPPING": _n.inputs["Scale"].default_value = (38, 36, 1)   # the suit UV spans the whole garment: stitches came out 2 cm chevrons
        # real denim (the director: trousers need texture): diagonal 3x1 twill on UV, indigo warp with lighter weft flecks,
        # slub noise, soft fading, bump from the weave + broad creases
        _den = bpy.data.materials.new("dad_jeans"); _den.use_nodes = True; _dn = _den.node_tree; _db = _dn.nodes["Principled BSDF"]
        _tc = _dn.nodes.new("ShaderNodeTexCoord")
        _tw = _dn.nodes.new("ShaderNodeTexWave"); _tw.wave_type = "BANDS"; _tw.bands_direction = "DIAGONAL"; _tw.inputs["Scale"].default_value = 420; _tw.inputs["Distortion"].default_value = 1.5
        _sl = _dn.nodes.new("ShaderNodeTexNoise"); _sl.inputs["Scale"].default_value = 90; _sl.inputs["Detail"].default_value = 10
        _fd = _dn.nodes.new("ShaderNodeTexNoise"); _fd.inputs["Scale"].default_value = 4; _fd.inputs["Detail"].default_value = 3
        for _n in (_tw, _sl, _fd): _dn.links.new(_tc.outputs["UV"], _n.inputs[0])
        _ramp = _dn.nodes.new("ShaderNodeValToRGB"); _ramp.color_ramp.elements[0].color = (0.03, 0.05, 0.11, 1); _ramp.color_ramp.elements[1].color = (0.16, 0.2, 0.3, 1)
        _ramp.color_ramp.elements[0].position = 0.35; _ramp.color_ramp.elements[1].position = 0.85
        _mxa = _dn.nodes.new("ShaderNodeMath"); _mxa.operation = "MULTIPLY_ADD"; _mxa.inputs[1].default_value = 0.55
        _dn.links.new(_tw.outputs["Fac"], _mxa.inputs[0]); _dn.links.new(_sl.outputs[0], _mxa.inputs[2])
        _fm = _dn.nodes.new("ShaderNodeMath"); _fm.operation = "MULTIPLY_ADD"; _fm.inputs[1].default_value = 0.35
        _dn.links.new(_fd.outputs[0], _fm.inputs[0]); _dn.links.new(_mxa.outputs[0], _fm.inputs[2])
        _dn.links.new(_fm.outputs[0], _ramp.inputs[0]); _dn.links.new(_ramp.outputs[0], _db.inputs["Base Color"])
        _db.inputs["Roughness"].default_value = 0.9
        _dbp = _dn.nodes.new("ShaderNodeBump"); _dbp.inputs["Strength"].default_value = 0.5; _dbp.inputs["Distance"].default_value = 0.0015
        _dn.links.new(_mxa.outputs[0], _dbp.inputs["Height"]); _dn.links.new(_dbp.outputs[0], _db.inputs["Normal"])
        o.data.materials.clear(); o.data.materials.append(_knit); o.data.materials.append(_den)
        # split below the jacket hem: +0.04 painted the cardigan hem denim (light band)
        _pz = him.data.bones["pelvis"].head_local.z + float(os.environ.get("DADSPLIT", "-0.12")); _iw = him.matrix_world.inverted() @ o.matrix_world
        for _f in o.data.polygons: _f.material_index = 1 if (_iw @ _f.center).z < _pz else 0
# the daughter: the same face family as her mother, child proportions (small body, larger head, short neck)
# 6-7 y girl: head ~1/6 of height (adult 1/7.5); a scaled adult with head 1.0 read "30 years old" (the director)
KS, HS_, HAIRL = (0.5, 1.22, 0.16) if MODE == "steps" else (0.76, float(os.environ.get("KHS9", "1.16")), 0.26)
os.environ["HAIRLEN"] = str(HAIRL)
kid_loc = (0.05, -0.25, 0.0) if MODE == "steps" else (FX + 0.045, FY - 0.11, 0.0)
kid_yaw = math.radians(-60) if MODE == "steps" else math.radians(0)
kid = _pp.person("girl", loc=kid_loc, yaw=kid_yaw, pose="stand", suffix="kid", scale=1.0, val=0.58, tint=(1.0, 0.97, 0.92))
bpy.context.view_layer.update()
print("KIDPARTS", [o.name for o in kid.children_recursive])
_kbody = [o for o in kid.children_recursive if o.name.endswith(".body")][0]
leads.skin_polish(_kbody)
# a CHILD's face, not a scaled-down woman's (the director: "the girl looks very weird"): rounder fuller cheeks, small soft chin,
# narrow short jaw, small upturned nose with a low flat bridge, rounder forehead, smaller mouth
if os.environ.get("KIDFACE", "1") == "1":
    leads.reshape_face(_kbody, kid, [
        ((0, -0.095, -0.03), 0.04, (0, 0.008, 0.009), False),          # chin back and up: small, soft
        ((0.055, -0.04, -0.012), 0.05, (-0.011, 0.0, 0.007), True),     # short narrow jaw
        ((0.05, -0.088, 0.03), 0.035, (0.005, -0.007, 0.0), True),      # full round cheeks
        ((0, -0.128, 0.047), 0.025, (0, 0.007, 0.004), False),          # small upturned nose
        ((0, -0.118, 0.08), 0.022, (0, 0.005, 0.0), False),             # low flat nose bridge
        ((0, -0.1, 0.13), 0.055, (0, -0.007, 0.005), False),            # rounder, fuller forehead
        ((0.024, -0.104, 0.003), 0.011, (-0.003, 0.0, 0.0), True),      # smaller mouth
    ])
    for _bn in ("clavicle_l", "clavicle_r"):   # narrow child shoulders
        _pb = kid.pose.bones.get(_bn)
        if _pb:
            _pb.scale = (0.85, 0.85, 0.85)
            for _fr in (0, 1, 60, 200): _pb.keyframe_insert("scale", frame=_fr)
for _o in kid.children_recursive:   # her mother's dark brown hair (orange crown otherwise: melanin .55/redness .45)
    if "hair" in _o.name.lower() or "strands" in _o.name.lower() or "bob" in _o.name.lower():
        for _m in getattr(_o.data, "materials", []) or []:
            if _m and _m.use_nodes:
                for _n in _m.node_tree.nodes:
                    if _n.type == "BSDF_HAIR_PRINCIPLED":
                        if "Melanin" in _n.inputs: _n.inputs["Melanin"].default_value = 0.88
                        if "Melanin Redness" in _n.inputs: _n.inputs["Melanin Redness"].default_value = 0.2
_keye = [o for o in kid.children_recursive if o.name.endswith("high-poly")]
if _keye: leads.new_eyes(kid, _keye[0], iris=(0.035, 0.02, 0.009), iris2=(0.15, 0.085, 0.035))   # her mother's brown eyes
for o in kid.children_recursive:
    n = o.name.lower()
    if o.type != "MESH" or ".body" in n or "eye" in n or "hair" in n or "brow" in n or "lash" in n or "teeth" in n or "tongue" in n: continue
    if any(k in n for k in ("shoe", "boot", "sneaker")): recolor(o, (0.5, 0.03, 0.04))
    elif any(k in n for k in ("pant", "jean", "trouser", "short", "skirt", "legging")): recolor(o, (0.86, 0.84, 0.8))
    else: recolor(o, (0.5, 0.03, 0.04))       # the little red sweater-dress
LEG = 0.82 if MODE == "steps" else float(os.environ.get("KLEG9", "0.93"))   # child legs shorter relative to the trunk
_sc = {"head": (HS_, HS_, HS_), "neck_01": (1.0, 0.8, 1.0), "thigh_l": (1.08, LEG, 1.08), "thigh_r": (1.08, LEG, 1.08)}
if MODE != "steps":   # no adult hips/waist on a child: narrower pelvis, straighter trunk
    _sc["pelvis"] = (0.86, 1.0, 0.92); _sc["spine_01"] = (1.06, 1.0, 1.0)
for bn in kid.pose.bones.keys():
    if "breast" in bn.lower(): _sc[bn] = (0.3, 0.3, 0.3)
print("KIDBONES", [b for b in kid.pose.bones.keys() if "breast" in b.lower()])
for bn, sc_ in _sc.items():
    pb = kid.pose.bones.get(bn)
    if not pb: continue
    pb.scale = sc_
    for fr in (0, 1, 60, 200): pb.keyframe_insert("scale", frame=fr)
for o in kid.children_recursive:
    if "sweater" in o.name: recolor(o, (0.5, 0.03, 0.04))       # the little red dress
    if "pants" in o.name: recolor(o, (0.86, 0.84, 0.8) if MODE == "steps" else (0.16, 0.22, 0.36))   # white tights for the toddler; jeans at 9 (white read bulky)
    if "pants" in o.name and MODE != "steps" and bpy.data.materials.get("dad_jeans"):
        # real denim for her too (flat blue read as plastic): same weave, a lighter wash
        _kj = bpy.data.materials["dad_jeans"].copy(); _kj.name = "kid_jeans"
        for _n in _kj.node_tree.nodes:
            if _n.type == "VALTORGB":
                _n.color_ramp.elements[0].color = (0.07, 0.11, 0.2, 1); _n.color_ramp.elements[1].color = (0.3, 0.38, 0.52, 1)
            if _n.type == "TEX_WAVE": _n.inputs["Scale"].default_value = 520
        o.data.materials.clear(); o.data.materials.append(_kj)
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
# child proportions (the director: head too big, adult body). Real ratios: head height / body height ~0.25 at 1 yr, ~0.155 at 9.
# Measure the head (vertex group "head") and scale the head bone to the target, then refit the height.
def _kid_ratio():
    _off = [m for m in _kb.modifiers if m.type != "ARMATURE" and m.show_viewport]   # indices must match the base mesh (known lesson)
    for m in _off: m.show_viewport = False
    bpy.context.view_layer.update()
    _dg = bpy.context.evaluated_depsgraph_get(); _ke = _kb.evaluated_get(_dg); _km = _ke.to_mesh()
    _gi = _kb.vertex_groups["head"].index if "head" in _kb.vertex_groups else None
    _az = []; _hz = []
    for v in _km.vertices:
        z = (_ke.matrix_world @ v.co).z; _az.append(z)
    if _gi is not None:
        for v in _kb.data.vertices:
            if any(g.group == _gi and g.weight > 0.5 for g in v.groups): _hz.append(_az[v.index] if v.index < len(_az) else None)
    _hz = [z for z in _hz if z is not None]
    _ke.to_mesh_clear()
    for m in _off: m.show_viewport = True
    H = max(_az) - min(_az); hh = (max(_hz) - min(_hz)) if _hz else 0.0
    return H, hh
_tr = float(os.environ.get("KHEADR", "0.23" if MODE == "steps" else "0.17"))   # 6 y: head ~1/5.9 of height
for _it in range(2):
    _H, _hh = _kid_ratio()
    print("KIDRATIO", _it, round(_hh / _H, 3) if _H else None, "target", _tr)
    if not _hh: break
    _pb = kid.pose.bones["head"]; _k = max(0.75, min(1.25, _tr / (_hh / _H)))
    _pb.scale = tuple(c * _k for c in _pb.scale)
    for fr in (0, 1, 60, 200): _pb.keyframe_insert("scale", frame=fr)
    _H2, _ = _kid_ratio(); _f2 = KH / _H2; kid.scale = tuple(c * _f2 for c in kid.scale)
for _o in (her,):
    for _c in _o.children_recursive:
        for _m in getattr(_c, "modifiers", []):
            if _m.name == "hem_over_pants": _m.offset = 0.009
            if _m.name == "waist_snug": _m.offset = -0.008
    # standing: pants go all the way up under the sweater (the 'Hide under top' mask opened a gap that showed the
    # body's waist band like underwear below the hem); the sweater stays outside them via leads.sweater_outside
    for _c in _o.children_recursive:
        for _m in getattr(_c, "modifiers", []):
            if _m.name == "Hide under top": _m.show_render = False; _m.show_viewport = False
            if _m.name in ("hem_hug", "hem_down") and os.environ.get("HEMSTAND", "1") == "1": _m.show_render = False; _m.show_viewport = False   # seated-hem fixes pull a standing hem into a V at the crotch
    # (sweater lower half outside body/pants now comes from leads.sweater_outside; a second copy here doubled the shrinkwrap and tore the hem)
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
    # first steps: he walks behind her holding both her hands up; she toddles toward her mother, who crouches with arms open
    KR = kid.matrix_world.to_3x3().normalized(); HR = her.matrix_world.to_3x3().normalized()
    # SHARED GRIP POINTS (recipe): pick one point per side above and in front of her shoulder; her wrist goes there,
    # his wrist goes 5 cm above it, so his hand closes over hers. (Chasing each other's IK left 7-15 cm gaps.)
    # grip points BY MEASUREMENT (guessed offsets put her hands on her own head 4 times): her hand goes along
    # (up 1, out 0.45, forward 0.35) at 85 % of HER measured arm length, so her arm is raised, bent a little, away from her head
    _G = {}
    _kL = (kid.data.bones["upperarm_l"].length + kid.data.bones["lowerarm_l"].length) * kid.matrix_world.to_scale().x
    print("KIDARM", round(_kL, 3))
    for s_, sx in (("l", 1), ("r", -1)):
        _dir = (Vector((0, 0, 1.0)) + KR @ Vector((sx * 0.45, -0.35, 0.0))).normalized()
        _G[s_] = bw(kid, "upperarm_" + s_) + _dir * (_kL * float(os.environ.get("KREACH", "0.85")))
        arm_to(kid, s_, _G[s_], bw(kid, "upperarm_" + s_) + KR @ Vector((sx * 0.4, 0.2, -0.1)))
        arm_to(him, s_, _G[s_] + Vector((0, 0, 0.04)), bw(him, "spine_02") + KR @ Vector((sx * 0.4, 0.5, -0.5)))
    # her mother leans in with both arms open toward her
    for s_, sx in (("l", 1), ("r", -1)):
        arm_to(her, s_, bw(her, "upperarm_" + s_) + HR @ Vector((sx * 0.24, -0.32, -0.2)), bw(her, "upperarm_" + s_) + HR @ Vector((sx * 0.5, 0.1, -0.5)))
    _pp.hand_shape(her, "l", 0.08); _pp.hand_shape(her, "r", 0.1)   # open welcoming hands, not fists
    # he bends forward over her to hold her raised hands (standing upright his hands stayed 15 cm above hers)
    for _bn, _deg in (("spine_01", float(os.environ.get("BEND1", "16"))), ("spine_02", float(os.environ.get("BEND2", "16"))), ("spine_03", 10)):
        _pb = him.pose.bones[_bn]; _pb.rotation_mode = "XYZ"; _pb.rotation_euler.x += math.radians(_deg)
    for _bn in ("thigh_l", "thigh_r"):
        _pb = him.pose.bones[_bn]; _pb.rotation_mode = "XYZ"; _pb.rotation_euler.x -= math.radians(14)
    bpy.context.view_layer.update()
    _hL = (him.data.bones["upperarm_l"].length + him.data.bones["lowerarm_l"].length) * him.matrix_world.to_scale().x
    for _it in range(20):   # bend over her until both grips are within 85 % of his arm (else his arms lock straight, short of her)
        _far = max((_G[s_] - bw(him, "upperarm_" + s_)).length for s_ in ("l", "r"))
        if _far <= 0.85 * _hL: break
        for _bn in ("spine_01", "spine_02"):
            _pb = him.pose.bones[_bn]; _pb.rotation_mode = "XYZ"; _pb.rotation_euler.x += math.radians(1.5)
        bpy.context.view_layer.update()
    print("DADREACH", round(_far / _hL, 2))
    print("HOLDGAP", [round((bw(him, "lowerarm_" + s_, tail=True) - bw(kid, "lowerarm_" + s_, tail=True)).length, 3) for s_ in ("l", "r")])   # wrist to wrist (target 0.05)
    look(him, kh); look(her, kh + Vector((0, 0, float(os.environ.get("HERLOOKZ", "0.3")))))   # a gentler downward look: chin-to-chest showed only the top of her head and the hair read as a hood
else:
    # the height mark: she stands back to the frame, he pencils the line on top of her head; her mother watches
    # the mark sits at the TOP of her head: the head bone's tail (crown), not 16 cm above the neck-base bone head
    # (that put the mark, his hand and his forearm inside her hair, precheck "arm passes through face")
    _ktop = max(bw(kid, "head", tail=True).z, kh.z + 0.18)
    mk = Vector((FX + 0.04, FY - 0.01, _ktop + float(os.environ.get("MKUP", "0.012"))))
    print("KIDTOP", round(kh.z, 3), round(bw(kid, "head", tail=True).z, 3))
    _da = os.environ.get("DADARM", "r")   # the arm on the girl's side; the left one swept across her face (precheck 0.08 m)
    arm_to(him, _da, mk + Vector((-0.02, -0.03, 0.0)), bw(him, "upperarm_" + _da) + Vector((float(os.environ.get("EPX", "0.3")), -0.3, -0.35)))   # pole out to HIS side and toward camera: elbow bends beside him, forearm comes in from the side above her head (pole straight down swept the arm across her face, precheck 0.08 m)
    bpy.context.view_layer.update()
    _pd = (bw(him, "hand_" + _da, tail=True) - mk); _pd = _pd.normalized() if _pd.length > 0.01 else Vector((0.6, -0.3, 0.3)).normalized()
    tube("pencil", [tuple(mk + _pd * 0.14), tuple(mk + _pd * 0.003)], 0.0045, flat("pencil", (0.85, 0.65, 0.12), rough=0.5), res=6)
    KR = kid.matrix_world.to_3x3().normalized()
    for s_, sx in (("l", 1), ("r", -1)):
        # standing straight against the frame, arms down at her sides
        arm_to(kid, s_, bw(kid, "upperarm_" + s_) + KR @ Vector((sx * 0.06, 0.0, 0.0)) + Vector((0, 0, -0.42)), bw(kid, "upperarm_" + s_) + KR @ Vector((sx * 0.2, 0.3, -0.2)))
    HR = her.matrix_world.to_3x3().normalized()
    # arms loosely folded: right hand resting on her left upper arm, left hand under her right forearm (hands always touch something)
    _ual = bw(her, "upperarm_l").lerp(bw(her, "upperarm_l", tail=True), 0.55) + HR @ Vector((0.0, -0.05, 0.0))
    arm_to(her, "r", _ual, bw(her, "upperarm_r") + HR @ Vector((-0.3, 0.1, -0.35)))
    bpy.context.view_layer.update()
    _far = bw(her, "lowerarm_r").lerp(bw(her, "lowerarm_r", tail=True), 0.45) + HR @ Vector((0.0, -0.035, -0.03))
    arm_to(her, "l", _far, bw(her, "upperarm_l") + HR @ Vector((0.3, 0.1, -0.35)))
    look(him, mk); look(her, kh + Vector((0, 0, 0.1)))
for _r, _amt in ((her, 0.45), (him, 0.35), (kid, 0.5)):
    for _o in _r.children_recursive:
        if _o.name.endswith(".body") and _o.data.shape_keys:
            _kb = _o.data.shape_keys.key_blocks
            for _k, _v in (("mouthSmileLeft", _amt), ("mouthSmileRight", _amt), ("cheekSquintLeft", _amt * 0.5), ("cheekSquintRight", _amt * 0.5), ("eyeSquintLeft", 0.15), ("eyeSquintRight", 0.15)):
                if _k in _kb: _kb[_k].value = _v
mid = (bw(him, "head") + bw(her, "head") + bw(kid, "head")) / 3

# ---------- morning light: low warm sun from a window on the right, soft fill ----------
light("SUN", "sun", (0, 0, 10), float(os.environ.get("SUN", "1.4")), (1.0, 0.8, 0.6), size=2.0,
      rot=(math.radians(68), 0, math.radians(float(os.environ.get("SUNZ", "60")))))
light("AREA", "fill", mid + Vector((-0.6, -2.2, 0.4)), float(os.environ.get("FILL", "25")), (1.0, 0.9, 0.8), size=2.0, look=tuple(mid))
c0 = Vector(tuple(float(v) for v in os.environ.get("CAM", "-0.1,-3.1,1.05" if MODE == "steps" else "0.55,-2.6,1.05").split(",")))
aim = Vector(tuple(float(v) for v in os.environ.get("AIM", "-0.05,-0.2,0.75" if MODE == "steps" else "0.85,0.1,1.0").split(",")))
cam, cd = camera(tuple(c0), tuple(aim), lens=float(os.environ.get("LENS", "32")), fstop=2.8, focus=(mid - c0).length)
render()
