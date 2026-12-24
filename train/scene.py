"""Train-dream style test: night metro car, him and her on facing benches, her smile + red scarf.
One Cycles render with passes; styles are made from the passes in styles.py."""
import os, sys, math, time
os.environ.setdefault("HUMANS", "/home/claude/b3d/humans")
sys.path.insert(0, "/home/claude/anim-engine/films/violin")
import lib
from lib import *  # noqa
import bpy
from mathutils import Vector
import people
sys.path.insert(0, os.environ["HUMANS"])
import hface, hacts

sc = lib.sc
sc.cycles.samples = int(os.environ.get("SMP", "64"))
if os.environ.get("NODN"): sc.cycles.use_denoising = False
sc.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"; sc.cycles.denoising_prefilter = "ACCURATE"
RX, RY = int(os.environ.get("W", "1920")), int(os.environ.get("H", "1080"))
sc.render.resolution_x, sc.render.resolution_y = RX, RY
sc.render.resolution_percentage = 100
sc.view_settings.look = "None" if False else sc.view_settings.look
L, W, HGT = 11.0, 2.84, 2.32      # car length, width, height (m)
YW = W / 2

# ---------- materials ----------
def fabric():
    m, nt, b = new_mat("moquette")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (9, 9, 9)
    nt.links.new(tc.outputs["Object"], mp.inputs[0])
    ck = nt.nodes.new("ShaderNodeTexChecker"); ck.inputs["Scale"].default_value = 3.0
    ck.inputs["Color1"].default_value = (0.025, 0.045, 0.085, 1); ck.inputs["Color2"].default_value = (0.04, 0.065, 0.11, 1)
    nt.links.new(mp.outputs[0], ck.inputs[0])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 900; nz.inputs["Detail"].default_value = 8
    nt.links.new(tc.outputs["Object"], nz.inputs[0])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 0.35
    nt.links.new(ck.outputs[0], mx.inputs[6]); nt.links.new(nz.outputs[1], mx.inputs[7])
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.95
    set_in(b, "Sheen Weight", 0.5)
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.25; bp.inputs["Distance"].default_value = 0.001
    nt.links.new(nz.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m

M_FLOOR = flat("floor_rubber", (0.11, 0.11, 0.115), rough=0.8, bump=0.25, bscale=400)
M_WALL = flat("wall_laminate", (0.46, 0.47, 0.44), rough=0.62, bump=0.03, bscale=60)
M_CEIL = flat("ceiling", (0.72, 0.72, 0.7), rough=0.7)
M_STEEL = flat("steel_pole", (0.62, 0.63, 0.64), rough=0.38, metal=1.0, bump=0.04, bscale=800)
M_DARK = flat("dark_trim", (0.03, 0.03, 0.035), rough=0.7)
M_SEAT = fabric()
M_GLASS = glass("window_glass")
def knit_wool(name, col):
    """Red wool knit: UV-mapped stockinette height map (stitches ~5.5 mm), valleys darker, fuzzy sheen."""
    m, nt, b = new_mat(name)
    uv = nt.nodes.new("ShaderNodeUVMap"); uv.uv_map = "UVMap"
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (float(os.environ.get("KNITS", "30")), float(os.environ.get("KNITS", "30")) * 0.97, 1)   # ~4 mm stitches; 11.4 printed a 1 cm chevron
    nt.links.new(uv.outputs[0], mp.inputs[0])
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = bpy.data.images.load("/home/claude/train/posters/knit_h.png")
    t.image.colorspace_settings.name = "Non-Color"; nt.links.new(mp.outputs[0], t.inputs[0])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 40; nz.inputs["Detail"].default_value = 4
    nt.links.new(mp.outputs[0], nz.inputs[0])
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].color = (col[0] * 0.5, col[1] * 0.4, col[2] * 0.4, 1); cr.color_ramp.elements[1].color = (*col, 1)   # lower contrast than the old 0.38
    nt.links.new(t.outputs[0], cr.inputs[0])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 0.25
    nt.links.new(cr.outputs[0], mx.inputs[6]); nt.links.new(nz.outputs[1], mx.inputs[7])
    nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.92
    set_in(b, "Sheen Weight", 0.25); set_in(b, "Sheen Roughness", 0.5); set_in(b, "Sheen Tint", (0.9, 0.2, 0.2, 1))
    set_in(b, "Specular IOR Level", 0.25)
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; bp.inputs["Distance"].default_value = 0.0015
    nt.links.new(t.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m
M_RED = knit_wool("scarf_red_wool", (0.5, 0.028, 0.032))
M_BOOKC = flat("book_cloth", (0.16, 0.2, 0.15), rough=0.85, bump=0.1, bscale=500)
M_PAGES = flat("book_pages", (0.78, 0.74, 0.64), rough=0.9, bump=0.06, bscale=3000)

def emis(name, col, strength):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (*col, 1)
    set_in(b, "Emission Color", (*col, 1)); set_in(b, "Emission Strength", strength)
    return m

M_TUBE = emis("fluoro_diffuser", (0.86, 0.96, 1.0), 5.0)
M_ADS = [flat("ad%d" % i, c, rough=0.7) for i, c in enumerate(
    [(0.55, 0.42, 0.18), (0.18, 0.3, 0.42), (0.5, 0.5, 0.48), (0.24, 0.38, 0.27), (0.6, 0.55, 0.5)])]

# ---------- car (rebuilt from references, car.py) ----------
sys.path.insert(0, '/home/claude/train')
import car
M_SEAT = car.build(L, W, HGT, M_GLASS, M_DARK, M_TUBE, emis)
# outside: dark tunnel wall with a few cables and sparse lamps (seen through the windows)
for s in (-1, 1):
    y = s * (YW + 0.9)
    box("tunnel%d" % s, -L, L, y - 0.05, y + 0.05, -1, 4, flat("tunnel", (0.025, 0.024, 0.022), rough=0.9, bump=0.4, bscale=40))
    for j in range(4):
        cyl("cable%d_%d" % (s, j), 0.012, 2 * L, loc=(0, y - s * 0.06, 1.2 + j * 0.09), mat=M_DARK, n=8, rot=(0, math.radians(90), 0))
    for lx in (-4.0, 3.5):
        box("tlamp%d_%.0f" % (s, lx), lx, lx + 0.35, y - s * 0.07, y - s * 0.05, 1.55, 1.62, emis("tlamp", (1.0, 0.62, 0.3), 6.0))


# ---------- people ----------
MAN_X, WOM_X = -0.55, 0.85
people.POSES["sit"] = ("13_01.bvh", int(os.environ.get("SITFR", "2100")))
NEXT = os.environ.get("NEXT") == "1"   # still 4: he has moved across to sit beside her
man = people.person("man", loc=((WOM_X - 0.6, -YW + 0.27, -0.10) if NEXT else (MAN_X, YW - 0.30, -0.10)), yaw=(math.pi if NEXT else 0.0), pose="sit", suffix="him", val=0.5)
wom = people.person("woman", loc=(WOM_X, -YW + 0.26, -0.04), yaw=math.pi, pose="sit", suffix="her", val=0.55,
                    tint=(1.0, 0.97, 0.92))
bpy.context.view_layer.update()
for _r, _pz in ((man, 0.59), (wom, 0.585)):   # pelvis just above the seat cushion (seat top 0.46)
    _r.location.z += _pz - (_r.matrix_world @ _r.pose.bones["pelvis"].head).z
bpy.context.view_layer.update()
_hc = bpy.data.objects.get("him.short02")
if _hc is not None and os.environ.get("STYLE", "real") in ("real", "anime") and os.environ.get("MANCARD", "0") == "1":
    _hc.hide_render = False
    _hm = flat("him_hair_base", (0.022, 0.016, 0.012), rough=0.55, bump=0.3, bscale=2500)
    _hc.data.materials.clear(); _hc.data.materials.append(_hm)
    _dm = _hc.modifiers.new("in", "DISPLACE"); _dm.strength = -0.004; _dm.mid_level = 0.0

# her sweater hem flared out over the hip when seated: pull the lowest band of the sweater onto the body
def hem_fix(_rig, key, amt):
    _sw = [o for o in _rig.children_recursive if key in o.name][0]
    _bd = [o for o in _rig.children_recursive if o.name.endswith(".body")][0]
    zs = [v.co.z for v in _sw.data.vertices]; z0, z1 = min(zs), max(zs); band = (z1 - z0) * 0.22
    hem = _sw.vertex_groups.new(name="hem")
    for v in _sw.data.vertices:
        w = 1.0 - (v.co.z - z0) / band
        if w > 0: hem.add([v.index], min(1.0, w * 1.4), "REPLACE")
    dn = _sw.modifiers.new("hem_down", "DISPLACE"); dn.vertex_group = "hem"; dn.direction = "Z"; dn.space = "LOCAL"
    dn.strength = -amt; dn.mid_level = 0.0
    sw = _sw.modifiers.new("hem_hug", "SHRINKWRAP"); sw.target = _bd; sw.vertex_group = "hem"
    sw.wrap_method = "NEAREST_SURFACEPOINT"; sw.wrap_mode = "ABOVE_SURFACE"; sw.offset = 0.007
    _j = [m.type for m in _sw.modifiers].index("ARMATURE")
    _sw.modifiers.move([m.name for m in _sw.modifiers].index("hem_down"), _j); _j = [m.type for m in _sw.modifiers].index("ARMATURE")
    _sw.modifiers.move([m.name for m in _sw.modifiers].index("hem_hug"), _j + 1)
    # the hem always lies OVER the trousers (never sinks into them): push it outside the trouser surface
    _pn = [o for o in _rig.children_recursive if o.type == "MESH" and ("pants" in o.name or "trouser" in o.name)]
    if _pn:
        s2 = _sw.modifiers.new("hem_over_pants", "SHRINKWRAP"); s2.target = _pn[0]; s2.vertex_group = "hem"
        s2.wrap_method = "NEAREST_SURFACEPOINT"; s2.wrap_mode = "OUTSIDE"; s2.offset = 0.004
        _sw.modifiers.move([m.name for m in _sw.modifiers].index("hem_over_pants"), [m.name for m in _sw.modifiers].index("hem_hug") + 1)
    print("HEM", _sw.name, z0, z1)
def waist_band(_rig, nm, col):
    """A thin dark knit undershirt over the waist skin, so no bare skin shows between top and trousers when seated."""
    _pb = [o for o in _rig.children_recursive if o.name.endswith(".body")][0]
    _z0 = _rig.data.bones["pelvis"].head_local.z - 0.06; _z1 = _rig.data.bones["spine_03"].head_local.z
    _um = flat(nm, col, rough=0.8, bump=0.25, bscale=900)
    _pb.data.materials.append(_um); _ui = len(_pb.data.materials) - 1
    _bw = _pb.matrix_world; _iw = _rig.matrix_world.inverted()
    for _f in _pb.data.polygons:
        _c = _iw @ (_bw @ _f.center)
        if _z0 < _c.z < _z1 and abs(_c.x) < 0.22: _f.material_index = _ui
if os.environ.get("STYLE", "real") == "real":
    waist_band(wom, "her_under", (0.03, 0.035, 0.05))
    hem_fix(wom, "sweater", float(os.environ.get("HEMDOWN", "0.08")))

# faces and hair: one more subdivision level on skin and hair at render time, finer hair strands
if os.environ.get("STYLE", "real") == "real":
    for o in bpy.data.objects:
        if not (o.name.startswith("him.") or o.name.startswith("her.")): continue
        if o.type == "MESH" and any(k in o.name for k in ("body", "ponytail", "short02", "eyebrow", "eyelash")):
            for md in o.modifiers:
                if md.type == "SUBSURF": md.render_levels = max(md.render_levels, 2) + 1 if "body" in o.name else max(md.render_levels, 2)
        if o.type == "CURVES" or "strands" in o.name:
            print("HAIRSTRANDS", o.name, o.type)

# her trousers end ABOVE the shoe: the lowest band flares out a little so the hem sits on the shoe, not inside it
if os.environ.get("STYLE", "real") == "real":
    for _pn in [o for o in wom.children_recursive if "pants" in o.name]:
        zs = [v.co.z for v in _pn.data.vertices]; z0, z1 = min(zs), max(zs); band = (z1 - z0) * 0.07
        g = _pn.vertex_groups.new(name="hemband")
        for v in _pn.data.vertices:
            w = 1.0 - (v.co.z - z0) / band
            if w > 0: g.add([v.index], min(1.0, w * 1.5), "REPLACE")
        d = _pn.modifiers.new("hem_out", "DISPLACE"); d.vertex_group = "hemband"; d.strength = 0.012; d.mid_level = 0.0
    # sit upright: tip her chest a little forward (the mocap frame leans back)
    _sp = wom.pose.bones["spine_01"]; _sp.rotation_mode = "XYZ"; _sp.rotation_euler.x += math.radians(float(os.environ.get("LEANF", "6")))
    bpy.context.view_layer.update()

# the two leads as fixed characters (same face, eyes, skin, hair in every film shot), see leads.py
LEADS = os.environ.get("LEADS", "1") == "1" and os.environ.get("STYLE", "real") == "real"
if LEADS:
    import leads
    leads.finish(man, "him"); leads.finish(wom, "her", scarf=True)
    if os.environ.get("CHESTTUCK", "1") == "1": leads.chest_tuck(wom)
# hair: show the 200k strands as strands. Per-strand colour/roughness variation and sharper highlights;
# her solid hair card hidden (the strands alone cover the head), his card darkened under the strands.
if os.environ.get("STYLE", "real") == "real":
    for n in (() if LEADS else ("woman.ponytail01.strands.mat", "man.hair_strands.mat")):
        hb = [x for x in bpy.data.materials[n].node_tree.nodes if x.type == "BSDF_HAIR_PRINCIPLED"][0]
        hb.inputs["Random Color"].default_value = 0.5; hb.inputs["Random Roughness"].default_value = 0.5
        hb.inputs["Roughness"].default_value = 0.28; hb.inputs["Radial Roughness"].default_value = 0.2
    if os.environ.get("CLUMP", "1") == "1" and not LEADS:   # strands gather into locks (geometry nodes), see hairclump.py
        sys.path.insert(0, "/home/claude/train"); import hairclump
        hairclump.apply(bpy.data.objects["her.ponytail01.strands"], clump=0.8, frac=0.004, frizz=0.005, radius=0.00016, fly=0.07, flyamp=0.035)
        hairclump.apply(bpy.data.objects["him.hair_strands"], clump=0.75, frac=0.01, frizz=0.002, radius=0.00016, fly=0.03, flyamp=0.012)
        hairclump.shade(bpy.data.objects["her.ponytail01.strands"], 0.78, 0.4); hairclump.shade(bpy.data.objects["him.hair_strands"], 0.88, 0.2)
    if os.environ.get("HIDECARD", "1") == "1":
        bpy.data.objects["her.ponytail01"].hide_render = True
    # pant hems on both: lowest band flares out so the trouser ends over the shoe with a clean edge
    for _pn in [o for o in man.children_recursive if "casualsuit" in o.name]:
        zs = [v.co.z for v in _pn.data.vertices]; z0, z1 = min(zs), max(zs); band = (z1 - z0) * 0.045
        g = _pn.vertex_groups.new(name="hemband")
        for v in _pn.data.vertices:
            w = 1.0 - (v.co.z - z0) / band
            if w > 0: g.add([v.index], min(1.0, w * 1.5), "REPLACE")
        d = _pn.modifiers.new("hem_out", "DISPLACE"); d.vertex_group = "hemband"; d.strength = 0.012; d.mid_level = 0.0
    # background passengers on their benches: a dozing man on her side, an elderly woman with a shopping trolley on his side
    if os.environ.get("EXTRA", "1") == "1":
        def seat_pax(rg, pz, fw):
            bpy.context.view_layer.update()
            rg.location.z += pz - (rg.matrix_world @ rg.pose.bones["pelvis"].head).z
            bpy.context.view_layer.update()
            for side_, lx, ang in (("l", 0.13, -112), ("r", -0.13, -68)):   # feet flat on the floor, knees over the feet
                ft = rg.matrix_world @ Vector((lx, -fw, 0.0)); ft.z = 0.075
                people.reach(rg, "calf_" + side_, ft, chain=2, pole=rg.matrix_world @ Vector((lx * 1.5, -1.5, 0.7)))
                for c in rg.pose.bones["calf_" + side_].constraints:
                    if c.type == "IK": c.pole_angle = math.radians(ang)
            bpy.context.view_layer.update()
            for side_, sx in (("l", 1), ("r", -1)):   # hands on top of the thighs
                th = rg.pose.bones["thigh_" + side_]
                pp = (rg.matrix_world @ th.head).lerp(rg.matrix_world @ th.tail, 0.7) + Vector((0, 0, 0.105))
                people.reach(rg, "lowerarm_" + side_, pp, chain=2, pole=rg.matrix_world @ Vector((sx * 0.7, 0.3, 0.7)))
            people.hand_shape(rg, "l", 0.15); people.hand_shape(rg, "r", 0.15)
            bpy.context.view_layer.update()
        ex = people.person("man", loc=(float(os.environ.get("PAX1X","2.45")), -YW + 0.28, -0.10), yaw=math.pi, pose="sit", suffix="pax", val=0.35, tint=(0.9, 0.88, 0.86))
        seat_pax(ex, 0.6, 0.48)
        _bd = [o for o in ex.children_recursive if o.name.endswith(".body")][0]
        _hb = ex.pose.bones["head"]; _ch = ex.matrix_world @ _hb.head
        _mw = _bd.matrix_world
        jaw = _bd.vertex_groups.new(name="beard")
        for v in _bd.data.vertices:
            p = _mw @ v.co
            loc_ = ex.matrix_world.inverted() @ p
            hx = ex.data.bones["head"].head_local
            d = loc_ - hx
            # in front of the neck, below the nose, above the throat
            if -0.11 < d.z < 0.045 and d.y < -0.045 and abs(d.x) < 0.075: jaw.add([v.index], 1.0, "REPLACE")
        ps = _bd.modifiers.new("beard", "PARTICLE_SYSTEM"); pst = ps.particle_system.settings
        _bsc = _bd.matrix_world.to_scale()[0]
        pst.type = "HAIR"; pst.count = 9000; pst.hair_length = 0.005 / _bsc; pst.emit_from = "FACE"; ps.particle_system.vertex_group_density = "beard"
        pst.root_radius = 0.6; pst.tip_radius = 0.2; pst.radius_scale = 0.0006
        pst.render_type = "PATH"; pst.use_advanced_hair = True; pst.normal_factor = 0.005; pst.use_hair_bspline = False; pst.hair_length = 0.005
        bm_ = bpy.data.materials.new("stubble"); bm_.use_nodes = True
        for nd in list(bm_.node_tree.nodes):
            if nd.type != "OUTPUT_MATERIAL": bm_.node_tree.nodes.remove(nd)
        hbs = bm_.node_tree.nodes.new("ShaderNodeBsdfHairPrincipled"); hbs.parametrization = "MELANIN"; hbs.inputs["Melanin"].default_value = 0.9
        bm_.node_tree.links.new(hbs.outputs[0], bm_.node_tree.nodes["Material Output"].inputs[0])
        _bd.data.materials.append(bm_); pst.material = len(_bd.data.materials)
        hd = ex.pose.bones["head"]; hd.rotation_mode = "XYZ"; hd.rotation_euler = (math.radians(6), math.radians(-12), 0)
        ex2 = people.person("woman", loc=(float(os.environ.get("PAX2X","2.2")), YW - 0.28, -0.10), yaw=0.0, pose="sit", suffix="pax2", scale=0.96, val=0.6, tint=(0.97, 0.9, 0.86))
        seat_pax(ex2, 0.62, 0.45)
        # elderly: rounded upper back, head forward, grey hair
        for bn, ang in (("spine_02", 8), ("spine_03", 10), ("neck_01", 14), ("head", 6)):
            pb = ex2.pose.bones[bn]; pb.rotation_mode = "XYZ"; pb.rotation_euler = (math.radians(ang), 0, 0)
        for o in ex2.children_recursive:
            for m in (o.data.materials if o.type in ("MESH", "CURVES") else []):
                if not m or not m.use_nodes: continue
                if "ponytail" in o.name or "strands" in o.name or "eyebrow" in o.name:
                    m = m.copy(); o.data.materials[0] = m
                    for nd in m.node_tree.nodes:
                        if nd.type == "BSDF_HAIR_PRINCIPLED":
                            nd.parametrization = "COLOR"; nd.inputs["Color"].default_value = (0.42, 0.41, 0.4, 1)
                        if nd.type == "BSDF_PRINCIPLED":
                            hs = m.node_tree.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 0.0; hs.inputs["Value"].default_value = 1.25
                            if nd.inputs["Base Color"].is_linked:
                                src = nd.inputs["Base Color"].links[0].from_socket; m.node_tree.links.new(src, hs.inputs["Color"]); m.node_tree.links.new(hs.outputs[0], nd.inputs["Base Color"])
        _tops = [o.name for o in ex2.children_recursive if o.type == "MESH" and any(k in o.name for k in ("sweater", "top", "shirt", "tshirt", "blouse"))]
        print("PAX2_TOPS", _tops, [o.name for o in ex2.children_recursive if o.type == "MESH"])
        if _tops and os.environ.get("STYLE", "real") == "real": hem_fix(ex2, _tops[0].split(".", 1)[1], 0.14)
        # the seated pose opens a gap between her sweater and trousers at the back: a dark knit
        # undershirt band over the waist skin, so no bare skin shows between the two garments
        waist_band(ex2, "pax2_under", (0.075, 0.07, 0.068))
        bpy.context.view_layer.update()
        # her two-wheeled shopping trolley, after the common folding design: tartan bag with rounded corners,
        # zipper and front pocket, a bent steel frame with a foot plate, spoked wheels, a padded handle
        tx, ty = float(os.environ.get("PAX2X","2.2")) + 0.42, YW - 0.72
        M_TART, tart, tb = new_mat("tartan")
        tc_ = tart.nodes.new("ShaderNodeTexCoord")
        mp_ = tart.nodes.new("ShaderNodeMapping"); mp_.inputs["Scale"].default_value = (4.2, 4.2, 4.2)
        tart.links.new(tc_.outputs["Object"], mp_.inputs[0])
        ti_ = tart.nodes.new("ShaderNodeTexImage"); ti_.image = bpy.data.images.load("/home/claude/train/posters/tartan.png")
        ti_.projection = "BOX"; ti_.projection_blend = 0.2
        tart.links.new(mp_.outputs[0], ti_.inputs[0]); tart.links.new(ti_.outputs[0], tb.inputs["Base Color"])
        tb.inputs["Roughness"].default_value = 0.88; set_in(tb, "Sheen Weight", 0.4)
        bw_ = tart.nodes.new("ShaderNodeRGBToBW"); tart.links.new(ti_.outputs[0], bw_.inputs[0])
        nzt = tart.nodes.new("ShaderNodeTexNoise"); nzt.inputs["Scale"].default_value = 1500; tart.links.new(tc_.outputs["Object"], nzt.inputs[0])
        adt = tart.nodes.new("ShaderNodeMath"); adt.operation = "ADD"; tart.links.new(bw_.outputs[0], adt.inputs[0]); tart.links.new(nzt.outputs[0], adt.inputs[1])
        bpt = tart.nodes.new("ShaderNodeBump"); bpt.inputs["Strength"].default_value = 0.35; bpt.inputs["Distance"].default_value = 0.0015
        tart.links.new(adt.outputs[0], bpt.inputs["Height"]); tart.links.new(bpt.outputs[0], tb.inputs["Normal"])
        bag = box("trolley_bag", tx - 0.16, tx + 0.16, ty - 0.12, ty + 0.10, 0.14, 0.70, M_TART, bev=0.05, seg=5)
        sub_ = bag.modifiers.new("soft", "SUBSURF"); sub_.levels = 1; sub_.render_levels = 2
        sag = bag.modifiers.new("sag", "DISPLACE"); sag.texture = bpy.data.textures.new("bagsag", "CLOUDS"); sag.texture.noise_scale = 0.09; sag.strength = 0.02
        M_BLK = flat("trolley_black", (0.025, 0.025, 0.028), rough=0.55, bump=0.2, bscale=1500)
        lid = box("trolley_lid", tx - 0.158, tx + 0.158, ty - 0.118, ty + 0.098, 0.66, 0.76, M_TART, bev=0.045, seg=5)
        ls_ = lid.modifiers.new("soft", "SUBSURF"); ls_.levels = 1; ls_.render_levels = 2
        lg_ = lid.modifiers.new("gather", "DISPLACE"); lg_.texture = bpy.data.textures.new("gather", "CLOUDS"); lg_.texture.noise_scale = 0.025; lg_.strength = 0.014
        box("trolley_rim", tx - 0.163, tx + 0.163, ty - 0.123, ty + 0.103, 0.655, 0.675, M_BLK, bev=0.008, seg=3)
        box("trolley_zip", tx - 0.14, tx + 0.14, ty - 0.127, ty - 0.121, 0.67, 0.678, M_ALU if "M_ALU" in dir() else M_STEEL)
        box("trolley_pocket", tx - 0.12, tx + 0.12, ty - 0.14, ty - 0.12, 0.30, 0.52, M_TART, bev=0.02, seg=3)
        box("trolley_pocketflap", tx - 0.125, tx + 0.125, ty - 0.148, ty - 0.12, 0.49, 0.535, M_BLK, bev=0.01)
        for e in (-1, 1):
            tube("trolley_frame%d" % e, [(tx + e * 0.15, ty - 0.13, 0.05), (tx + e * 0.15, ty + 0.12, 0.08), (tx + e * 0.15, ty + 0.13, 0.95), (tx + e * 0.11, ty + 0.16, 1.02)], 0.009, M_STEEL, res=6, fillet=0.05)
            wx = tx + e * 0.2
            cyl("trolley_tyre%d" % e, 0.08, 0.04, loc=(wx, ty + 0.12, 0.08), mat=flat("rubber_w", (0.02, 0.02, 0.022), rough=0.8, bump=0.3, bscale=400), n=32, rot=(0, math.radians(90), 0), bev=0.012)
            cyl("trolley_hub%d" % e, 0.025, 0.046, loc=(wx, ty + 0.12, 0.08), mat=M_STEEL, n=20, rot=(0, math.radians(90), 0))
            for k in range(6):
                an = k * math.pi / 3
                tube("trolley_spoke%d_%d" % (e, k), [(wx + e * 0.012, ty + 0.12, 0.08), (wx + e * 0.012, ty + 0.12 + 0.06 * math.cos(an), 0.08 + 0.06 * math.sin(an))], 0.004, flat("spoke_grey", (0.5, 0.5, 0.52), rough=0.4), res=3)
        cyl("trolley_axle", 0.007, 0.42, loc=(tx, ty + 0.12, 0.08), mat=M_STEEL, n=10, rot=(0, math.radians(90), 0))
        cyl("trolley_grip", 0.016, 0.26, loc=(tx, ty + 0.16, 1.02), mat=M_BLK, n=16, rot=(0, math.radians(90), 0), bev=0.006)
        box("trolley_foot", tx - 0.15, tx + 0.15, ty - 0.14, ty + 0.0, 0.04, 0.052, M_STEEL, bev=0.004)
        # piping along the bag's vertical edges, two straps holding the bag to the frame, drawstring cover on top
        for ex_ in (-1, 1):
            for ey_ in (-1, 1):
                tube("trolley_pipe%d_%d" % (ex_, ey_), [(tx + ex_ * 0.152, ty + (0.09 if ey_ > 0 else -0.112), 0.17), (tx + ex_ * 0.152, ty + (0.09 if ey_ > 0 else -0.112), 0.67)], 0.006, M_BLK, res=4)
        for zz in (0.3, 0.58):
            box("trolley_strap%.1f" % zz, tx - 0.165, tx + 0.165, ty + 0.095, ty + 0.135, zz, zz + 0.03, M_BLK, bev=0.004)
            for ex_ in (-1, 1):
                cyl("trolley_rivet%.1f_%d" % (zz, ex_), 0.006, 0.006, loc=(tx + ex_ * 0.15, ty + 0.137, zz + 0.015), mat=M_STEEL, n=10, rot=(math.radians(90), 0, 0))
        tube("trolley_cord", [(tx - 0.08, ty - 0.13, 0.75), (tx, ty - 0.14, 0.76), (tx + 0.06, ty - 0.13, 0.75), (tx + 0.07, ty - 0.15, 0.68)], 0.003, flat("cord", (0.75, 0.72, 0.65), rough=0.8), res=6, fillet=0.02)
        sphere("trolley_toggle", 0.008, (tx + 0.07, ty - 0.15, 0.675), mat=M_BLK)
        for e in (-1, 1):
            wx = tx + e * 0.2
            for k in range(24):   # tyre tread blocks
                an = k * 2 * math.pi / 24
                b_ = box("trolley_tread%d_%d" % (e, k), -0.02, 0.02, -0.006, 0.006, -0.004, 0.004, flat("rubber_w2", (0.02, 0.02, 0.022), rough=0.8))
                b_.location = (wx, ty + 0.12 + 0.081 * math.cos(an), 0.08 + 0.081 * math.sin(an)); b_.rotation_euler = (an, 0, 0)
            cyl("trolley_cap%d" % e, 0.032, 0.006, loc=(wx + e * 0.024, ty + 0.12, 0.08), mat=flat("cap_grey", (0.35, 0.35, 0.37), rough=0.35), n=24, rot=(0, math.radians(90), 0), bev=0.002)
            box("trolley_bracket%d" % e, tx + e * 0.15 - 0.012, tx + e * 0.15 + 0.012, ty + 0.1, ty + 0.14, 0.05, 0.13, M_STEEL, bev=0.003)

# clothes: real thickness (no paper edges or see-through gaps), fine weave/knit relief and the soft sheen fabric has
if os.environ.get("STYLE", "real") == "real":
    for o in bpy.data.objects:
        if o.type != "MESH" or not (o.name.startswith("him.") or o.name.startswith("her.")):
            continue
        n = o.name
        if not any(k in n for k in ("sweater", "pants", "casualsuit")):
            continue
        sol = o.modifiers.new("cloth_thick", "SOLIDIFY"); sol.thickness = 0.0025; sol.offset = 0.0; sol.use_even_offset = False
        # keep subdivision last so the thickened edge is rounded
        for md in list(o.modifiers):
            if md.type == "SUBSURF" and "pants" in n: md.render_levels = 3
            if md.type == "SUBSURF":
                o.modifiers.move(list(o.modifiers).index(md), len(o.modifiers) - 1)
        for m in o.data.materials:
            b = [x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"][0]
            nt = m.node_tree
            if "pants" in n or "casualsuit" in n:   # creases in the shading too: stretched distorted waves + twill
                wv = nt.nodes.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 9; wv.inputs["Distortion"].default_value = 14
                wv.inputs["Detail"].default_value = 3; wv.inputs["Detail Scale"].default_value = 2
                tcw = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tcw.outputs["Object"], wv.inputs[0])
                bpw = nt.nodes.new("ShaderNodeBump"); bpw.inputs["Strength"].default_value = 0.22 if "pants" in n else 0.1; bpw.inputs["Distance"].default_value = 0.004
                nt.links.new(wv.outputs[1], bpw.inputs["Height"])
                if b.inputs["Normal"].is_linked: nt.links.new(b.inputs["Normal"].links[0].from_socket, bpw.inputs["Normal"])
                nt.links.new(bpw.outputs[0], b.inputs["Normal"])
            if "pants" in n:      # wool twill: fine diagonal ribs + fuzz
                bump_noise(nt, b, 1800, 0.18, dist=0.0006)
                set_in(b, "Sheen Weight", 0.35); set_in(b, "Sheen Roughness", 0.5)
            elif "sweater" in n:  # knit already has a normal map; add yarn fuzz
                bump_noise(nt, b, 3000, 0.06, dist=0.0004)
                set_in(b, "Sheen Weight", 0.5); set_in(b, "Sheen Roughness", 0.6)
            else:                 # jacket: cotton canvas
                bump_noise(nt, b, 2200, 0.08, dist=0.0005)
                set_in(b, "Sheen Weight", 0.2); set_in(b, "Sheen Roughness", 0.5)

# ---------- imperfections (his standing rule): uneven wrinkles, skin colour, hair strands, wear on the floor ----------
if os.environ.get("STYLE", "real") == "real":
    def _tex(name, kind, size):
        t = bpy.data.textures.get(name) or bpy.data.textures.new(name, kind)
        t.noise_scale = size
        return t
    for o in bpy.data.objects:
        if o.type != "MESH" or not (o.name.startswith("him.") or o.name.startswith("her.")): continue
        if any(k in o.name for k in ("pants", "casualsuit", "sweater")):
            # irregular creases: two noise layers at different sizes, added after subdivision so they stay fine
            for nm, sz, st, kd in (("wr_big", 0.08, 0.009 if "pants" in o.name else 0.006, "CLOUDS"), ("wr_fine", 0.03, 0.002, "CLOUDS"), ("wr_ridge", 0.06, 0.003, "STUCCI")):
                d = o.modifiers.new(nm, "DISPLACE"); d.texture = _tex(nm, kd, sz); d.strength = st; d.mid_level = 0.5
                d.texture_coords = "LOCAL"
                if kd == "CLOUDS": d.texture.noise_depth = 2
        if o.name.endswith(".body"):
            # skin: blotchy colour (redder cheeks/nose areas, paler patches), done inside the skin node group
            for m in o.data.materials:
                for g in [n for n in m.node_tree.nodes if n.type == "GROUP"]:
                    gt = g.node_tree
                    for b in [n for n in gt.nodes if n.type == "BSDF_PRINCIPLED"]:
                        inp = b.inputs["Base Color"]
                        if not inp.is_linked or gt.get("_blotch"): continue
                        src = inp.links[0].from_socket
                        tc = gt.nodes.new("ShaderNodeTexCoord"); nz = gt.nodes.new("ShaderNodeTexNoise")
                        nz.inputs["Scale"].default_value = 55; nz.inputs["Detail"].default_value = 6
                        gt.links.new(tc.outputs["Object"], nz.inputs[0])
                        cr = gt.nodes.new("ShaderNodeValToRGB")
                        cr.color_ramp.elements[0].color = (1.0, 0.82, 0.8, 1); cr.color_ramp.elements[1].color = (1.0, 1.0, 0.97, 1)
                        cr.color_ramp.elements[0].position = 0.35; cr.color_ramp.elements[1].position = 0.65
                        gt.links.new(nz.outputs[0], cr.inputs[0])
                        mx = gt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.0
                        gt.links.new(src, mx.inputs[6]); gt.links.new(cr.outputs[0], mx.inputs[7]); gt.links.new(mx.outputs[2], inp)
                        # pores + fine skin relief and a slightly oily T-zone sheen variation
                        tcp = gt.nodes.new("ShaderNodeTexCoord"); vp = gt.nodes.new("ShaderNodeTexVoronoi"); vp.inputs["Scale"].default_value = 1400
                        gt.links.new(tcp.outputs["Object"], vp.inputs[0])
                        nf = gt.nodes.new("ShaderNodeTexNoise"); nf.inputs["Scale"].default_value = 600; nf.inputs["Detail"].default_value = 8
                        gt.links.new(tcp.outputs["Object"], nf.inputs[0])
                        ad = gt.nodes.new("ShaderNodeMath"); ad.operation = "ADD"; gt.links.new(vp.outputs[0], ad.inputs[0]); gt.links.new(nf.outputs[0], ad.inputs[1])
                        bpk = gt.nodes.new("ShaderNodeBump"); bpk.inputs["Strength"].default_value = 0.12; bpk.inputs["Distance"].default_value = 0.0003
                        gt.links.new(ad.outputs[0], bpk.inputs["Height"])
                        if b.inputs["Normal"].is_linked: gt.links.new(b.inputs["Normal"].links[0].from_socket, bpk.inputs["Normal"])
                        gt.links.new(bpk.outputs[0], b.inputs["Normal"])
                        if not b.inputs["Roughness"].is_linked:
                            rr = gt.nodes.new("ShaderNodeMapRange"); rr.inputs[3].default_value = 0.38; rr.inputs[4].default_value = 0.55
                            gt.links.new(nz.outputs[0], rr.inputs[0]); gt.links.new(rr.outputs[0], b.inputs["Roughness"])
                        gt["_blotch"] = 1
        if any(k in o.name for k in ("ponytail", "short02")):
            # hair: fine strand streaks along the hair direction (bump + colour), so it stops reading as one mass
            for m in o.data.materials:
                nt = m.node_tree; b = [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"][0]
                wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "X"
                wv.inputs["Scale"].default_value = 260; wv.inputs["Distortion"].default_value = 6; wv.inputs["Detail"].default_value = 4
                tc = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tc.outputs["UV"], wv.inputs[0])
                bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; bp.inputs["Distance"].default_value = 0.0006
                nt.links.new(wv.outputs[1], bp.inputs["Height"])
                if b.inputs["Normal"].is_linked:
                    nt.links.new(b.inputs["Normal"].links[0].from_socket, bp.inputs["Normal"])
                nt.links.new(bp.outputs[0], b.inputs["Normal"])
                set_in(b, "Coat Weight", 0.0); set_in(b, "Sheen Weight", 0.15)
    # floor: two flattened white gum spots, a translucent smudge, dark shoe scuffs, a lost receipt
    M_GUM = flat("gum", (0.62, 0.6, 0.56), rough=0.8, bump=0.4, bscale=300)
    for gx, gy, r in ((-1.9, -0.35, 0.011), (2.6, 0.42, 0.008)):
        cyl("gum%.0f" % gx, r, 0.0015, loc=(gx, gy, 0.0008), mat=M_GUM, n=16, r2=r * 0.8)
    M_SCUFF = flat("scuff", (0.02, 0.02, 0.022), rough=0.6)
    import random as _r; _r.seed(4)
    for k in range(14):
        sx, sy = _r.uniform(-3, 4.5), _r.uniform(-0.7, 0.7); ang = _r.uniform(0, 3.14); ln = _r.uniform(0.04, 0.14)
        o = box("scuff%d" % k, -ln / 2, ln / 2, -0.004, 0.004, 0.0003, 0.0005, M_SCUFF); o.location = (sx, sy, 0); o.rotation_euler = (0, 0, ang)
    o = box("receipt", -0.035, 0.035, -0.06, 0.06, 0.0006, 0.0010, flat("receipt", (0.85, 0.84, 0.8), rough=0.7))
    o.location = (3.3, -0.55, 0); o.rotation_euler = (0, 0, 0.6)

# ---------- colour: muted real colours (her indigo jeans, warm oatmeal sweater, his navy suit); the scarf stays the only saturated red ----------
def recolor(ob, rgb, keep=0.35):
    for m in ob.data.materials:
        if not m or not m.use_nodes: continue
        nt = m.node_tree; b = [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]
        if not b: continue
        b = b[0]; inp = b.inputs["Base Color"]
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1.0
        if inp.is_linked:
            src = inp.links[0].from_socket
            bw = nt.nodes.new("ShaderNodeRGBToBW"); nt.links.new(src, bw.inputs[0])
            ga = nt.nodes.new("ShaderNodeMath"); ga.operation = "MULTIPLY_ADD"; ga.inputs[1].default_value = 2.2; ga.inputs[2].default_value = 0.15
            nt.links.new(bw.outputs[0], ga.inputs[0]); nt.links.new(ga.outputs[0], mx.inputs[6])
        else:
            mx.inputs[6].default_value = (1, 1, 1, 1)
        mx.inputs[7].default_value = (*rgb, 1); nt.links.new(mx.outputs[2], inp)
if os.environ.get("STYLE", "real") == "real" and os.environ.get("RECOLOR", "1") == "1":
    for o in wom.children_recursive:
        if "pants" in o.name: recolor(o, (0.035, 0.06, 0.13))
        if "sweater" in o.name: recolor(o, (0.42, 0.36, 0.28))
    for o in man.children_recursive:
        if "casualsuit" in o.name: recolor(o, (0.05, 0.065, 0.1))
    if globals().get("ex2") is not None:   # grandma: warm brown wool trousers, clearly apart from her grey sweater
        for o in ex2.children_recursive:
            if "pants" in o.name: recolor(o, (0.2, 0.13, 0.08))

# ---------- real garments: trousers (and her sweater hem) as simulated cloth on the seated bodies ----------
GARM = os.environ.get("GARM", "1") == "1" and os.environ.get("STYLE", "real") == "real"
if GARM:
    import garment
    for rig in (man, wom):
        bd = [o for o in rig.children_recursive if o.name.endswith(".body")][0]
        garment.full_body_collider(bd)
    for o in bpy.data.objects:   # seat cushions and backrests are colliders too (trousers rest ON them)
        if o.type == "MESH" and (o.name.startswith("seat") or o.name.startswith("back")):
            o.modifiers.new("collide", "COLLISION"); o.collision.thickness_outer = 0.002
    _p = [o for o in wom.children_recursive if "pants" in o.name][0]
    zs = [v.co.z for v in _p.data.vertices]; pz1 = max(zs); pz0 = min(zs)
    garment.simulate(_p, lambda co: (co.z - (pz1 - 0.06 * (pz1 - pz0))) / (0.03 * (pz1 - pz0)), int(os.environ.get("GFR", "40")), expand=0.045)
    _j = [o for o in man.children_recursive if "casualsuit" in o.name][0]
    # his suit = jacket + trousers: pin everything above the hips, simulate the legs
    zs = [v.co.z for v in _j.data.vertices]; jz1 = max(zs); jz0 = min(zs); hip = jz0 + 0.50 * (jz1 - jz0)
    _swt = [o for o in wom.children_recursive if "sweater" in o.name][0]
    zs = [v.co.z for v in _swt.data.vertices]; sz1 = max(zs); sz0 = min(zs); swhem = sz0 + 0.3 * (sz1 - sz0)
    garment.simulate(_swt, lambda co: (co.z - swhem) / (0.05 * (sz1 - sz0)), int(os.environ.get("GFR", "40")), expand=0.05, goal=0.45)
    garment.simulate(_j, lambda co: (co.z - hip) / (0.04 * (jz1 - jz0)) + 0.0, int(os.environ.get("GFR", "40")), expand=0.06)

if not GARM and os.environ.get("CLOTH", "0") == "1":   # fast scarf tests: no garment sims, but the scarf still needs the body to rest on
    import garment
    garment.full_body_collider([o for o in wom.children_recursive if o.name.endswith(".body")][0])
    for o in wom.children_recursive:
        if o.type == "MESH" and any(k in o.name for k in ("sweater", "pants")):
            o.modifiers.new("collide", "COLLISION"); o.collision.thickness_outer = 0.004

def wpt(rig, local):
    return rig.matrix_world @ Vector(local)

# feet planted forward on the floor, hands placed (IK)
for rig, fw in ((man, float(os.environ.get("FWM", "0.52"))), (wom, float(os.environ.get("FWW", "0.46")))):
    _fx = 0.16 if rig is wom else 0.13     # her feet a little wider apart so the shoes never overlap
    _fl = wpt(rig, (_fx, -fw, 0.0)); _fl.z = 0.075
    people.reach(rig, "calf_l", _fl, chain=2,
                 pole=wpt(rig, (0.2, -1.5, 0.7)))
    _fr = wpt(rig, (-_fx, -fw, 0.0)); _fr.z = 0.075
    people.reach(rig, "calf_r", _fr, chain=2,
                 pole=wpt(rig, (-0.2, -1.5, 0.7)))
# knees straight over the feet (the default pole angle crossed the knees inward)
for rig in (man, wom):
    for side_, ang in (("l", -112), ("r", -68)):
        for c in rig.pose.bones["calf_" + side_].constraints:
            if c.type == "IK": c.pole_angle = math.radians(ang)
bpy.context.view_layer.update()
# her book on the lap, both hands on its sides
def lp(name, ob, loc, rot):
    ob.parent = wom; ob.matrix_parent_inverse.identity(); ob.location = loc; ob.rotation_euler = rot
book = bpy.data.objects.new("book_root", None); link(book)
lp("book_root", book, (0.0, -0.33, 0.66), (math.radians(-34), 0, 0))
for k, sgn in ((0, -1), (1, 1)):
    half = box("book_half%d" % k, 0, sgn * 0.105, -0.075, 0.075, -0.004, 0.012, M_PAGES)
    cov = box("book_cover%d" % k, 0, sgn * 0.11, -0.079, 0.079, -0.008, -0.004, M_BOOKC)
    for ob in (half, cov):
        ob.parent = book; ob.matrix_parent_inverse.identity(); ob.rotation_euler = (0, math.radians(-sgn * 9), 0)
bpy.context.view_layer.update()
people.reach(wom, "lowerarm_l", wpt(wom, (0.12, -0.35, 0.64)), chain=2, pole=wpt(wom, (0.5, -0.05, 0.3)))
people.reach(wom, "lowerarm_r", wpt(wom, (-0.12, -0.35, 0.64)), chain=2, pole=wpt(wom, (-0.5, -0.05, 0.3)))
people.hand_shape(wom, "l", 0.32); people.hand_shape(wom, "r", 0.32)
# his hands resting on his thighs
# his hands resting ON the top of each thigh (computed after the leg IK), palms down, fingers relaxed
bpy.context.view_layer.update()
for side_, sx in (("l", 1), ("r", -1)):
    th = man.pose.bones["thigh_" + side_]
    a_ = man.matrix_world @ th.head; b_ = man.matrix_world @ th.tail
    p_ = a_.lerp(b_, 0.74) + Vector((0, 0, float(os.environ.get('HANDZ', '0.11'))))
    people.reach(man, "lowerarm_" + side_, p_, chain=2, pole=wpt(man, (sx * 0.7, 0.3, 0.7)))
people.hand_shape(man, "l", float(os.environ.get("HGRIP", "0.38"))); people.hand_shape(man, "r", float(os.environ.get("HGRIP", "0.38")))   # relaxed, slightly curled fingers (not splayed flat)
bpy.context.view_layer.update()
from mathutils import Matrix
def palm_down(rig, side_, knee_lerp=1.0):
    """Rotate the hand so the fingers point toward the knee and the palm rests on the thigh."""
    hb = rig.pose.bones["hand_" + side_]
    Mw = rig.matrix_world @ hb.matrix
    f = (Mw.to_3x3() @ Vector((0, 1, 0))).normalized()
    ii = rig.matrix_world @ rig.pose.bones["index_01_" + side_].head
    pp = rig.matrix_world @ rig.pose.bones["pinky_01_" + side_].head
    tt = rig.matrix_world @ rig.pose.bones["thumb_01_" + side_].head
    n = (pp - ii).cross(f).normalized()
    hc = (ii + pp) / 2
    if n.dot(tt - hc) < 0:      # palm side is where the thumb curls toward
        n = -n
    th = rig.pose.bones["thigh_" + side_]
    knee = rig.matrix_world @ th.tail
    hip = rig.matrix_world @ th.head
    f2 = (knee - hip); f2.z = 0; f2 = f2.normalized()
    n2 = Vector((0, 0, -1))
    B1 = Matrix((f, n, f.cross(n))).transposed()
    B2 = Matrix((f2, n2, f2.cross(n2))).transposed()
    R = B2 @ B1.inverted()
    target = (R @ Mw.to_3x3()).to_4x4()
    e = link(bpy.data.objects.new(rig.name + "_palm_" + side_, None))
    e.matrix_world = target
    c = hb.constraints.new("COPY_ROTATION"); c.target = e
    return e
palm_down(man, "l"); palm_down(man, "r")
for _px in ("pax", "pax2"):     # the passengers rest their palms on their thighs too
    _r = globals().get({"pax": "ex", "pax2": "ex2"}[_px])
    if _r is not None:
        palm_down(_r, "l"); palm_down(_r, "r")
bpy.context.view_layer.update()

def bone_w(rig, b, tail=False):
    pb = rig.pose.bones[b]
    return rig.matrix_world @ (pb.tail if tail else pb.head)

# eye lines: they look at each other; her smile
hface.ensure_targets(man); hface.ensure_targets(wom)
her_eye = bone_w(wom, "head") + Vector((0, 0, 0.09))
his_eye = bone_w(man, "head") + Vector((0, 0, 0.09))
def look(rig, at):
    """Turn neck and head together toward a point (a turn shared by both bones reads natural, head alone twists)."""
    t = link(bpy.data.objects.new(rig.name + "_look", None)); t.location = at
    fwd = (rig.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
    for bn, amt in (("spine_03", 0.15), ("neck_01", 0.45), ("head", 0.7)):
        pb = rig.pose.bones[bn]
        m = (rig.matrix_world @ pb.matrix).to_3x3()
        best = max((("TRACK_X", m.col[0]), ("TRACK_NEGATIVE_X", -m.col[0]), ("TRACK_Z", m.col[2]),
                    ("TRACK_NEGATIVE_Z", -m.col[2])), key=lambda q: q[1].normalized().dot(fwd))[0]
        c = pb.constraints.new("DAMPED_TRACK"); c.target = t; c.track_axis = best; c.influence = amt
look(man, her_eye); look(wom, his_eye)
_SOFT = {"mouthSmileLeft": float(os.environ.get("SMILEAMT", "0.32")), "mouthSmileRight": float(os.environ.get("SMILEAMT", "0.32")),
         "cheekSquintLeft": 0.3, "cheekSquintRight": 0.3, "eyeSquintLeft": 0.22, "eyeSquintRight": 0.22}   # a soft real smile, not the full-strength preset (read as a smirk)
hface.expression(wom, _SOFT, 0, 1, 400, 401)
if os.environ.get("HIDEBROW"): bpy.data.objects["her.eyebrow009"].hide_render = True
bpy.context.scene.frame_set(1)
bpy.context.view_layer.update()

# ---------- scarf (red wool): a flat loop close round the neck, two ends lying down the chest ----------
import bmesh
neck = bone_w(wom, "neck_01"); neck_t = bone_w(wom, "neck_01", tail=True)
nc = neck.lerp(neck_t, 0.12)
R3 = wom.matrix_world.to_3x3()
fwd = (R3 @ Vector((0, -1, 0))).normalized()
side = (R3 @ Vector((1, 0, 0))).normalized()
up = Vector((0, 0, 1))
def strip(name, centers, widths, normals, th):
    """centers: list of points; widths: half widths; normals: thickness direction per point; width dir = normal x tangent"""
    bm = bmesh.new(); rows = []
    for i, c in enumerate(centers):
        t = (centers[min(i + 1, len(centers) - 1)] - centers[max(i - 1, 0)]).normalized()
        n = normals[i].normalized(); wd = n.cross(t).normalized()
        row = [bm.verts.new(c + wd * widths[i] * u + n * th * v) for (u, v) in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        rows.append(row)
    lay = bm.loops.layers.uv.new("UVMap"); acc = [0.0]
    for i in range(1, len(centers)):
        acc.append(acc[-1] + (centers[i] - centers[i - 1]).length)
    us = (0.0, 2 * widths[0], 2 * widths[0] + 2 * th, 4 * widths[0] + 2 * th, 4 * widths[0] + 4 * th)
    for j, (r0, r1) in enumerate(zip(rows, rows[1:])):
        for k in range(4):
            f = bm.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]))
            for lp, (uu, vv) in zip(f.loops, ((us[k], acc[j]), (us[k + 1], acc[j]), (us[k + 1], acc[j + 1]), (us[k], acc[j + 1]))):
                lp[lay].uv = (uu, vv)
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
    ob = mesh_ob(name, bm, M_RED, smooth=True)
    subsurf(ob, 2)
    return ob
