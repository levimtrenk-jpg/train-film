"""Shared bits for the dream stills: the couple (same look as in the train), her red scarf (static wrap),
hair as strands, posing helpers, render + save."""
import os, sys, math, time
os.environ.setdefault("HUMANS", "/home/claude/b3d/humans")
sys.path.insert(0, "/home/claude/anim-engine/films/violin")
sys.path.insert(0, "/home/claude/train")
import lib
from lib import *  # noqa
import bpy, bmesh
from mathutils import Vector
import people

sc = lib.sc
sc.cycles.samples = int(os.environ.get("SMP", "64"))
sc.cycles.denoising_input_passes = os.environ.get("DENPASS", "RGB_ALBEDO_NORMAL"); sc.cycles.denoising_prefilter = os.environ.get("DENPRE", "ACCURATE")   # hair9: suspect the denoiser smears fine strands into lumps
sc.render.resolution_x, sc.render.resolution_y = int(os.environ.get("W", "1920")), int(os.environ.get("H", "1080"))
sc.render.resolution_percentage = 100
OUT = os.environ.get("OUT", "/tmp/dream")
# --- region render (BORDER=x0,y0,x1,y1 in 0..1, y from bottom): only the changed part is rendered ---
if os.environ.get("BORDER"):
    _b = [float(v) for v in os.environ["BORDER"].split(",")]
    bpy.context.scene.render.use_border = True; bpy.context.scene.render.use_crop_to_border = False
    bpy.context.scene.render.border_min_x, bpy.context.scene.render.border_min_y, bpy.context.scene.render.border_max_x, bpy.context.scene.render.border_max_y = _b
os.makedirs(OUT, exist_ok=True)