# loop: ring around the neck (normals point outward = thickness radial, width vertical)
cs, ws, ns = [], [], []
N = 48
for i in range(N + 1):
    a = 2 * math.pi * i / N
    rad = side * math.cos(a) + fwd * math.sin(a)
    r = 0.066 + 0.008 * max(0, math.sin(a))
    cs.append(nc + rad * r + up * (-0.01 - 0.012 * max(0, math.sin(a)))); ws.append(0.046); ns.append(rad)
strip("scarf_loop", cs, ws, ns, 0.018)
# ends: real cloth. Two wool panels start sticking out forward from the knot and fall under gravity onto
# the sweater (cloth simulation, body + sweater as colliders); the still is taken after they settle.
CLOTH = os.environ.get("CLOTH", "1") == "1"
CLOTH_FR = int(os.environ.get("CLOTH_FR", "60"))
for o in wom.children_recursive:
    if o.type == "MESH" and any(k in o.name for k in ("body", "sweater")):
        cm = o.modifiers.new("collide", "COLLISION")
        o.collision.thickness_outer = 0.006; o.collision.cloth_friction = 8
def cloth_panel(name, root, width, length, nx=int(os.environ.get("SCX", "14")), ny=int(os.environ.get("SCY", "48")), fringe=0.055):
    bm = bmesh.new(); vs = []; lay = bm.loops.layers.uv.new("UVMap")
    pos = lambda u, v: root + side * u + fwd * (0.03 + v * 0.22) + up * (-v * 0.97)
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            u = (i / nx - 0.5) * width; v = j / ny * length
            # start: hanging forward and a little down from the knot (gravity does the rest)
            row.append(bm.verts.new(pos(u, v)))
        vs.append(row)
    def face(vl, uvl):
        f = bm.faces.new(vl)
        for lp, t in zip(f.loops, uvl): lp[lay].uv = t
    for j in range(ny):
        for i in range(nx):
            u0, u1 = i / nx * width, (i + 1) / nx * width; v0, v1 = j / ny * length, (j + 1) / ny * length
            face((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]), ((u0, v0), (u1, v0), (u1, v1), (u0, v1)))
    # fringe: one twisted-yarn tassel under every bottom vertex, 4 rows, free to swing in the simulation
    fr_rows = 4
    for i in range(nx + 1):
        u = (i / nx - 0.5) * width
        top = vs[ny][i]; prev = None
        for r in range(1, fr_rows + 1):
            v = length + fringe * r / fr_rows
            a = bm.verts.new(pos(u - 0.002, v)); b_ = bm.verts.new(pos(u + 0.002, v))
            uu = i / nx * width
            if prev is None:
                face((top, b_, a), ((uu, length), (uu + 0.004, v), (uu, v)))
            else:
                face((prev[0], prev[1], b_, a), ((uu, v - fringe / fr_rows), (uu + 0.004, v - fringe / fr_rows), (uu + 0.004, v), (uu, v)))
            prev = (a, b_)
    ob = mesh_ob(name, bm, M_RED, smooth=True)
    vg = ob.vertex_groups.new(name="pin")
    vg.add([k for k in range(2 * (nx + 1))], 1.0, "REPLACE")
    if CLOTH:
        cl = ob.modifiers.new("cloth", "CLOTH"); st = cl.settings
        st.quality = 12; st.mass = float(os.environ.get('SCM','0.012')); st.air_damping = 1.5
        st.tension_stiffness = 15; st.compression_stiffness = 15; st.shear_stiffness = 8; st.bending_stiffness = float(os.environ.get('SCB','0.5'))
        st.vertex_group_mass = "pin"; st.pin_stiffness = 1.0
        cs = cl.collision_settings; cs.distance_min = 0.004; cs.use_self_collision = True; cs.self_distance_min = 0.003
        cl.point_cache.frame_start = 1; cl.point_cache.frame_end = CLOTH_FR
    so = ob.modifiers.new("thick", "SOLIDIFY"); so.thickness = 0.0055; so.offset = 0
    sub = ob.modifiers.new("sub", "SUBSURF"); sub.levels = 1; sub.render_levels = 2
    return ob
front = nc + fwd * 0.085 + up * (-0.03)
SCARF_ENDS = [cloth_panel("scarf_end0", front + side * -0.045, 0.17, 0.40),
              cloth_panel("scarf_end1", front + side * 0.055 + up * -0.01, 0.17, 0.34)]
# ---------- real scarf (v2): ONE long knitted band. It wraps once round the neck (layered, bunched) and both
# ends hang down the front; the hanging parts are cloth-simulated, the wrap is held on the neck.
if os.environ.get("SCARF2", "1") == "1":
    for nm in ("scarf_loop", "scarf_end0", "scarf_end1"):
        o = bpy.data.objects.get(nm)
        if o: bpy.data.objects.remove(o, do_unlink=True)
    W_HANG, W_LOOP, NX = 0.17, float(os.environ.get("WLOOP", "0.07")), 14
    rows = []   # (centre, width_dir, half_width, pinned)
    SCSTATIC = os.environ.get("SCSTATIC", "0" if os.environ.get("HIDEHER") == "1" else "1") == "1"
    LAPZ = bone_w(wom, "thigh_l").z + 0.1
    def hang(top, length, n, rev, ph=0.0):
        pts = []
        for v in [length * k / n for k in range(n + 1)]:
            if not SCSTATIC:
                pts.append((top + fwd * (0.02 + v * 0.3) + up * (-v * 0.95), side, W_HANG / 2, False)); continue
            # sculpted, not simulated: falls down the chest, then lies forward along the lap; soft folds, never a rope
            drop = v * 0.97; z = top.z - drop
            extra = max(0.0, LAPZ - z); z = max(z, LAPZ)
            c = top + fwd * (0.015 + min(v, 0.3) * 0.18 + extra * 0.95) + side * (0.012 * math.sin(v * 7 + ph))
            c.z = z + 0.006 * math.sin(v * 31 + ph) + (0.004 if extra > 0 else 0.0)
            c += fwd * (0.008 * math.sin(v * 19 + ph * 2))
            wd = (side + fwd * (0.12 * math.sin(v * 5 + ph))).normalized()
            pts.append((c, wd, W_HANG / 2 * (1 - 0.06 * math.sin(v * 11 + ph)), False))
        return pts[::-1] if rev else pts
    topA = nc + fwd * 0.13 + side * -0.045 + up * -0.07
    topB = nc + fwd * 0.115 + side * 0.075 + up * -0.075
    rows += hang(topA, float(os.environ.get("SCENDA", "0.38")), 40, True, 0.3)
    NL = 80
    for k in range(1, NL):
        # ONE loose wrap lying on the collarbones (not up the neck): the band rolls and twists as it goes round,
        # so it reads as soft bulky knit with folds, and both ends come out in front
        t = k / NL; ang = math.pi / 2 - 0.35 + t * (2 * math.pi + 0.7)
        rad = side * math.cos(ang) + fwd * math.sin(ang)
        r = float(os.environ.get("SCR", "0.1")) + 0.012 * max(0, math.sin(ang)) + 0.006 * math.sin(ang * 3 + 1.3)
        c = nc + rad * r + up * (-0.045 - 0.02 * max(0, math.sin(ang)) + 0.008 * math.cos(ang * 2))
        blend = min(1.0, min(t, 1 - t) * 8)
        tw = math.radians(16 * math.sin(t * 2 * math.pi * 2.5) + float(os.environ.get("SCTW", "55")))      # band lies slanted on the shoulders like a draped loop, folds roll along it
        across = (up * math.cos(tw) - rad * math.sin(tw)).normalized()
        wd = (side * (1 - blend) + across * blend).normalized()
        rows.append((c, wd, W_HANG / 2 * (1 - blend) + W_LOOP / 2 * blend, 0.1 < t < 0.9))
    rows += hang(topB, float(os.environ.get("SCENDB", "0.34")), 36, False, 1.9)
    bm = bmesh.new(); lay = bm.loops.layers.uv.new("UVMap"); grid = []; acc = 0.0; prev = None; pins = []
    for j, (c, wd, hw, pin) in enumerate(rows):
        if prev is not None: acc += (c - prev).length
        prev = c
        rowv = []
        for i in range(NX + 1):
            u = (i / NX - 0.5) * 2 * hw
            _curl = fwd * (0.013 * (u / hw) ** 4) + up * (0.004 * math.sin(acc * 23 + i)) if (SCSTATIC and not pin and hw > W_LOOP / 2 + 0.01) else Vector((0, 0, 0))
            v = bm.verts.new(c + wd * u + _curl); rowv.append((v, (i / NX * W_HANG, acc)))
            if pin: pins.append(v)
        grid.append(rowv)
    for j in range(len(grid) - 1):
        for i in range(NX):
            q = (grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i])
            f = bm.faces.new([x[0] for x in q])
            for lp, x in zip(f.loops, q): lp[lay].uv = x[1]
    # fringe tassels at both ends (not on the simulated drape: thin tassel triangles made the solver explode)
    _SCDR = SCSTATIC and os.environ.get("SCDRAPE", "1") == "1" and CLOTH
    for rowv, sgn in (() if _SCDR else ((grid[0], -1), (grid[-1], 1))):
        for v0, uv0 in rowv[::2]:
            prevp = None
            for r in range(1, 5):
                p = v0.co + up * (-0.013 * r) + fwd * (0.002 * r)
                a1 = bm.verts.new(p + side * -0.002); b1 = bm.verts.new(p + side * 0.002)
                if prevp is None: f = bm.faces.new((v0, b1, a1))
                else: f = bm.faces.new((prevp[0], prevp[1], b1, a1))
                prevp = (a1, b1)
    bm.verts.index_update()
    pin_idx = [v.index for v in pins]
    grid_idx = [[v.index for v, _uv in rv] for rv in grid]   # cached: the BMesh is freed once the object is built
    sc_ob = mesh_ob("scarf_long", bm, M_RED, smooth=True)
    vg = sc_ob.vertex_groups.new(name="pin"); vg.add(pin_idx, 1.0, "REPLACE")
    # the wrap itself is a thick soft ROLL of knit round the neck (a real scarf bunches into a rounded loop),
    # sitting over the flat band, with uneven lumps and folds; the flat band only carries the hanging ends
    if os.environ.get("SCROLL", "1") == "1":
        lp = [r[0] for r in rows if r[3]]
        bm2 = bmesh.new(); lay2 = bm2.loops.layers.uv.new("UVMap"); NR = 14; ringsv = []; acc2 = 0.0
        for j, cpt in enumerate(lp):
            tt = j / max(1, len(lp) - 1)
            tan = (lp[min(j + 1, len(lp) - 1)] - lp[max(j - 1, 0)]).normalized()
            radv = (cpt - nc); radv.z = 0; radv.normalize()
            nrm_ = tan.cross(up).normalized(); bin_ = tan.cross(nrm_).normalized()
            base = 0.026 * (1 + 0.22 * math.sin(tt * 13 + 0.7) + 0.12 * math.sin(tt * 31)) * min(1.0, 0.35 + 4 * min(tt, 1 - tt))
            if j: acc2 += (cpt - lp[j - 1]).length
            ring = []
            for k in range(NR):
                th = 2 * math.pi * k / NR
                rr = base * (1 + 0.14 * math.sin(th * 3 + tt * 22) + 0.06 * math.sin(th * 5 - tt * 17))
                off = nrm_ * (math.cos(th) * rr * 1.15) + bin_ * (math.sin(th) * rr * 0.8)
                ring.append((bm2.verts.new(cpt + radv * 0.012 + up * 0.008 + off), (th / (2 * math.pi) * 0.17, acc2)))
            ringsv.append(ring)
        for j in range(len(ringsv) - 1):
            for k in range(NR):
                q = (ringsv[j][k], ringsv[j][(k + 1) % NR], ringsv[j + 1][(k + 1) % NR], ringsv[j + 1][k])
                f = bm2.faces.new([x[0] for x in q])
                for lp_, x in zip(f.loops, q): lp_[lay2].uv = x[1]
        roll = mesh_ob("scarf_roll", bm2, M_RED, smooth=True)
        rd = roll.modifiers.new("lumps", "DISPLACE"); rd.texture = bpy.data.textures.new("roll_lumps", "CLOUDS"); rd.texture.noise_scale = 0.03; rd.strength = 0.008
        rs = roll.modifiers.new("sub", "SUBSURF"); rs.levels = 1; rs.render_levels = 2
        if os.environ.get("SCSNOOD", "0") == "1" and os.environ.get("HIDEHER") != "1":
            # INFINITY SCARF: no hanging ends (every failure was in the ends). Two soft knit loops: one snug round the
            # neck (the roll), one looser that drops 7 cm onto the collarbones/chest and sits 3 cm forward, slightly
            # turned, so it reads as one long loop wrapped twice. The lower loop's front dips 2.5 cm more (gravity).
            import mathutils as _mu
            roll.scale = (1.0, 1.0, 1.0)
            lo = roll.copy(); lo.data = roll.data.copy(); bpy.context.collection.objects.link(lo); lo.name = "scarf_roll_lower"
            for _v in lo.data.vertices:
                _rel = _v.co - nc; _rad = Vector((_rel.x, _rel.y, 0.0))
                _front = max(0.0, _rad.normalized().dot(fwd)) if _rad.length > 1e-6 else 0.0
                _v.co = nc + Vector((_rel.x * 1.32, _rel.y * 1.32, _rel.z)) + up * (-0.07 - 0.025 * _front) + fwd * 0.03
            for _m in lo.modifiers:
                if _m.type == "DISPLACE": _m.strength = 0.011
            _sl = bpy.data.objects.get("scarf_long")
            if _sl: _sl.hide_render = True; _sl.hide_viewport = True
    SCDRAPE = SCSTATIC and os.environ.get("SCDRAPE", "1") == "1"   # the shaped band is the starting pose; a short soft sim gives it weight and folds
    if CLOTH and (not SCSTATIC or SCDRAPE):
        cl = sc_ob.modifiers.new("cloth", "CLOTH"); st = cl.settings
        st.quality = 12; st.mass = 0.012; st.air_damping = 1.5
        st.tension_stiffness = 25; st.compression_stiffness = 25; st.shear_stiffness = 40; st.bending_stiffness = float(os.environ.get("SCB2", "1.2" if SCDRAPE else "9"))   # stiffer knit: the hanging ends stay flat and full-width, never twist into ropes
        st.vertex_group_mass = "pin"; st.pin_stiffness = 1.0
        cs = cl.collision_settings; cs.distance_min = 0.004; cs.use_self_collision = (os.environ.get("SCSELF", "0" if SCDRAPE else "1") == "1"); cs.self_distance_min = 0.003
        if SCDRAPE:
            # real knit wool: heavy, holds its width (high tension/compression/shear), soft round folds (medium bending),
            # never folds through itself (self-collision at the knit's thickness). Low bending (1.2) twisted the ends into
            # ropes; high bending (9) made flat boards; thin solidify + even offset made spikes.
            st.quality = 16; st.mass = float(os.environ.get("SCMASS", "0.012")); st.air_damping = 2.0
            st.bending_model = "ANGULAR"; st.bending_stiffness = float(os.environ.get("SCB2", "1.8"))
            _stf = float(os.environ.get("SCSTIFF", "40")); st.tension_stiffness = _stf; st.compression_stiffness = _stf; st.shear_stiffness = _stf; st.bending_damping = 1.0
            cs.distance_min = 0.006; cs.use_self_collision = os.environ.get("SCSELF2", "0") == "1"; cs.self_distance_min = 0.007; cs.self_friction = 8   # self-collision exploded at light mass
            st.shrink_min = 0.0
            # WRAPPED scarf (the director: wrapped once round the neck, ends falling onto her body, not tied, not ropes):
            # the ends get 4x the bending stiffness of the wrap, so they hang flat and full-width down the chest
            # while the wrap stays soft and bunched. Blender: bending_stiffness_max + vertex_group_bending.
            _eg = sc_ob.vertex_groups.new(name="ends_flat"); _tz2 = max(topA.z, topB.z)
            for _rv in grid_idx:
                for _vi in _rv:
                    if _vi in set(pin_idx): continue
                    _z = sc_ob.data.vertices[_vi].co.z
                    _w = max(0.0, min(1.0, (_tz2 - 0.02 - _z) / 0.08))
                    if _w > 0: _eg.add([_vi], _w, "REPLACE")
            st.vertex_group_bending = "ends_flat"; st.bending_stiffness_max = float(os.environ.get("SCBEND_END", "18"))
            try: st.vertex_group_shear_stiffness = "ends_flat"; st.shear_stiffness_max = float(os.environ.get("SCSHEAR_END", "120"))   # ends cannot twist lengthwise into a rope
            except Exception as _e: print("NOSHEARGROUP", _e)
        cl.point_cache.frame_start = 1; cl.point_cache.frame_end = CLOTH_FR
    if SCSTATIC and not SCDRAPE and os.environ.get("SCCONFORM", "1") == "1":
        # SCARF RECIPE (Dec 21, after 6 failed sims). Cardboard came from: flat planar panels, perfectly straight
        # parallel edges, square end blocks, oversized printed-looking stitch. Fix, with numbers:
        # 1) hanging parts follow her chest/lap: shrinkwrap OUTSIDE onto sweater+body, 12 mm off (ramped in over 6 cm
        #    below the neck so the loop keeps its own shape)
        # 2) soft broad folds: clouds displace 5.5 cm scale, 7 mm; fibre-level unevenness 1.2 cm scale, 2 mm
        # 3) edges never straight: per-vertex edge wobble +-4 mm across the width, ends rounded (corners pulled in 1.5 cm)
        # 4) loop snug on the neck with slight slack: radius from SCR, front droops 2 cm (set above)
        # 5) one end lifts slightly: last 9 cm of the outer end ramps 0 -> 1.8 cm away from the body, tip curls out
        _me = sc_ob.data; _hg = sc_ob.vertex_groups.new(name="hang"); _tz = max(topA.z, topB.z)
        _pinset = set(pin_idx)
        _rowlen = NX + 1; _nrows = len(grid)
        for _j, _rv in enumerate(grid_idx):
            for _i, _vi in enumerate(_rv):
                if _vi in _pinset: continue
                _co = _me.vertices[_vi].co
                _w = max(0.0, min(1.0, (_tz - 0.01 - _co.z) / 0.06))
                if _w > 0: _hg.add([_vi], _w, "REPLACE")
                _e = (_i / NX - 0.5) * 2   # -1..1 across the width
                if abs(_e) > 0.8: _co += rows[_j][1] * (0.004 * math.sin(_j * 1.7 + _i * 0.9) * (1 if _e > 0 else -1))   # edge never a ruler line
                # rounded corners at both ends
                _endk = min(_j, _nrows - 1 - _j)
                if _endk < 3 and abs(_e) > 0.6:
                    _co.z += (0.015 * (1 - _endk / 3) * (abs(_e) - 0.6) / 0.4)
        # the outer end (rows near the end of the B hang) lifts away from the body, tip curling out
        _lift = int(os.environ.get("SCLIFTROWS", "8"))
        for _j in range(max(0, _nrows - _lift), _nrows):
            _t = (_j - (_nrows - _lift)) / max(1, _lift - 1)
            for _vi in grid_idx[_j]:
                if _vi in _pinset: continue
                _me.vertices[_vi].co += fwd * (0.018 * _t * _t) + up * (0.006 * _t)
        _tgts = [o for o in wom.children_recursive if o.type == "MESH" and "sweater" in o.name] + [o for o in wom.children_recursive if o.name.endswith(".body")]
        for _k, _tg in enumerate(_tgts[:2]):
            _cw = sc_ob.modifiers.new("conform%d" % _k, "SHRINKWRAP"); _cw.target = _tg; _cw.wrap_method = "NEAREST_SURFACEPOINT"
            _cw.wrap_mode = "OUTSIDE"; _cw.offset = float(os.environ.get("SCOFF", "0.012")); _cw.vertex_group = "hang"
        _fd = sc_ob.modifiers.new("folds", "DISPLACE"); _fd.texture = bpy.data.textures.new("sc_folds", "CLOUDS"); _fd.texture.noise_scale = 0.055
        _fd.strength = 0.007; _fd.vertex_group = "hang"
        _fu = sc_ob.modifiers.new("fibre", "DISPLACE"); _fu.texture = bpy.data.textures.new("sc_fibre", "CLOUDS"); _fu.texture.noise_scale = 0.012; _fu.strength = 0.002
    so = sc_ob.modifiers.new("thick", "SOLIDIFY"); so.thickness = float(os.environ.get("SCTHK", "0.013" if (CLOTH and SCDRAPE) else "0.011")); so.offset = 0
    so.use_rim = True; so.use_even_offset = not (CLOTH and SCDRAPE)   # even offset on sim creases throws metre-long spikes
    bunch = sc_ob.modifiers.new("bunch", "DISPLACE"); bunch.texture = bpy.data.textures.new("bunch", "CLOUDS"); bunch.texture.noise_scale = 0.022
    bunch.strength = 0.011; bunch.vertex_group = "pin"
    sub = sc_ob.modifiers.new("sub", "SUBSURF"); sub.levels = 1; sub.render_levels = 2