def recolor(ob, rgb, replace=None):
    """Tint a garment. A tint multiplies the old texture, so a dark fabric stays dark: when the new colour is light
    (or replace=True) the base colour is replaced outright and only the fabric's bump is kept."""
    if replace is None: replace = (0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]) > 0.45
    if replace:
        for m in ob.data.materials:
            if not m or not m.use_nodes: continue
            for b in [n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"][:1]:
                for l in list(b.inputs["Base Color"].links): m.node_tree.links.remove(l)
                b.inputs["Base Color"].default_value = (*rgb, 1)
        return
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


def couple(him_loc, him_yaw, her_loc, her_yaw, him_pose="stand", her_pose="stand", age=0.0):
    """age 0 = young, 1 = old (grey hair, a little stooped)."""
    him = people.person("man", loc=him_loc, yaw=him_yaw, pose=him_pose, suffix="him", val=0.5)
    her = people.person("woman", loc=her_loc, yaw=her_yaw, pose=her_pose, suffix="her", val=0.55, tint=(1.0, 0.97, 0.92))
    bpy.context.view_layer.update()
    for o in her.children_recursive:
        if "pants" in o.name: recolor(o, (0.035, 0.06, 0.13))
        if "sweater" in o.name: recolor(o, (0.42, 0.36, 0.28))
    for o in him.children_recursive:
        if "casualsuit" in o.name: recolor(o, (0.05, 0.065, 0.1))
    import leads
    leads.finish(him, "him"); leads.finish(her, "her", scarf=True); leads.clothes_fix(him, "him"); leads.clothes_fix(her, "her")
    # people models (the director approved Dec 24 03:25): straight neutral stance for standing figures (the mocap 'stand' clip was an
    # adult sway that also changed their height), shoe collars cut under the trousers. Every still gets the same leads.
    if os.environ.get("PEOPLEFIX", "1") == "1":
        import girl as _g
        for rig, ps in ((him, him_pose), (her, her_pose)):
            if ps == "stand": _g.neutral(rig)
        bpy.context.view_layer.update()
        for rig in (him, her):
            try: _g.cut_shoes(rig)
            except Exception as e: print("CUTSHOES fail", e)
    if age > 0:
        for rig in (him, her):
            for bn, a in (("spine_02", 7 * age), ("spine_03", 9 * age), ("neck_01", 10 * age)):
                pb = rig.pose.bones[bn]; pb.rotation_mode = "XYZ"; pb.rotation_euler.x += math.radians(a)
    bpy.context.view_layer.update()
    return him, her


def bw(rig, b, tail=False):
    pb = rig.pose.bones[b]
    return rig.matrix_world @ (pb.tail if tail else pb.head)


def red_wool():
    m, nt, b = new_mat("scarf_red")
    b.inputs["Base Color"].default_value = (0.42, 0.012, 0.02, 1); b.inputs["Roughness"].default_value = 0.85
    set_in(b, "Sheen Weight", 0.8); set_in(b, "Sheen Tint", (1, 0.5, 0.5, 1))
    tc = nt.nodes.new("ShaderNodeTexCoord")
    w = nt.nodes.new("ShaderNodeTexWave"); w.inputs["Scale"].default_value = 160; w.bands_direction = "Z"
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 300
    nt.links.new(tc.outputs["Object"], w.inputs[0]); nt.links.new(tc.outputs["Object"], nz.inputs[0])
    ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "ADD"; nt.links.new(w.outputs[1], ad.inputs[0]); nt.links.new(nz.outputs[0], ad.inputs[1])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; bp.inputs["Distance"].default_value = 0.002
    nt.links.new(ad.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m


def scarf(rig, M=None, ends=True, lens=(0.42, 0.36), lean=0.22):
    """Her red scarf, wrapped twice and resting soft on the shoulders, two ends down the front (static)."""
    M = M or red_wool()
    neck = bw(rig, "neck_01"); neck_t = bw(rig, "neck_01", tail=True); nc = neck.lerp(neck_t, 0.12)
    R = rig.matrix_world.to_3x3(); fwd = (R @ Vector((0, -1, 0))).normalized(); side = (R @ Vector((1, 0, 0))).normalized(); up = Vector((0, 0, 1))
    rows = []
    def hang(top, length, n, rev):
        pts = [(top + fwd * (0.02 + v * lean) + up * (-v * 0.97), side, 0.09) for v in [length * k / n for k in range(n + 1)]]
        return pts[::-1] if rev else pts
    if ends: rows += hang(nc + fwd * 0.125 + side * -0.06 + up * -0.075, lens[0], 24, True)
    NL = 110
    for k in range(1, NL):
        t = k / NL; ang = math.pi / 2 - 0.35 + t * (4 * math.pi + 0.7)
        rad = side * math.cos(ang) + fwd * math.sin(ang)
        r = 0.075 + 0.022 * t + 0.008 * max(0, math.sin(ang)) + 0.005 * math.sin(ang * 5 + t * 9)
        c = nc + rad * r + up * (-0.008 - 0.06 * t - 0.014 * max(0, math.sin(ang)) + 0.006 * math.sin(t * 37))
        blend = min(1.0, min(t, 1 - t) * 10)
        tilt = (up * 0.8 - rad * (0.35 + 0.3 * t)).normalized()
        wd = (side * (1 - blend) + tilt * blend).normalized()
        rows.append((c, wd, 0.09 * (1 - blend) + 0.05 * blend))
    if ends: rows += hang(nc + fwd * 0.12 + side * 0.085 + up * -0.085, lens[1], 20, False)
    bm = bmesh.new(); grid = []; NX = 10
    for c, wd, hw in rows:
        grid.append([bm.verts.new(c + wd * ((i / NX - 0.5) * 2 * hw)) for i in range(NX + 1)])
    for j in range(len(grid) - 1):
        for i in range(NX):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    nends0 = 25 if ends else 0
    ob = mesh_ob("scarf", bm, M, smooth=True)
    # the hanging ends lie on her clothes (moulded onto the sweater), not stiff boards in the air
    sw = [o for o in rig.children_recursive if "sweater" in o.name]
    if ends and sw:
        vg = ob.vertex_groups.new(name="ends"); nr = len(grid); per = NX + 1
        idx = []
        for j in range(nr):
            if j < 25 or j >= nr - 21:
                k = min(j, nr - 1 - j); w = 1.0 if k > 3 else 0.25 * k
                vg.add([j * per + i for i in range(per)], max(w, 0.0), "REPLACE")
        sk = ob.modifiers.new("lie", "SHRINKWRAP"); sk.target = sw[0]; sk.vertex_group = "ends"
        sk.wrap_method = "NEAREST_SURFACEPOINT"; sk.wrap_mode = "OUTSIDE_SURFACE"; sk.offset = 0.012
    so = ob.modifiers.new("thick", "SOLIDIFY"); so.thickness = 0.008
    bu = ob.modifiers.new("bunch", "DISPLACE"); bu.texture = bpy.data.textures.new("bunch", "CLOUDS"); bu.texture.noise_scale = 0.022; bu.strength = 0.012
    sb = ob.modifiers.new("sub", "SUBSURF"); sb.levels = 1; sb.render_levels = 2
    return ob


def arm_to(rig, side, target, pole, frac=None):
    """IK the hand to target. MEASURED: if the target is farther than frac x arm length from the shoulder joint, pull it
    in along the line (a target at >= 100 % renders a dead-straight arm: 5b-5d all four arms elbow 0)."""
    frac = float(os.environ.get("ARMFRAC", "0.82")) if frac is None else frac
    bpy.context.view_layer.update()
    S = rig.matrix_world @ rig.pose.bones["upperarm_" + side].head
    L = (rig.data.bones["upperarm_" + side].length + rig.data.bones["lowerarm_" + side].length) * rig.matrix_world.to_scale().x
    t = Vector(target); d = (t - S).length
    if d > frac * L: t = S + (t - S).normalized() * frac * L
    print("ARMTO %s %s dist %.3f arm %.3f ratio %.2f%s" % (rig.name, side, d, L, d / L, " -> pulled in" if d > frac * L else ""))
    people.reach(rig, "lowerarm_" + side, t, chain=2, pole=Vector(pole))


def render(name="beauty"):
    # every still passes the automatic fault check first (old mistakes caught before anyone looks)
    import importlib, precheck; importlib.reload(precheck); precheck.run(OUT)
    if os.environ.get("DBGMOD"):
        for _o in bpy.data.objects:
            if _o.type == "MESH" and any(k in _o.name for k in os.environ["DBGMOD"].split(",")):
                print("DBG", _o.name, [(m.name, m.type, getattr(m, "vertex_group", "")) for m in _o.modifiers], [g.name for g in _o.vertex_groups][-4:], [m.name for m in _o.data.materials])
    if os.environ.get("PRECHECK_ONLY"): print("PRECHECK_ONLY: no render"); return
    if os.environ.get("SAVEBLEND"):   # anime pipeline: build the scene once, stylize2.py renders it (no realistic render)
        os.makedirs(OUT, exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "scene.blend")); print("SAVEBLEND", OUT); return
    # the director 01:29 / 17:05 fast method: HEADBORDER=him,her renders only the rect round those heads (+ shoulders for her
    # hair), padded; the result is pasted onto the existing still by paste_region.py (rect printed as BORDER_USED)
    if os.environ.get("HEADBORDER"):
        from bpy_extras.object_utils import world_to_camera_view as _w2c
        _pts = []
        for _r in [o for o in bpy.data.objects if o.type == "ARMATURE" and not o.hide_render]:
            _nm = _r.name.lower()
            if not any(k in _nm for k in os.environ["HEADBORDER"].split(",")): continue
            if "head" not in _r.pose.bones: continue
            _hd = _r.matrix_world @ _r.pose.bones["head"].head
            _rad = 0.16 if "him" in _nm else 0.30
            for dx in (-1, 1):
                for dy in (-1, 1):
                    for dz in (-0.9, 1.4):
                        _pts.append(_w2c(sc, sc.camera, _hd + Vector((dx, dy, dz)) * _rad))
        if _pts:
            x0 = max(0, min(p.x for p in _pts) - 0.02); x1 = min(1, max(p.x for p in _pts) + 0.02)
            y0 = max(0, min(p.y for p in _pts) - 0.02); y1 = min(1, max(p.y for p in _pts) + 0.02)
            sc.render.use_border = True; sc.render.use_crop_to_border = False
            sc.render.border_min_x, sc.render.border_min_y, sc.render.border_max_x, sc.render.border_max_y = x0, y0, x1, y1
            sc.render.film_transparent = False
            print("BORDER_USED %.4f,%.4f,%.4f,%.4f" % (x0, y0, x1, y1))
    t0 = time.time()
    bpy.ops.render.render(write_still=False)
    print("RENDER_SECONDS %.1f" % (time.time() - t0))
    sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "16"
    bpy.data.images["Render Result"].save_render(os.path.join(OUT, name + ".png"), scene=sc)
    print("saved", name)


def look(rig, at):
    """Turn neck and head together toward a point (shared turn reads natural)."""
    t = link(bpy.data.objects.new(rig.name + "_look", None)); t.location = at
    fwd = (rig.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()
    for bn, amt in (("spine_03", 0.15), ("neck_01", 0.45), ("head", 0.7)):
        pb = rig.pose.bones[bn]
        m = (rig.matrix_world @ pb.matrix).to_3x3()
        best = max((("TRACK_X", m.col[0]), ("TRACK_NEGATIVE_X", -m.col[0]), ("TRACK_Z", m.col[2]),
                    ("TRACK_NEGATIVE_Z", -m.col[2])), key=lambda q: q[1].normalized().dot(fwd))[0]
        c = pb.constraints.new("DAMPED_TRACK"); c.target = t; c.track_axis = best; c.influence = amt
    bpy.context.view_layer.update()


def sim_scarf(ob, rig, frames=40):
    """Let the hanging ends of the scarf fall as cloth onto the body (the wrap round the neck stays pinned)."""
    import garment
    bd = [o for o in rig.children_recursive if o.name.endswith(".body")][0]
    garment.full_body_collider(bd)
    for o in rig.children_recursive:
        if o.type == "MESH" and any(k in o.name for k in ("sweater", "pants")):
            c = o.modifiers.new("collide", "COLLISION"); o.collision.thickness_outer = 0.003
    nc = bw(rig, "neck_01")
    vg = ob.vertex_groups.new(name="pin")
    vg.add([v.index for v in ob.data.vertices if (ob.matrix_world @ v.co).z > nc.z - 0.14], 1.0, "REPLACE")
    cl = ob.modifiers.new("cloth", "CLOTH"); st = cl.settings
    st.quality = 10; st.mass = 0.012; st.air_damping = 1.5
    st.tension_stiffness = 25; st.compression_stiffness = 25; st.shear_stiffness = 40; st.bending_stiffness = 3.5   # soft knit that still keeps full width
    st.vertex_group_mass = "pin"; st.pin_stiffness = 1.0
    cs = cl.collision_settings; cs.distance_min = 0.004; cs.use_self_collision = True; cs.self_distance_min = 0.003
    cl.point_cache.frame_start = 1; cl.point_cache.frame_end = frames
    mods = list(ob.modifiers)
    while ob.modifiers[0].name != "cloth":
        ob.modifiers.move(len(ob.modifiers) - 1, 0) if False else None
        break
    ob.modifiers.move(list(ob.modifiers).index(cl), 0)
    for f in range(1, frames + 1):
        sc.frame_set(f)


def zmin(ob):
    dg = bpy.context.evaluated_depsgraph_get(); e = ob.evaluated_get(dg)
    return min((e.matrix_world @ v.co).z for v in e.data.vertices)


# ---------------- the train scarf, as real cloth, for the dream stills (same design as in the carriage) ----------------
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


def scarf_cloth(rig, frames=int(os.environ.get("SCF", "40")), lens=(0.46, 0.40), lean=0.3, col=(0.5, 0.028, 0.032)):
    """One long knitted band, wrapped once round the neck (pinned, bunched), both ends hang as simulated cloth
    onto the body and clothes. Same geometry as the train scene so the scarf is the same object in every scene."""
    import garment
    M_RED = knit_wool("scarf_red_wool_d", col)
    neck = bw(rig, "neck_01"); neck_t = bw(rig, "neck_01", tail=True); nc = neck.lerp(neck_t, 0.12)
    R3 = rig.matrix_world.to_3x3(); fwd = (R3 @ Vector((0, -1, 0))).normalized(); side = (R3 @ Vector((1, 0, 0))).normalized(); up = Vector((0, 0, 1))
    W_HANG, W_LOOP, NX = 0.17, 0.105, 14
    rows = []   # (centre, width_dir, half_width, pinned)
    def hang(top, length, n, rev):
        pts = [(top + fwd * (0.02 + v * lean) + up * (-v * 0.95), side, W_HANG / 2, False) for v in [length * k / n for k in range(n + 1)]]
        return pts[::-1] if rev else pts
    topA = nc + fwd * 0.13 + side * -0.045 + up * -0.07
    topB = nc + fwd * 0.115 + side * 0.075 + up * -0.075
    rows += hang(topA, lens[0], 40, True)
    NL = 80
    for k in range(1, NL):
        # ONE loose wrap lying on the collarbones (not up the neck): the band rolls and twists as it goes round,
        # so it reads as soft bulky knit with folds, and both ends come out in front
        t = k / NL; ang = math.pi / 2 - 0.35 + t * (2 * math.pi + 0.7)
        rad = side * math.cos(ang) + fwd * math.sin(ang)
        r = 0.092 + 0.012 * max(0, math.sin(ang)) + 0.006 * math.sin(ang * 3 + 1.3)
        c = nc + rad * r + up * (-0.045 - 0.02 * max(0, math.sin(ang)) + 0.008 * math.cos(ang * 2))
        blend = min(1.0, min(t, 1 - t) * 8)
        tw = math.radians(22 * math.sin(t * 2 * math.pi * 2.5) + 18)      # roll of the band (folds)
        across = (up * math.cos(tw) - rad * math.sin(tw)).normalized()
        wd = (side * (1 - blend) + across * blend).normalized()
        rows.append((c, wd, W_HANG / 2 * (1 - blend) + W_LOOP / 2 * blend, 0.1 < t < 0.9))
    rows += hang(topB, lens[1], 36, False)
    bm = bmesh.new(); lay = bm.loops.layers.uv.new("UVMap"); grid = []; acc = 0.0; prev = None; pins = []
    for j, (c, wd, hw, pin) in enumerate(rows):
        if prev is not None: acc += (c - prev).length
        prev = c
        rowv = []
        for i in range(NX + 1):
            u = (i / NX - 0.5) * 2 * hw
            v = bm.verts.new(c + wd * u); rowv.append((v, (i / NX * W_HANG, acc)))
            if pin: pins.append(v)
        grid.append(rowv)
    for j in range(len(grid) - 1):
        for i in range(NX):
            q = (grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i])
            f = bm.faces.new([x[0] for x in q])
            for lp, x in zip(f.loops, q): lp[lay].uv = x[1]
    # fringe tassels at both ends
    for rowv, sgn in ((grid[0], -1), (grid[-1], 1)):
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
    sc_ob = mesh_ob("scarf_long", bm, M_RED, smooth=True)
    vg = sc_ob.vertex_groups.new(name="pin"); vg.add(pin_idx, 1.0, "REPLACE")
    bd = [o for o in rig.children_recursive if o.name.endswith(".body")][0]
    garment.full_body_collider(bd)
    for o in rig.children_recursive:
        if o.type == "MESH" and any(k in o.name for k in ("sweater", "pants")) and not any(m.type == "COLLISION" for m in o.modifiers):
            o.modifiers.new("collide", "COLLISION"); o.collision.thickness_outer = 0.006; o.collision.cloth_friction = 8
    cl = sc_ob.modifiers.new("cloth", "CLOTH"); st = cl.settings
    st.quality = 12; st.mass = 0.012; st.air_damping = 1.5
    st.tension_stiffness = 25; st.compression_stiffness = 25; st.shear_stiffness = 40; st.bending_stiffness = 3.5   # soft knit that still keeps full width
    st.vertex_group_mass = "pin"; st.pin_stiffness = 1.0
    cs = cl.collision_settings; cs.distance_min = 0.004; cs.use_self_collision = True; cs.self_distance_min = 0.003
    cl.point_cache.frame_start = 1; cl.point_cache.frame_end = frames
    so = sc_ob.modifiers.new("thick", "SOLIDIFY"); so.thickness = 0.008; so.offset = 0
    bunch = sc_ob.modifiers.new("bunch", "DISPLACE"); bunch.texture = bpy.data.textures.new("bunch", "CLOUDS"); bunch.texture.noise_scale = 0.022
    bunch.strength = 0.011; bunch.vertex_group = "pin"
    sub = sc_ob.modifiers.new("sub", "SUBSURF"); sub.levels = 1; sub.render_levels = 2
    for f in range(1, frames + 1):
        sc.frame_set(f)
    print("SCARF_CLOTH_DONE", frames)
    return sc_ob


def park_bench(length=1.6, seat_h=0.45, name="park_bench"):
    """Classic city park bench (refs: cast-iron frame benches in city parks): two dark cast-iron side frames with a
    curved arm, 5 wooden seat slats with gaps, 3 back slats reclined 15 deg, worn varnish. Faces -Y, back at +Y,
    centred on the origin. (The Poly Haven 'painted_wooden_bench' read as a church pew: 6, 10.)"""
    import random as _r
    root = link(bpy.data.objects.new(name, None))
    wood = pbr("bench_slat", "fine_grained_wood", size=1.0, bump=0.4, tint=(0.9, 0.75, 0.6)) if os.environ.get("BENCHWOOD", "pbr") == "pbr" else flat("bench_slat", (0.32, 0.18, 0.09), rough=0.6)
    iron = flat("bench_iron", (0.025, 0.035, 0.03), rough=0.45, bump=0.3, bscale=60)
    parts = []
    D = 0.42; sl = 0.07; gap = 0.012
    for i in range(5):   # seat slats, front to back
        y0 = -D / 2 + i * (sl + gap)
        b = box(name + "_seat%d" % i, -length / 2, length / 2, y0, y0 + sl, seat_h - 0.03, seat_h, wood, bev=0.006)
        b.rotation_euler.x = math.radians(_r.uniform(-0.4, 0.4)); parts.append(b)
    for i in range(3):   # back slats, reclined
        z0 = seat_h + 0.07 + i * (0.09 + 0.015)
        b = box(name + "_back%d" % i, -length / 2, length / 2, -0.015, 0.015, 0.0, 0.09, wood, bev=0.006)
        b.location = (0, D / 2 + 0.02 + (z0 - seat_h) * math.tan(math.radians(15)), z0)
        b.rotation_euler.x = math.radians(-15); parts.append(b)
    for sx in (-1, 1):   # cast-iron side frames: front leg, rear leg rising into the back post, arm rest
        x = sx * (length / 2 - 0.12)
        parts.append(box(name + "_legf%d" % sx, x - 0.025, x + 0.025, -D / 2 + 0.01, -D / 2 + 0.05, 0.0, seat_h - 0.03, iron, bev=0.008))
        r = box(name + "_legb%d" % sx, x - 0.025, x + 0.025, -0.02, 0.02, 0.0, seat_h + 0.42, iron, bev=0.008)
        r.location = (0, D / 2 - 0.02, 0); r.rotation_euler.x = math.radians(-12); parts.append(r)
        parts.append(box(name + "_rail%d" % sx, x - 0.02, x + 0.02, -D / 2, D / 2, seat_h - 0.07, seat_h - 0.03, iron, bev=0.006))
        parts.append(box(name + "_arm%d" % sx, x - 0.03, x + 0.03, -D / 2 - 0.03, D / 2 - 0.05, seat_h + 0.2, seat_h + 0.235, iron, bev=0.01))
        parts.append(box(name + "_armpost%d" % sx, x - 0.02, x + 0.02, -D / 2 + 0.01, -D / 2 + 0.05, seat_h, seat_h + 0.21, iron, bev=0.008))
    for p in parts: p.parent = root
    return root