# ---------- light ----------
world(top=(0.004, 0.005, 0.006), strength=1.0)
COOL = (0.84, 0.95, 1.0)
for s in (-1, 1):
    for x in (-4.0, -1.5, 1.0, 3.5):
        l = light("AREA", "fl%d_%.0f" % (s, x), (x, s * (YW - 0.62), HGT - 0.08), 70, COOL, size=1.4, rot=(0, 0, 0))
        l.data.shape = "RECTANGLE"; l.data.size = 2.2; l.data.size_y = 0.14
# soft bounce from the floor/benches and a small catch light near camera for the eyes
light("AREA", "bounce", (0, 0, 0.15), 9, (0.9, 0.92, 0.95), size=4.0, rot=(math.radians(180), 0, 0))
CAM_LOC = Vector((-3.25, 0.20, 1.30))
light("POINT", "catch", CAM_LOC + Vector((0.3, 0.1, 0.25)), 6, (1, 0.97, 0.92), size=0.15)

# faces: soft key from the window side + subsurface skin, so faces read soft and alive (not flat top light)
if os.environ.get("STYLE", "real") == "real":
    for rig, eye in ((wom, her_eye), (man, his_eye)):
        d = (CAM_LOC - eye); d.z = 0; d = d.normalized()
        light("AREA", rig.name + "_facekey", eye + d * 0.9 + Vector((0, 0, 0.35)), 9, (1.0, 0.96, 0.92), size=0.6, look=tuple(eye))
    for m in bpy.data.materials:
        if m.name.endswith(".body") and m.use_nodes:
            for b in [x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"]:
                set_in(b, "Subsurface Weight", 0.14); set_in(b, "Subsurface Radius", (1.0, 0.5, 0.4)); set_in(b, "Subsurface Scale", 0.004)   # neutral skin under the cool train light (was orange-brown)

# ---------- camera: 3/4 from the aisle behind his side, both in frame, her face toward us ----------
mid = her_eye.lerp(his_eye, 0.55)
if os.environ.get('STYLE','real') == 'diorama':
    CAM_LOC = Vector((-3.4, 3.3, 3.3))
    mid = her_eye.lerp(his_eye, 0.5) + Vector((0.1, 0, -0.45))
SHOT = os.environ.get("SHOT", "")
# ---------- end of the line (stills 12-14): most lights off, a conductor wakes him ----------
if os.environ.get("CONDUCTOR") == "1" and os.environ.get("L12", "1") == "1":
    # end-of-line platform light through the window: warm sodium (2700 K) from his side, so his face is modelled
    # (key/shadow side) instead of flat even fill; plus a faint cool bounce from the floor
    _wl = light("AREA", "platform_sodium", (his_eye.x - 0.2, his_eye.y - 0.9, his_eye.z + 0.25), float(os.environ.get("L12E", "22")), (1.0, 0.66, 0.38), size=1.2, look=tuple(his_eye))
if os.environ.get("DIM") == "1":
    _k = 0
    for _o in [o for o in bpy.data.objects if o.type == "LIGHT" and o.name.startswith("fl")]:
        _k += 1
        if _k % 3: _o.hide_render = True
        else: _o.data.energy *= 0.55
    for _m in bpy.data.materials:
        if _m.name.startswith("fluoro_diffuser") and _m.use_nodes:
            for _n in _m.node_tree.nodes:
                if "Emission Strength" in _n.inputs: _n.inputs["Emission Strength"].default_value *= 0.18
                if _n.bl_idname == "ShaderNodeEmission": _n.inputs["Strength"].default_value *= 0.18
    for _o in bpy.data.objects:
        if _o.type == "LIGHT" and ("bounce" in _o.name or "catch" in _o.name): _o.data.energy *= 0.35
if NEXT:
    # she laughs (no words); the ticket he dropped lies on the floor by his shoe
    for _rig, _sm in ((wom, 0.5), (man, 0.3)):
        _b = [o for o in _rig.children_recursive if o.name.endswith(".body")][0]
        _kb = _b.data.shape_keys.key_blocks if _b.data.shape_keys else {}
        for _k in ("mouthSmileLeft", "mouthSmileRight"):
            if _k in _kb: _kb[_k].value = _sm
        for _k in ("jawOpen",):
            if _k in _kb and _rig is wom: _kb[_k].value = 0.12
        for _k in ("eyeSquintLeft", "eyeSquintRight", "cheekSquintLeft", "cheekSquintRight"):
            if _k in _kb and _rig is wom: _kb[_k].value = 0.3
    _tk = box("ticket", -0.028, 0.028, -0.016, 0.016, 0.0, 0.0006, flat("ticket", (0.86, 0.83, 0.72), rough=0.6), bev=0.0)
    _tk.location = (WOM_X - 0.48, -YW + 0.95, 0.003); _tk.rotation_euler = (0, 0, math.radians(28))
if os.environ.get("CONDUCTOR") == "1":
    _ua = man.pose.bones["upperarm_l"]; _sh = man.matrix_world @ (_ua.head * 0.62 + _ua.tail * 0.38)   # top of his shoulder, out from the neck
    _cl = Vector((_sh.x + float(os.environ.get("CDX", "0.3")), _sh.y - float(os.environ.get("CDY", "0.32")), 0.0))
    if os.environ.get("CFRONT", "1") == "1":
        # the director: the conductor stood BEHIND him. Put him in the aisle IN FRONT of the seated man (along the man's own
        # facing direction), slightly to the side of the shoulder he touches, facing him
        # his real facing = pelvis -> knees (seated knees point forward); the rig's local -Y pointed BEHIND him (12u:
        # conductor placed in the seat back, hands showing only in the window reflection)
        _pv = man.matrix_world @ man.pose.bones["pelvis"].head
        _kn = (man.matrix_world @ man.pose.bones["thigh_l"].tail + man.matrix_world @ man.pose.bones["thigh_r"].tail) / 2
        _mf = _kn - _pv; _mf.z = 0; _mf.normalize()
        _ms = _mf.cross(Vector((0, 0, 1))).normalized()
        print("CONDFACE", tuple(round(v, 3) for v in _mf))
        _cl = Vector((_sh.x, _sh.y, 0.0)) + _mf * float(os.environ.get("CFWD", "0.62")) + _ms * float(os.environ.get("CSIDE", "0.12"))
    _d = (_sh - _cl); _d.z = 0; _d.normalize()
    cond = people.person("man", loc=(_cl.x, _cl.y, 0.0), yaw=math.atan2(_d.x, -_d.y) + math.radians(float(os.environ.get("CYAWOFF", "0"))), pose="stand", suffix="cond", val=0.35)   # r25: CYAWOFF turns him toward the lens (we saw only his back)
    bpy.context.view_layer.update()
    _fz = min((cond.matrix_world @ cond.pose.bones[b].tail).z for b in ("foot_l", "foot_r"))
    cond.location.z += 0.01 - _fz
    bpy.context.view_layer.update()
    for _o in cond.children_recursive:
        if _o.type == "MESH" and "casualsuit" in _o.name:
            # wool twill uniform, not plastic: diagonal 1 mm twill ridges, fibre noise, rough 0.92, sheen 0.6
            _um, _nt, _b = new_mat("uniform_twill")
            _tc = _nt.nodes.new("ShaderNodeTexCoord")
            _wv = _nt.nodes.new("ShaderNodeTexWave"); _wv.wave_type = "BANDS"; _wv.bands_direction = "DIAGONAL"; _wv.inputs["Scale"].default_value = 160; _wv.inputs["Distortion"].default_value = 2.0
            _nz = _nt.nodes.new("ShaderNodeTexNoise"); _nz.inputs["Scale"].default_value = 60; _nz.inputs["Detail"].default_value = 8
            _nt.links.new(_tc.outputs["UV"], _wv.inputs[0]); _nt.links.new(_tc.outputs["UV"], _nz.inputs[0])   # UV: Object coords are in rig units, the weave came out invisible
            _fz = _nt.nodes.new("ShaderNodeTexNoise"); _fz.inputs["Scale"].default_value = 7; _fz.inputs["Detail"].default_value = 3; _nt.links.new(_tc.outputs["UV"], _fz.inputs[0])
            _mx = _nt.nodes.new("ShaderNodeMix"); _mx.data_type = "RGBA"; _mx.blend_type = "MULTIPLY"; _mx.inputs[0].default_value = 0.3
            _mx.inputs[6].default_value = (0.035, 0.045, 0.085, 1); _nt.links.new(_nz.outputs[1], _mx.inputs[7]); _nt.links.new(_mx.outputs[2], _b.inputs["Base Color"])
            _b.inputs["Roughness"].default_value = 0.92; set_in(_b, "Sheen Weight", 0.3); set_in(_b, "Sheen Roughness", 0.5); set_in(_b, "Specular IOR Level", 0.2)
            _ad = _nt.nodes.new("ShaderNodeMath"); _ad.operation = "ADD"; _nt.links.new(_wv.outputs["Fac"], _ad.inputs[0]); _nt.links.new(_nz.outputs[0], _ad.inputs[1])
            _bp2 = _nt.nodes.new("ShaderNodeBump"); _bp2.inputs["Strength"].default_value = float(os.environ.get("CFOLD", "0.6")); _bp2.inputs["Distance"].default_value = 0.01; _nt.links.new(_fz.outputs[0], _bp2.inputs["Height"])   # broad creases
            _bp = _nt.nodes.new("ShaderNodeBump"); _bp.inputs["Strength"].default_value = 0.6; _bp.inputs["Distance"].default_value = 0.002
            _nt.links.new(_ad.outputs[0], _bp.inputs["Height"]); _nt.links.new(_bp2.outputs[0], _bp.inputs["Normal"]); _nt.links.new(_bp.outputs[0], _b.inputs["Normal"])
            _o.data.materials.clear(); _o.data.materials.append(_um)
    try:   # real skin (subsurface, pores) and relaxed fingers, uniform with folds — like the leads
        import leads as _ld
        _ld.fabric_wrinkles(cond)
        _ld.skin_polish([c for c in cond.children_recursive if c.name.endswith(".body")][0])   # SKBUMP env raises pores/knuckle creases
        people.hand_shape(cond, "l", 0.45); people.hand_shape(cond, "r", 0.45)
        for _o in cond.children_recursive:
            for _md in getattr(_o, "modifiers", []):
                if _md.name == "wrinkle_folds": _md.strength *= float(os.environ.get("CWRK", "2.5"))   # uniform creases at elbow, shoulder, sleeve (the director: not enough)
    except Exception as _e: print("CONDSKIP", _e)
    # he looks up at the conductor, groggy (eyes were aimed into space). Head+neck turn toward the conductor's face.
    _ct = link(bpy.data.objects.new("man_look_cond", None)); _ct.location = (cond.matrix_world @ cond.pose.bones["head"].head) + Vector((0, 0, 0.05))
    _fw = (man.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
    for _bn, _amt in (("spine_03", 0.05), ("neck_01", 0.3), ("head", 0.45)):   # groggy glance up, not a strained neck
        _pb = man.pose.bones[_bn]; _m = (man.matrix_world @ _pb.matrix).to_3x3()
        _best = max((("TRACK_X", _m.col[0]), ("TRACK_NEGATIVE_X", -_m.col[0]), ("TRACK_Z", _m.col[2]), ("TRACK_NEGATIVE_Z", -_m.col[2])), key=lambda q: q[1].normalized().dot(_fw))[0]
        _c = _pb.constraints.new("DAMPED_TRACK"); _c.target = _ct; _c.track_axis = _best; _c.influence = _amt
    bpy.context.view_layer.update()
    # his shoulder nearer the conductor, and the conductor's hand nearer him: the arm never crosses his face
    _shs = []
    for _s in ("l", "r"):
        _b = man.pose.bones["upperarm_" + _s]; _shs.append(man.matrix_world @ (_b.head * 0.62 + _b.tail * 0.38))
    _sh = min(_shs, key=lambda q: (q - cond.matrix_world.translation).length)
    _ch = min(("l", "r"), key=lambda s_: (cond.matrix_world @ cond.pose.bones["upperarm_" + s_].head - _sh).length)
    # he leans in from the hips toward the sleeping man: brings the shoulder closer so the IK elbow bends (~35-45 deg);
    # standing upright the reach was ~100 % of arm length and the arm rendered dead straight (the director, twice)
    for _bn, _dg_ in (("spine_01", float(os.environ.get("CLEAN", "10"))), ("spine_02", float(os.environ.get("CLEAN", "10")) * 0.8)):
        _pb = cond.pose.bones[_bn]; _pb.rotation_mode = "XYZ"; _pb.rotation_euler.x += math.radians(_dg_)
    bpy.context.view_layer.update()
    # PLACE HIM BY MEASUREMENT, not by guessed offsets: slide him (horizontally) until his shoulder->hand-target distance
    # is CREACH (0.78) x his arm length, so the IK elbow must bend ~70-80 deg (at ~100 % the arm renders dead straight)
    _tgt = _sh + Vector(tuple(float(v) for v in os.environ.get("CHAND", "0.0,0.02,0.075").split(",")))
    # 12c (his composition, no slide): reach was 1.01 x arm = straight. Rest the hand on the NEAR top of the man's
    # shoulder (pulled CPULL toward the conductor's shoulder) so the elbow bends without moving him
    _S0 = cond.matrix_world @ cond.pose.bones["upperarm_" + _ch].head; _pd = (_S0 - _tgt); _pd.z = 0
    if _pd.length > 1e-4: _tgt = _tgt + _pd.normalized() * float(os.environ.get("CPULL", "0.08"))
    _ub = cond.data.bones["upperarm_" + _ch]; _lb = cond.data.bones["lowerarm_" + _ch]
    _L = (_ub.length + _lb.length) * cond.matrix_world.to_scale().x
    # keep him standing in the aisle where he was placed (sliding him in walked him into the passenger: 12q) and
    # BEND him toward the man instead, 3 deg a step, until the reach is CREACH x arm (max ~36 deg of lean)
    # measured reach: slide him along the aisle (the man's facing direction) until shoulder->target = CREACH x arm,
    # then a small forward bend only if still too far (standing tall with the arm out reads stiff)
    _tilt = {"slide": 0.0, "bend": 0.0}
    for _it in range(10):
        _S = cond.matrix_world @ cond.pose.bones["upperarm_" + _ch].head
        _err = (_tgt - _S).length - float(os.environ.get("CREACH", "0.8")) * _L
        if abs(_err) < 0.01: break
        # signed: always move horizontally TOWARD the hand target (a fixed axis overshot past him: 12u slid 1.19 m)
        _mf2 = -(_tgt - _S); _mf2.z = 0; _mf2.normalize()
        _step = max(-0.15, min(0.15, _err, float(os.environ.get("SLIDEMAX", "0.12")) - _tilt["slide"] + 1e-6))
        # 12w: sliding 0.68 m walked him past the man and turned his back to him. Slide at most SLIDEMAX (keeps the
        # composition the director picked, 12-r), then lean in from the hips (his pick shows a lean) up to BENDMAX
        if _err > 0 and _tilt["bend"] < float(os.environ.get("BENDMAX", "30")) and (_tilt["slide"] >= float(os.environ.get("SLIDEMAX", "0.12")) or (cond.matrix_world.translation - Vector((_sh.x, _sh.y, cond.matrix_world.translation.z))).to_2d().length < 0.3):
            for _bn in ("spine_01", "spine_02"):   # already close: lean in instead of walking into his knees
                _pb = cond.pose.bones[_bn]; _pb.rotation_mode = "XYZ"; _pb.rotation_euler.x += math.radians(3)
            _tilt["bend"] += 6
        else:
            cond.location -= _mf2 * _step; _tilt["slide"] += _step
        bpy.context.view_layer.update()
    print("CONDTILT", _tilt)
    print("CONDREACH dist %.3f arm %.3f ratio %.2f" % ((_tgt - cond.matrix_world @ cond.pose.bones["upperarm_" + _ch].head).length, _L, (_tgt - cond.matrix_world @ cond.pose.bones["upperarm_" + _ch].head).length / _L))
    if os.environ.get("CNOREACH", "0") == "1":   # r25 (the director 19:06): standing back from him, the hand offers a ticket at chest height, elbow bent, not stretched to his shoulder
        _S = cond.matrix_world @ cond.pose.bones["upperarm_" + _ch].head; _tw = (_sh - _S); _tw.z = 0; _tw.normalize()
        _tgt = _S + _tw * (0.5 * _L) + Vector((0, 0, -0.22))
    people.reach(cond, "lowerarm_" + _ch, _tgt, chain=2, pole=cond.matrix_world @ Vector((0.5 if _ch == "l" else -0.5, 0.6, -0.4)))
    bpy.context.view_layer.update()
    people.hand_shape(cond, _ch, float(os.environ.get("CGRIP", "0.32")))   # fingers curled over his shoulder
    if os.environ.get("CWRISTY"):   # r35 12: the offering hand pointed its knuckles at the lens and read as a fist: turn the palm up/open toward him
        _hb2 = cond.pose.bones["hand_" + _ch]; _hb2.rotation_mode = "XYZ"
        _hb2.rotation_euler = (math.radians(float(os.environ.get("CWRISTX", "0"))), math.radians(float(os.environ["CWRISTY"]) * (1 if _ch == "l" else -1)), 0)
        for _fr in (0, 1): _hb2.keyframe_insert("rotation_euler", frame=_fr)
    if os.environ.get("CNOREACH", "0") == "1":   # the ticket he holds out (between thumb and fingers)
        bpy.context.view_layer.update(); _hbn = cond.pose.bones["hand_" + _ch]; _hp2 = cond.matrix_world @ (_hbn.head * 0.35 + _hbn.tail * 0.65)
        _tk2 = box("cond_ticket", -0.045, 0.045, -0.028, 0.028, 0.0, 0.001, flat("ticket2", (0.96, 0.93, 0.8), rough=0.6), bev=0.0)
        _tip = cond.matrix_world @ cond.pose.bones["middle_01_" + _ch].tail   # r33: at the fingertips and upright, so it shows (it hid inside the fist)
        _tk2.location = _tip + _tw * 0.035 + Vector((0, 0, 0.03)); _tk2.rotation_euler = (math.radians(85), 0, math.atan2(_tw.x, -_tw.y) + math.radians(20))
        _mw2 = _tk2.matrix_world.copy(); bpy.context.view_layer.update(); _tk2.parent = cond; _tk2.parent_type = "BONE"; _tk2.parent_bone = "hand_" + _ch; bpy.context.view_layer.update(); _tk2.matrix_world = _mw2
    # 12x: the conductor stared past the man's head (looked into the window). He looks DOWN at the man's face.
    _cf = link(bpy.data.objects.new("cond_look", None)); _cf.location = his_eye if 'his_eye' in globals() else (man.matrix_world @ man.pose.bones["head"].head)
    _cfw = (cond.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
    for _bn, _amt in (("neck_01", 0.5 * float(os.environ.get("CLOOK", "1"))), ("head", 0.8 * float(os.environ.get("CLOOK", "1")))):   # r22: full look-down + 30 deg lean craned his neck forward like a hook
        _pb = cond.pose.bones[_bn]; _m = (cond.matrix_world @ _pb.matrix).to_3x3()
        _best = max((("TRACK_X", _m.col[0]), ("TRACK_NEGATIVE_X", -_m.col[0]), ("TRACK_Z", _m.col[2]), ("TRACK_NEGATIVE_Z", -_m.col[2])), key=lambda q: q[1].normalized().dot(_cfw))[0]
        _c = _pb.constraints.new("DAMPED_TRACK"); _c.target = _cf; _c.track_axis = _best; _c.influence = _amt
    if os.environ.get("CONDCAP", "1") == "1":
        # the director 13:36: the inspector wears a black peaked cap (ref: rail conductor / ticket inspector caps: stiff round
        # crown slightly wider at the top, 4 cm band, short black patent visor angled down ~15 deg, worn matte wool)
        import bmesh as _bmc
        bpy.context.view_layer.update()
        _hb = cond.pose.bones["head"]; _HM = cond.matrix_world @ _hb.matrix
        _cb2 = [c for c in cond.children_recursive if c.type == "MESH" and c.name.endswith(".body")][0]
        _dg = bpy.context.evaluated_depsgraph_get(); _be = _cb2.evaluated_get(_dg); _me = _be.to_mesh()
        _hp = _HM.translation; _vz = [(_cb2.matrix_world @ v.co) for v in _me.vertices if ((_cb2.matrix_world @ v.co) - _hp).length < 0.3]
        _ztop = max(v.z for v in _vz)
        _up = (_HM.to_3x3() @ Vector((0, 1, 0))).normalized()   # head bone Y = up along the head
        # 12y: placing along 'up' from the world-z top floated the cap behind his tilted head. Use the crown vertex
        # (furthest along the head's own up axis) and the head's own size
        _crown = max(_vz, key=lambda v: (v - _hp).dot(_up)); _be.to_mesh_clear()
        _hv = [v for v in _vz if (v - _hp).dot(_up) > 0.02]; _cen = sum(_hv, Vector()) / max(len(_hv), 1)
        _up = (_crown - _cen).normalized(); print("CAPUP", tuple(round(x, 2) for x in _up))
        # 12a: body forward was not the face direction (his head turns down/sideways to the man): the visor cut across
        # his eye. Face direction = the posed head bone's own side axis that best matches the body's forward
        _bf = (cond.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized(); _H3 = _HM.to_3x3()
        _fwd = max((_H3.col[0], -_H3.col[0], _H3.col[2], -_H3.col[2]), key=lambda q: q.normalized().dot(_bf)).normalized()
        _eyc = [c for c in cond.children_recursive if "eyeball" in c.name.lower()]
        if len(_eyc) >= 2 and os.environ.get("CAPEYES", "1") == "1":   # r25: turned toward the lens, the body-forward pick put the visor behind his ear; the eyes say where the face is
            _ec = sum((c.matrix_world.translation for c in _eyc[:2]), Vector()) / 2; _fwd = (_ec - _hp).normalized()
        _fwd = (_fwd - _up * _fwd.dot(_up)).normalized(); print("CAPFWD", tuple(round(x, 2) for x in _fwd))
        _sd = _fwd.cross(_up).normalized()
        # 12z: the crown-centroid axis leans back (long skull at the back): tip the cap forward onto the brow
        _up = (_up + _fwd * math.tan(math.radians(float(os.environ.get("CAPTILT", "22"))))).normalized()
        _fwd = (_fwd - _up * _fwd.dot(_up)).normalized(); _sd = _fwd.cross(_up).normalized()
        _ctr = _hp + _up * ((_crown - _hp).dot(_up) - float(os.environ.get("CAPDOWN", "0.095")))   # band ~5 cm below the crown
        _R0, _R1, _H = float(os.environ.get("CAPR", "0.098")), float(os.environ.get("CAPR", "0.098")) * float(os.environ.get("CAPFLARE", "1.2")), float(os.environ.get("CAPH", "0.062"))   # coord. r55: read as a tall black cylinder sitting high; real inspector caps: low, flat wide crown
        _bm = _bmc.new(); _seg = 32; _rings = []
        for _k, (_rr, _hh) in enumerate(((_R0, 0.0), (_R0 * 1.01, 0.04), (_R1, _H * 0.85), (_R1 * 0.97, _H))):
            _rings.append([_bm.verts.new(_ctr + _up * _hh + (_fwd * math.cos(2 * math.pi * i / _seg) * 1.04 + _sd * math.sin(2 * math.pi * i / _seg)) * _rr
                                         + (_up * 0.012 * max(0, math.cos(2 * math.pi * i / _seg)) if _k >= 2 else Vector())) for i in range(_seg)])
        for _a, _b2 in zip(_rings, _rings[1:]):
            for i in range(_seg): _bm.faces.new((_a[i], _a[(i + 1) % _seg], _b2[(i + 1) % _seg], _b2[i]))
        _bm.faces.new(_rings[-1])
        _cme = bpy.data.meshes.new("cond_cap"); _bm.to_mesh(_cme); _bm.free()
        _cap = bpy.data.objects.new("cond_cap", _cme); bpy.context.scene.collection.objects.link(_cap)
        _cap.modifiers.new("solid", "SOLIDIFY").thickness = 0.004; _cap.modifiers.new("sub", "SUBSURF").levels = 2
        for _pl in _cme.polygons: _pl.use_smooth = True
        # visor: a flattened half-disc at the band's front, tilted down 15 deg
        _bm = _bmc.new(); _vs = []
        _vd = (_fwd * math.cos(math.radians(15)) - _up * math.sin(math.radians(15))).normalized()
        for i in range(17):
            a = math.pi * i / 16; _e = _ctr + _up * 0.004 + _sd * math.cos(a) * _R0 * 0.98 + _fwd * math.sin(a) * _R0 * 1.0
            _vs.append((_bm.verts.new(_e), _bm.verts.new(_e + _vd * 0.055 * math.sin(a) ** 0.6 + _sd * math.cos(a) * 0.01)))
        for i in range(16): _bm.faces.new((_vs[i][0], _vs[i + 1][0], _vs[i + 1][1], _vs[i][1]))
        _vme = bpy.data.meshes.new("cond_visor"); _bm.to_mesh(_vme); _bm.free()
        _vis = bpy.data.objects.new("cond_visor", _vme); bpy.context.scene.collection.objects.link(_vis)
        _vis.modifiers.new("solid", "SOLIDIFY").thickness = 0.004; _vis.modifiers.new("sub", "SUBSURF").levels = 2
        _wm, _wt, _wb = new_mat("cap_wool"); _wb.inputs["Base Color"].default_value = (0.012, 0.012, 0.014, 1); _wb.inputs["Roughness"].default_value = 0.9
        _wn = _wt.nodes.new("ShaderNodeTexNoise"); _wn.inputs["Scale"].default_value = 300; _wbp = _wt.nodes.new("ShaderNodeBump"); _wbp.inputs["Strength"].default_value = 0.25
        _wt.links.new(_wn.outputs[0], _wbp.inputs["Height"]); _wt.links.new(_wbp.outputs[0], _wb.inputs["Normal"])
        _pm, _pt, _pb2 = new_mat("cap_visor"); _pb2.inputs["Base Color"].default_value = (0.008, 0.008, 0.009, 1); _pb2.inputs["Roughness"].default_value = 0.28
        _pn = _pt.nodes.new("ShaderNodeTexNoise"); _pn.inputs["Scale"].default_value = 18; _pt.links.new(_pn.outputs[0], _pb2.inputs["Roughness"])  # scuffed shine, not mirror
        _cme.materials.append(_wm); _vme.materials.append(_pm)
        for _o in (_cap, _vis):
            _mw = _o.matrix_world.copy(); _o.parent = cond; _o.parent_type = "BONE"; _o.parent_bone = "head"; bpy.context.view_layer.update(); _o.matrix_world = _mw
        print("CONDCAP ok top %.3f" % _ztop)
    if os.environ.get("CONDHAIR", "taper") == "under":   # r28: the cap covers the crown, so only a trimmed dark band shows at the sides/nape: hide his curly hair (it poked out above and below the cap)
        for _o in cond.children_recursive:
            if "hair" in _o.name.lower() or "brow" in _o.name.lower() and False: _o.hide_render = True; _o.hide_viewport = True
        print("CONDHAIR under")
    if os.environ.get("CONDHAIR", "taper") == "taper":
        try:
            import leads as _ldc
            _cb = [c for c in cond.children_recursive if c.type == "MESH" and c.name.endswith(".body")][0]
            _hh, _hc = _ldc.short_cut(cond, _cb, n=150000, seed=33, tag="cond")
            _ldc.attach_to_head(_hh, cond, _cb); _ldc.attach_to_head(_hc, cond, _cb)
            for _o in cond.children_recursive:
                if "hair" in _o.name.lower() and _o not in (_hh, _hc) and _o.type in ("MESH", "CURVES"): _o.hide_render = True
            print("CONDHAIR taper")
        except Exception as _e: print("CONDHAIR skip", _e)
    bpy.context.view_layer.update()

def shot_cam(SHOT):
  if SHOT == "2":     # his point of view: across the aisle to her, a pole soft in the foreground
    _c = his_eye + Vector((0.05, -0.12, -0.02)); _t = her_eye + Vector((0, 0, -0.12))
    return camera(tuple(_c), tuple(_t), lens=52, fstop=1.8, focus=(her_eye - _c).length)
  elif SHOT == "4":    # across the aisle: the two of them side by side, she laughs
    _m = (his_eye + her_eye) / 2
    _c = _m + Vector((0.35, 2.05, -0.12))
    return camera(tuple(_c), tuple(_m + Vector((0, 0, -0.32))), lens=38, fstop=2.4, focus=(_m - _c).length)
  elif SHOT == "12":   # end of the line: him alone, the conductor's hand on his shoulder, wider and darker than shot 2
    if os.environ.get("CFRONT", "1") == "1" and bpy.data.objects.get(cond.name if 'cond' in globals() else ""):
        # side view along the bench: the conductor (in the aisle, facing him) and the seated man both in profile,
        # neither blocks the other (from the front the conductor's back filled the frame: 12t)
        _ch_ = cond.matrix_world @ cond.pose.bones["head"].head
        _mid = (his_eye + _ch_) / 2 + Vector((0, 0, -0.18))
        _c = _mid + _ms * float(os.environ.get("C12SIDE", "1.9")) + _mf * 0.25 + Vector((0, 0, 0.05))
        return camera(tuple(_c), tuple(_mid), lens=35, fstop=2.4, focus=(_mid - _c).length)
    _c = his_eye + Vector(tuple(float(v) for v in os.environ.get("C12", "-0.25,-1.5,0.0").split(",")))
    _aim = his_eye + Vector(tuple(float(v) for v in os.environ.get("C12AIM", "0.18,-0.05,-0.22").split(",")))
    return camera(tuple(_c), tuple(_aim), lens=float(os.environ.get("C12LENS", "40")), fstop=2.4, focus=(his_eye - _c).length)
  elif SHOT in ("3", "13"):   # her close-up, almost into the lens (5 deg off his eyeline); 13 = the same frame, empty
    _d = (his_eye - her_eye); _d.z = 0; _d = _d.normalized()
    _c = her_eye + _d * 2.0 + Vector((0, 0, -0.03)) + _d.cross(Vector((0, 0, 1))) * 0.17
    if SHOT == "13":   # same place as her close-up, tilted down to the empty seat where the scarf lies
        _t = her_eye + Vector((0, 0, -0.62))
        return camera(tuple(_c), tuple(_t), lens=60, fstop=2.2, focus=(_t - _c).length)
    return camera(tuple(_c), tuple(her_eye + Vector((0, 0, -0.07))), lens=85, fstop=2.0, focus=(her_eye - _c).length)
  return camera(tuple(CAM_LOC), tuple(Vector((mid.x, mid.y - 0.15, mid.z - 0.12))), lens=35, fstop=2.8, focus=(her_eye - CAM_LOC).length)
SHOTS = [x for x in os.environ.get("SHOTS", SHOT).split(",") if x]
CAMS = {k: shot_cam(k) for k in SHOTS}
if SHOT or SHOTS:
    cam, cd = CAMS[SHOTS[0]] if SHOTS else shot_cam(SHOT)
else:
    cam, cd = camera(tuple(CAM_LOC), tuple(Vector((mid.x, mid.y - 0.15, mid.z - 0.12))), lens=float(os.environ.get("LENS", "35")) if os.environ.get("STYLE","real") != "diorama" else 40.0,
                 fstop=2.8, focus=(her_eye - CAM_LOC).length)

# ---------- style variants (STYLE env) ----------
STYLE = os.environ.get("STYLE", "real")
CHAR_OBS = [o for o in bpy.data.objects if o.name.startswith("him.") or o.name.startswith("her.")]
PALETTE = [("body", (0.78, 0.54, 0.44)), ("sweater", (0.46, 0.45, 0.47)), ("wool_pants", (0.13, 0.13, 0.16)),
           ("casualsuit", (0.11, 0.12, 0.15)), ("shoes", (0.05, 0.045, 0.045)), ("ponytail", (0.07, 0.04, 0.025)),
           ("short02", (0.035, 0.025, 0.018)), ("strands", (0.05, 0.03, 0.02)), ("eyebrow", (0.05, 0.035, 0.025)),
           ("eyelash", (0.03, 0.02, 0.02)), ("teeth", (0.85, 0.83, 0.78)), ("tongue", (0.6, 0.25, 0.25)),
           ("moquette", (0.12, 0.22, 0.48)), ("wall", (0.78, 0.74, 0.64)), ("ceiling", (0.82, 0.8, 0.74)),
           ("floor", (0.32, 0.33, 0.35)), ("steel", (0.62, 0.63, 0.66)), ("dark_trim", (0.08, 0.08, 0.1)),
           ("scarf", (0.62, 0.03, 0.04)), ("book_cloth", (0.18, 0.35, 0.22)), ("book_pages", (0.9, 0.86, 0.74)),
           ("door", (0.5, 0.52, 0.55)), ("handle", (0.85, 0.85, 0.8)), ("strap", (0.06, 0.06, 0.06)), ("ad0", (0.85, 0.6, 0.2)),
           ("ad1", (0.25, 0.45, 0.7)), ("ad2", (0.8, 0.78, 0.7)), ("ad3", (0.3, 0.6, 0.4)), ("ad4", (0.9, 0.82, 0.7)),
           ("route_map", (0.9, 0.9, 0.86)), ("vent", (0.4, 0.4, 0.42)), ("yellow", (0.8, 0.6, 0.05)), ("cctv", (0.06, 0.06, 0.07))]
KEEP = ("high-poly", "glass", "fluoro", "tlamp", "exit", "mapc")

def pal(name):
    n = name.lower()
    for k, c in PALETTE:
        if k in n:
            return c
    return None

def restyle(kind):
    """kind: 'clay' or 'plastic'. Every material (but eyes, glass, lights) -> hand-made material from the palette."""
    cache = {}
    for o in bpy.data.objects:
        if o.type not in ("MESH", "CURVE", "CURVES"):
            continue
        mats = o.data.materials
        for i, m in enumerate(mats):
            if m is None or any(k in m.name.lower() for k in KEEP):
                continue
            c = pal(m.name) or pal(o.name)
            if c is None:
                continue
            key = (kind, c)
            if key not in cache:
                mm, nt, b = new_mat("%s_%d" % (kind, len(cache)))
                b.inputs["Base Color"].default_value = (*c, 1)
                if kind == "clay":
                    b.inputs["Roughness"].default_value = 0.62
                    set_in(b, "Subsurface Weight", 0.12); set_in(b, "Subsurface Radius", (0.6, 0.3, 0.2))
                    set_in(b, "Subsurface Scale", 0.02)
                    tc = nt.nodes.new("ShaderNodeTexCoord")
                    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 55
                    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 18; nz.inputs["Detail"].default_value = 6
                    nt.links.new(tc.outputs["Object"], vo.inputs[0]); nt.links.new(tc.outputs["Object"], nz.inputs[0])
                    mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "ADD"
                    nt.links.new(vo.outputs[0], mx.inputs[0]); nt.links.new(nz.outputs[0], mx.inputs[1])
                    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.003
                    nt.links.new(mx.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
                else:   # painted plastic figurine / model
                    b.inputs["Roughness"].default_value = 0.42
                    set_in(b, "Specular IOR Level", 0.45)
                    if "steel" in m.name.lower():
                        b.inputs["Metallic"].default_value = 0.8; b.inputs["Roughness"].default_value = 0.3
                cache[key] = mm
            mats[i] = cache[key]

def solid_hair():
    for nm in ("him.hair_strands", "her.ponytail01.strands"):
        o = bpy.data.objects.get(nm)
        if o: o.hide_render = True
    for nm in ("him.short02", "her.ponytail01"):
        o = bpy.data.objects.get(nm)
        if o:
            o.hide_render = False
            for md in list(o.modifiers):
                if md.type == "DISPLACE": o.modifiers.remove(md)
            sub = o.modifiers.new("sub", "SUBSURF"); sub.levels = 1; sub.render_levels = 2

def hide(prefixes):
    for o in bpy.data.objects:
        if any(o.name.startswith(p) for p in prefixes):
            o.hide_render = True

def sky_backdrop(colors=((1.0, 0.55, 0.22), (0.95, 0.42, 0.4), (0.35, 0.3, 0.6), (0.08, 0.1, 0.25)), strength=3.0):
    """Big painted sunset (gradient + soft clouds) seen through the windows, both sides."""
    m, nt, b = new_mat("sky_paint")
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = -1.0; mr.inputs[2].default_value = 6.0
    nt.links.new(sep.outputs[2], mr.inputs[0])
    cr = nt.nodes.new("ShaderNodeValToRGB")
    els = cr.color_ramp.elements
    els[0].position = 0.0; els[0].color = (*colors[0], 1); els[1].position = 1.0; els[1].color = (*colors[3], 1)
    e = els.new(0.18); e.color = (*colors[1], 1)
    e = els.new(0.42); e.color = (*colors[2], 1)
    nt.links.new(mr.outputs[0], cr.inputs[0])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.35; nz.inputs["Detail"].default_value = 4
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.35, 1, 1.6)
    nt.links.new(tc.outputs["Object"], mp.inputs[0]); nt.links.new(mp.outputs[0], nz.inputs[0])
    cl = nt.nodes.new("ShaderNodeMapRange"); cl.inputs[1].default_value = 0.5; cl.inputs[2].default_value = 0.68
    nt.links.new(nz.outputs[0], cl.inputs[0])
    mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "SCREEN"
    nt.links.new(cl.outputs[0], mix.inputs[0]); nt.links.new(cr.outputs[0], mix.inputs[6]); mix.inputs[7].default_value = (1.0, 0.85, 0.75, 1)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs[1].default_value = strength
    nt.links.new(mix.outputs[2], em.inputs[0])
    out = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"][0]
    nt.links.new(em.outputs[0], out.inputs[0])
    for s_ in (-1, 1):
        p = box("sky%d" % s_, -300, 300, s_ * 12 - 0.05, s_ * 12 + 0.05, -25, 25, m)
        p.visible_shadow = False; p.visible_diffuse = False; p.visible_glossy = False

if STYLE == "anime":
    hide(["tunnel", "cable", "tlamp", "glass", "enddoor_glass"])
    sky_backdrop()
    sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 7.0; sun.color = (1.0, 0.62, 0.35); sun.angle = math.radians(1.5)
    so = link(bpy.data.objects.new("sun", sun)); so.rotation_euler = Vector((0.35, 1.0, -0.22)).to_track_quat("-Z", "Y").to_euler()
    for o in bpy.data.objects:
        if o.type == "LIGHT" and o.name.startswith("fl"):
            o.data.energy *= 0.35; o.data.color = (0.9, 0.85, 1.0)
    M_TUBE.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.5
elif STYLE == "clay":
    restyle("clay"); solid_hair()
    hide(["tunnel", "cable", "tlamp"])
    sky_backdrop(colors=((0.25, 0.3, 0.55), (0.12, 0.16, 0.38), (0.06, 0.08, 0.22), (0.03, 0.04, 0.12)), strength=1.2)
    for o in bpy.data.objects:
        if o.type == "LIGHT" and o.name.startswith("fl"):
            o.data.color = (1.0, 0.9, 0.75); o.data.energy *= 0.9
    for o in CHAR_OBS:
        if o.type == "MESH" and "high-poly" not in o.name and "teeth" not in o.name and "tongue" not in o.name:
            tx = bpy.data.textures.get("lumps") or bpy.data.textures.new("lumps", "CLOUDS")
            tx.noise_scale = 0.06
            d = o.modifiers.new("lumps", "DISPLACE"); d.texture = tx; d.strength = 0.0035; d.mid_level = 0.5
elif STYLE == "diorama":
    restyle("plastic"); solid_hair()
    # cut the model open: no ceiling, no near-side upper wall, no ceiling props
    hide(["ceiling", "wall_up1", "pillar1_", "glass1_", "frame_b1_", "ad1_", "tube1", "rail1", "strap1_", "handle1_",
          "vent", "cctv", "tunnel", "cable", "tlamp", "pole1_"])
    for o in bpy.data.objects:
        if o.type == "LIGHT": o.hide_render = True
    # wooden table and a warm desk lamp in a dim room
    wood = flat("table_wood", (0.32, 0.18, 0.09), rough=0.5, bump=0.15, bscale=40)
    box("table", -9, 9, -6, 6, -0.30, -0.06, wood)
    box("modelbase", -L / 2 - 0.25, L / 2 + 0.25, -YW - 0.25, YW + 0.25, -0.12, -0.051, flat("base_grey", (0.2, 0.2, 0.22), rough=0.6))
    box("roomwall", -12, 12, -9, -8.9, -1, 10, flat("room", (0.35, 0.3, 0.26), rough=0.9))
    light("AREA", "lamp", (-1.5, 3.5, 9.0), 4200, (1.0, 0.82, 0.62), size=3.0, look=(0.3, -0.3, 0.6))
    light("AREA", "top", (0.3, 0.0, 6.0), 1800, (1.0, 0.9, 0.78), size=5.0, look=(0.3, 0.0, 0.0))
    light("AREA", "fill", (6, -6, 5), 600, (0.7, 0.8, 1.0), size=6.0, look=(0, 0, 0.5))
    world(top=(0.03, 0.025, 0.02), strength=1.0)
    for o in bpy.data.objects:
        if o.name.startswith("tube0") or o.name.startswith("tube-"):
            pass

if STYLE == "diorama":
    cd.dof.aperture_fstop = 0.6
    print("DBG floor", bpy.data.objects["floor"].data.materials[0].name, bpy.data.objects["floor"].hide_render, bpy.data.objects["floor"].data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value[:])
if STYLE in ("real", "anime"):
    finish_all()
if os.environ.get("PROBE"):
    bpy.context.view_layer.update()
    for r in (wom,man):
        for bn in ("hand_l","hand_r","lowerarm_l","upperarm_l"):
            pb=r.pose.bones[bn]; print("PROBE",r.name,bn,[round(v,3) for v in r.matrix_world@pb.head],[round(v,3) for v in r.matrix_world@pb.tail])
    for o in bpy.data.objects:
        if o.name.endswith("_t"): print("PROBE target",o.name,[round(v,3) for v in o.location])
    dg=bpy.context.evaluated_depsgraph_get()
    for o in wom.children_recursive:
        if o.type!="MESH": continue
        e=o.evaluated_get(dg); me=e.to_mesh()
        pts=[e.matrix_world@v.co for v in me.vertices]
        sel=[p for p in pts if p.y<-1.0 and 0.35<p.z<0.7 and p.x>0.85]
        if sel: print("PROBE mesh",o.name,len(sel),[round(v,2) for v in sel[0]], "hide_render",o.hide_render)
        e.to_mesh_clear()
    raise SystemExit
# keep the scarf matte and the steel a bit shiny
# passes for the styles
vl = sc.view_layers[0]
vl.use_pass_diffuse_color = True
vl.use_pass_diffuse_direct = True
vl.use_pass_diffuse_indirect = True
vl.use_pass_glossy_direct = True
vl.use_pass_normal = True
vl.use_pass_z = True
vl.use_pass_object_index = True
for i, o in enumerate(bpy.data.objects):
    o.pass_index = 1 + (hash(o.name) % 200)
for o in man.children_recursive: o.pass_index = 210
for o in wom.children_recursive: o.pass_index = 220
for o in bpy.data.objects:
    if o.name.startswith("scarf") or o.name.startswith("fringe"): o.pass_index = 230
    if o.name.startswith("book"): o.pass_index = 240
OUT = os.environ.get("OUT", "/home/claude/train/out")
# --- region render (BORDER=x0,y0,x1,y1 in 0..1, y from bottom): only the changed part is rendered ---
if os.environ.get("BORDER"):
    _b = [float(v) for v in os.environ["BORDER"].split(",")]
    bpy.context.scene.render.use_border = True; bpy.context.scene.render.use_crop_to_border = False
    bpy.context.scene.render.border_min_x, bpy.context.scene.render.border_min_y, bpy.context.scene.render.border_max_x, bpy.context.scene.render.border_max_y = _b
os.makedirs(OUT, exist_ok=True)
try:
    sc.render.image_settings.media_type = "MULTI_LAYER_IMAGE"
except Exception as e:
    print("media_type", e)
sc.render.image_settings.file_format = "OPEN_EXR_MULTILAYER"
sc.render.image_settings.color_depth = "32"
sc.render.filepath = os.path.join(OUT, "base.exr")
sc.frame_start = 1; sc.frame_end = max(1, CLOTH_FR)
# ---------- her red leather bag (the director Dec 22: the scarf failed after 2 rounds, so the forgotten object is her red bag) ----------
if os.environ.get("BAG", "1") == "1":
    os.environ["SEATSCARF"] = "0"
    for _n in ("scarf_long", "scarf_roll", "scarf_roll_lower"):
        _o = bpy.data.objects.get(_n)
        if _o: _o.hide_render = True; _o.hide_viewport = True
    import importlib, bag; importlib.reload(bag)
    _pel = bone_w(wom, "pelvis")
    _sd = (man.matrix_world.translation - wom.matrix_world.translation).dot(side)
    _bs = -1.0 if _sd > 0.05 else 1.0                      # on the seat on her other side, away from him
    _bp = _pel + side * (_bs * float(os.environ.get("BAGX", "0.42"))) + fwd * 0.02
    for _o in [o for o in bpy.data.objects if o.hide_render and o.type in ("MESH", "CURVES")]: _o.hide_viewport = True
    bpy.context.view_layer.update(); _dg = bpy.context.evaluated_depsgraph_get()
    _hit, _hp, _hn, _, _ho, _ = sc.ray_cast(_dg, _bp + Vector((0, 0, 0.5)), Vector((0, 0, -1)))
    for _o in bpy.data.objects:
        if _o.hide_viewport and not _o.name.startswith("scarf"): _o.hide_viewport = False
    _bz = (_hp.z if _hit else _pel.z - 0.08) + 0.002
    print("BAG seat z", _bz, _ho.name if _hit else None)
    _yaw = math.atan2(fwd.y, fwd.x) - math.pi / 2 + math.radians(float(os.environ.get("BAGYAW", "-14")))   # front faces the aisle, a little turned
    # the director Dec 22: a small detailed saddle crossbody with a thin strap (bag2), lying flap-up; round bottom toward the aisle,
    # the strap loops back toward the seat back so nothing hangs off the cushion edge
    import bag2; importlib.reload(bag2)
    _bmode = os.environ.get("BAGMODE", "lean")   # upright against the seat back reads in every shot; flat it vanished below frame in 2
    _bp2 = _bp + fwd * float(os.environ.get("BAGF", "-0.06" if _bmode == "lean" else "0.10"))
    bag2.make_crossbody((_bp2.x, _bp2.y, _bz), yaw=_yaw + math.pi, mode=_bmode)
    bpy.context.view_layer.update()

if os.environ.get("HIDEHER") == "1":
    # she has left: hide her, her book; the scarf she left behind is released and falls onto her seat
    for o in list(wom.children_recursive) + [bpy.data.objects.get("book_root")]:
        if o is None: continue
        o.hide_render = True
        for md in list(getattr(o, "modifiers", [])):
            if md.type == "COLLISION": o.modifiers.remove(md)
        for ch in o.children_recursive: ch.hide_render = True
    if bpy.data.objects.get("scarf_roll"): bpy.data.objects["scarf_roll"].hide_render = True   # the roll only exists round her neck
    _sc = bpy.data.objects.get("scarf_long")
    if _sc is not None:
        for md in _sc.modifiers:
            if md.type == "CLOTH": md.settings.vertex_group_mass = ""
            if md.name == "bunch": md.strength = 0.0
    if _sc is not None and os.environ.get("SEATSCARF", "1") == "1":
        # left behind: the scarf lies flat on her seat in a loose coil, one end over the front edge. Sculpted, not
        # simulated (the simulation kept it standing up in the air)
        bpy.data.objects.remove(_sc, do_unlink=True)
        _pel = bone_w(wom, "pelvis")
        for _o in [o for o in bpy.data.objects if o.hide_render and o.type in ("MESH", "CURVES")]: _o.hide_viewport = True
        bpy.context.view_layer.update(); _dg = bpy.context.evaluated_depsgraph_get()
        _hit, _hp, _hn, _, _ho, _ = sc.ray_cast(_dg, _pel + Vector((0, 0, 0.6)), Vector((0, 0, -1)))
        SZ = (_hp.z if _hit else _pel.z - 0.1) + 0.005
        print("SEATSCARF seat z", SZ, _ho.name if _hit else None)
        for _o in bpy.data.objects:
            if _o.hide_viewport: _o.hide_viewport = False
        bpy.context.view_layer.update()
        base = Vector((_pel.x, _pel.y, SZ)) + fwd * 0.06
        pts = []; N = 120
        for k in range(N + 1):
            t = k / N
            # a loose S, as if dropped: two soft bends across the seat, the end slipping over the front edge
            u = t
            p2 = side * (0.17 * math.sin(u * 2 * math.pi * 1.25 + 0.4) * (1 - 0.35 * u)) + fwd * (-0.17 + 0.5 * u + 0.03 * math.sin(u * 9))
            pts.append(base + p2)
        bm = bmesh.new(); lay = bm.loops.layers.uv.new("UVMap"); grid = []; acc = 0.0; NXs = 14
        FRONT = (base + fwd * 0.22)
        for k, c in enumerate(pts):
            t = k / N
            tan = (pts[min(k + 1, N)] - pts[max(k - 1, 0)]); tan.z = 0; tan.normalize()
            wd = tan.cross(up).normalized()
            if k: acc += (c - pts[k - 1]).length
            # where the coil crosses itself, the upper layer lies on top; past the front edge the end falls down
            layer = 0.0
            over = max(0.0, (c - FRONT).dot(fwd))
            row = []
            for i in range(NXs + 1):
                uu = (i / NXs - 0.5) * 0.17 * (0.85 + 0.15 * math.sin(t * 17))
                q = c + wd * uu
                q.z = SZ + layer + 0.004 * math.sin(t * 40 + i * 0.4) + 0.006 * (abs(uu) / 0.085) ** 2 - over * 2.2
                row.append((bm.verts.new(q), (i / NXs * 0.17, acc)))
            grid.append(row)
        for j in range(len(grid) - 1):
            for i in range(NXs):
                qd = (grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i])
                f = bm.faces.new([x[0] for x in qd])
                for lp_, x in zip(f.loops, qd): lp_[lay].uv = x[1]
        _ss = mesh_ob("scarf_seat", bm, M_RED, smooth=True)
        _so = _ss.modifiers.new("thick", "SOLIDIFY"); _so.thickness = 0.008; _so.offset = 1
        _sd = _ss.modifiers.new("lumps", "DISPLACE"); _sd.texture = bpy.data.textures.new("seat_lumps", "CLOUDS"); _sd.texture.noise_scale = 0.03; _sd.strength = 0.006
        _sub = _ss.modifiers.new("sub", "SUBSURF"); _sub.levels = 1; _sub.render_levels = 2
if CLOTH:
    for _f in range(1, CLOTH_FR + 1):
        sc.frame_set(_f)
    # guard: an exploded cloth (spikes metres long) falls back to the sculpted static scarf instead of being rendered
    _scl = bpy.data.objects.get("scarf_long")
    if _scl is not None and any(m.type == "CLOTH" for m in _scl.modifiers):
        _off = [m for m in _scl.modifiers if m.type != "CLOTH" and m.show_viewport]
        for m in _off: m.show_viewport = False
        bpy.context.view_layer.update()
        _ev = _scl.evaluated_get(bpy.context.evaluated_depsgraph_get()); _me = _ev.to_mesh()
        _base = [v.co.copy() for v in _scl.data.vertices]
        _mx = max(((_me.vertices[i].co - _base[i]).length for i in range(min(len(_base), len(_me.vertices)))), default=0)
        _ev.to_mesh_clear(); print("SCARF_MAXMOVE %.3f" % _mx)
        for m in _off: m.show_viewport = True
        bpy.context.view_layer.update()
        _ev2 = _scl.evaluated_get(bpy.context.evaluated_depsgraph_get())
        _d_full = max(_ev2.dimensions); _d_base = max(_scl.data.vertices[i].co[a] for i in range(len(_scl.data.vertices)) for a in (0,)) * 0 + max((max(v.co[a] for v in _scl.data.vertices) - min(v.co[a] for v in _scl.data.vertices)) for a in range(3))
        print("SCARF_SIZE full %.2f base %.2f" % (_d_full, _d_base))
        if _d_full > 1.5 * _d_base + 0.1: _mx = 99
        if _mx > float(os.environ.get("SCGUARD", "0.45")):
            print("SCARF_EXPLODED -> static fallback")
            for _m in list(_scl.modifiers):
                if _m.type == "CLOTH": _scl.modifiers.remove(_m)
exec(open("/home/claude/train/clipcheck.py").read()) if os.environ.get("STYLE","real")=="real" else None
import importlib, precheck; importlib.reload(precheck); precheck.run(os.environ.get("OUT"))
if os.environ.get("PRECHECK_ONLY"): print("PRECHECK_ONLY: no render"); sys.exit(0)
RENDER_FR = int(os.environ.get("RENDER_FR", str(CLOTH_FR if CLOTH else 1)))
sc.frame_set(RENDER_FR)
if os.environ.get("PPROBE"):
    exec(open(os.environ["PPROBE"]).read()); raise SystemExit
if os.environ.get("SAVE"):
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "scene.blend"))
    if os.environ.get("SAVEBLEND"): print("SAVEBLEND", OUT); sys.exit(0)   # anime pipeline: stylize2.py renders it
if os.environ.get("BORDER"):
    x0,y0,x1,y1=[float(v) for v in os.environ["BORDER"].split(",")]
    sc.render.use_border=True; sc.render.use_crop_to_border=True
    sc.render.border_min_x,sc.render.border_min_y,sc.render.border_max_x,sc.render.border_max_y=x0,y0,x1,y1
t0 = time.time()
if os.environ.get("ANIM"):
    try:
        sc.render.image_settings.media_type = "IMAGE"
    except Exception:
        pass
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "8"
    sc.render.filepath = os.path.join(OUT, "f_")
    sc.frame_start = 1; sc.frame_end = CLOTH_FR
    bpy.ops.render.render(animation=True)
    print("RENDER_SECONDS %.1f" % (time.time() - t0)); raise SystemExit
if len(SHOTS) > 1:
    sc.render.image_settings.media_type = "IMAGE" if hasattr(sc.render.image_settings, "media_type") else None
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "16"
    for k in SHOTS:
        sc.camera = CAMS[k][0]; t1 = time.time()
        bpy.ops.render.render(write_still=False)
        bpy.data.images["Render Result"].save_render(os.path.join(OUT, "shot_%s.png" % k), scene=sc)
        print("SHOT_DONE", k, "%.1f" % (time.time() - t1))
    raise SystemExit
bpy.ops.render.render(write_still=True)
print("RENDER_SECONDS %.1f" % (time.time() - t0))
img = bpy.data.images["Render Result"]
sc.render.image_settings.media_type = "IMAGE" if hasattr(sc.render.image_settings, "media_type") else None
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_depth = "16"
img.save_render(os.path.join(OUT, "beauty.png"), scene=sc)
print("saved beauty")
