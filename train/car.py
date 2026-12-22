"""Night commuter car built from references (see films/train-dream/references.md).
R1 empty car (ad frames in the ceiling cove, white bench-end screens, luggage rack, ceiling grille, glossy speckled floor),
R2 doors (two sliding leaves, tall rounded windows, black centre seal, orange edge strips, stickers, LCD above),
R3 triangular strap handles."""
import math, bpy, bmesh
from mathutils import Vector
from lib import box, cyl, tube, flat, new_mat, set_in, mesh_ob, link, glass, sphere, img, bump_noise, noise_rough

P = "/home/claude/train/posters/"


# ---------------------------------------------------------------- materials
def coord(nt, kind="Object", scale=(1, 1, 1)):
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs[kind], mp.inputs[0])
    return mp.outputs[0]


def image_mat(name, path, rough=0.5, kind="UV", scale=(1, 1, 1), box_proj=False, emit=0.0, spec=0.4,
              bump=0.0, bscale=300, alpha=False, coat=0.0):
    m, nt, b = new_mat(name)
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img(path, True)
    if box_proj:
        t.projection = "BOX"; t.projection_blend = 0.2
    nt.links.new(coord(nt, kind, scale), t.inputs[0])
    nt.links.new(t.outputs[0], b.inputs["Base Color"])
    noise_rough(nt, b, rough, 0.08)
    set_in(b, "Specular IOR Level", spec)
    set_in(b, "Coat Weight", coat)
    if emit:
        set_in(b, "Emission Color", (1, 1, 1, 1))
        nt.links.new(t.outputs[0], b.inputs["Emission Color"]); set_in(b, "Emission Strength", emit)
    if alpha:
        nt.links.new(t.outputs[1], b.inputs["Alpha"])
    if bump:
        bump_noise(nt, b, bscale, bump)
    return m


def brushed_steel(name="brushed_steel", col=(0.6, 0.61, 0.62)):
    """Steel with fine vertical brushing (noise stretched along z)."""
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Metallic"].default_value = 1.0
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60; nz.inputs["Detail"].default_value = 10
    nt.links.new(coord(nt, "Object", (40, 40, 0.6)), nz.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[3].default_value = 0.22; mr.inputs[4].default_value = 0.42
    nt.links.new(nz.outputs[0], mr.inputs[0]); nt.links.new(mr.outputs[0], b.inputs["Roughness"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.05; bp.inputs["Distance"].default_value = 0.0005
    nt.links.new(nz.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m


def grime(nt, b, base_col, dark=0.75, scale=3.0):
    """Darken the base colour in soft patches (handling, dust) so nothing looks factory new."""
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = 6
    nt.links.new(coord(nt), nz.inputs[0])
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position = 0.45; cr.color_ramp.elements[1].position = 0.8
    cr.color_ramp.elements[0].color = (*[c * dark for c in base_col], 1); cr.color_ramp.elements[1].color = (*base_col, 1)
    nt.links.new(nz.outputs[0], cr.inputs[0])
    nt.links.new(cr.outputs[0], b.inputs["Base Color"])


def laminate(name, col, rough=0.55):
    m, nt, b = new_mat(name)
    grime(nt, b, col, dark=0.88, scale=2.5)
    noise_rough(nt, b, rough, 0.12, scale=4)
    bump_noise(nt, b, 900, 0.03)
    return m


# ---------------------------------------------------------------- geometry helpers
def quad(name, corners, mat, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
    bm = bmesh.new()
    vs = [bm.verts.new(c) for c in corners]
    f = bm.faces.new(vs)
    lay = bm.loops.layers.uv.new("UVMap")
    for lp, t in zip(f.loops, uv):
        lp[lay].uv = t
    return mesh_ob(name, bm, mat)


def rrect_pts(cx, cz, w, h, r, n=6):
    """Rounded rectangle outline in (u, v) around (cx, cz)."""
    pts = []
    for qx, qz, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        ox, oz = cx + qx * (w / 2 - r), cz + qz * (h / 2 - r)
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((ox + r * math.cos(a), oz + r * math.sin(a)))
    return pts


def rrect_face(name, x_of_u, y, cx, cz, w, h, r, mat, normal_sign):
    """Flat rounded-rectangle face lying in a plane of constant y (u = x)."""
    bm = bmesh.new()
    vs = [bm.verts.new((x_of_u(u), y, v)) for u, v in rrect_pts(cx, cz, w, h, r)]
    if normal_sign < 0:
        vs = vs[::-1]
    bm.faces.new(vs)
    return mesh_ob(name, bm, mat)


def rrect_tube(name, y, cx, cz, w, h, r, rad, mat):
    pts = [(u, y, v) for u, v in rrect_pts(cx, cz, w, h, r)]
    return tube(name, pts, rad, mat, res=4, closed=True)


def extrude_profile(name, prof_yz, x0, x1, mat, bev=0.006):
    """Panel: a closed (y, z) outline extruded along x from x0 to x1."""
    bm = bmesh.new()
    a = [bm.verts.new((x0, y, z)) for y, z in prof_yz]
    b_ = [bm.verts.new((x1, y, z)) for y, z in prof_yz]
    n = len(prof_yz)
    bm.faces.new(a[::-1]); bm.faces.new(b_)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((a[i], a[j], b_[j], b_[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = mesh_ob(name, bm, mat, smooth=False)
    if bev:
        md = ob.modifiers.new("bev", "BEVEL"); md.width = bev; md.segments = 3; md.limit_method = "ANGLE"
        md.angle_limit = math.radians(50)
        ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    return ob


# ---------------------------------------------------------------- the car
def build(L, W, HGT, M_GLASS, M_DARK, M_TUBE, emis):
    YW = W / 2
    DOORS = (-3.95, 3.95)       # door centres (both sides), 1.3 m opening
    DW = 1.3
    BENCH = [(-3.2, 3.2), (4.68, L / 2 - 0.08), (-L / 2 + 0.08, -4.68)]   # bench spans between doors

    M_FLOOR = image_mat("floor_vinyl", P + "floor.png", rough=0.42, kind="Object", scale=(0.45, 0.45, 0.45), coat=0.1)
    # aisle a touch more worn: lighter, rougher in the middle
    M_WALL = laminate("wall_laminate", (0.56, 0.57, 0.55))
    M_WALLUP = laminate("wall_upper", (0.66, 0.66, 0.64))
    M_CEIL = laminate("ceiling", (0.74, 0.74, 0.72), rough=0.7)
    M_FRP = laminate("frp_white", (0.78, 0.78, 0.76), rough=0.35)
    M_STEEL = brushed_steel("steel_pole", (0.66, 0.67, 0.68))
    M_DOOR = brushed_steel("door_steel", (0.55, 0.56, 0.57))
    # door steel: fine random scratches + handling grime so it is not mirror-smooth
    _nt = M_DOOR.node_tree; _b = [n for n in _nt.nodes if n.type == "BSDF_PRINCIPLED"][0]
    _vo = _nt.nodes.new("ShaderNodeTexVoronoi"); _vo.feature = "DISTANCE_TO_EDGE"; _vo.inputs["Scale"].default_value = 90
    _nt.links.new(coord(_nt, "Object", (1, 1, 1)), _vo.inputs[0])
    _bp = _nt.nodes.new("ShaderNodeBump"); _bp.inputs["Strength"].default_value = 0.08; _bp.inputs["Distance"].default_value = 0.0003; _bp.invert = True
    _nt.links.new(_vo.outputs[0], _bp.inputs["Height"]); _nt.links.new(_b.inputs["Normal"].links[0].from_socket, _bp.inputs["Normal"]); _nt.links.new(_bp.outputs[0], _b.inputs["Normal"])
    grime(_nt, _b, (0.55, 0.56, 0.57), dark=0.72, scale=4.0)
    M_ALU = flat("alu_frame", (0.62, 0.62, 0.63), rough=0.3, metal=1.0)
    M_RUB = flat("rubber_black", (0.018, 0.018, 0.02), rough=0.75, bump=0.1, bscale=2000)
    M_ORANGE = flat("door_edge_orange", (0.75, 0.28, 0.04), rough=0.55)
    M_YEL = flat("yellow_edge", (0.7, 0.52, 0.05), rough=0.6, bump=0.1, bscale=300)
    M_PLATE = flat("door_plate", (0.32, 0.33, 0.34), rough=0.5, metal=0.6, bump=0.4, bscale=90)
    M_DWIN = flat("door_window_dark", (0.008, 0.009, 0.011), rough=0.04, spec=0.6)
    M_STRAP = flat("strap_band", (0.22, 0.22, 0.24), rough=0.7, bump=0.2, bscale=1500)
    M_HANDLE = flat("strap_handle", (0.62, 0.6, 0.55), rough=0.35, spec=0.5)
    M_SEAT = image_mat("moquette", P + "moquette.png", rough=0.95, kind="Object", scale=(2.2, 2.2, 2.2), box_proj=True,
                       spec=0.2, bump=0.25, bscale=1800)
    set_in(M_SEAT.node_tree.nodes["Principled BSDF"], "Sheen Weight", 0.12); set_in(M_SEAT.node_tree.nodes["Principled BSDF"], "Sheen Tint", (0.3, 0.4, 0.6, 1))

    # ---- floor: vinyl + grey ridged plates at the doors + yellow threshold strips
    box("floor", -L / 2, L / 2, -YW, YW, -0.05, 0.0, M_FLOOR)
    for dx in DOORS:
        box("doorplate%.0f" % dx, dx - DW / 2, dx + DW / 2, -YW + 0.02, YW - 0.02, 0.0, 0.003, M_PLATE)
        for s in (-1, 1):
            box("threshold%d_%.0f" % (s, dx), dx - DW / 2, dx + DW / 2, s * YW - s * 0.08 - 0.04, s * YW - s * 0.08 + 0.04, 0.0, 0.006, M_YEL)
    # ---- ceiling: panels with seams, centre ventilation grille, light covers
    box("ceiling", -L / 2, L / 2, -YW, YW, HGT, HGT + 0.05, M_CEIL)
    for i in range(12):
        sx = -L / 2 + 0.9 * i + 0.45
        box("ceilseam%d" % i, sx, sx + 0.008, -0.9, 0.9, HGT - 0.002, HGT, M_DARK)
    box("grille", -L / 2 + 0.3, L / 2 - 0.3, -0.16, 0.16, HGT - 0.025, HGT, M_ALU)
    for i in range(int((L - 0.6) / 0.035)):
        gx = -L / 2 + 0.3 + i * 0.035
        box("slot%d" % i, gx, gx + 0.018, -0.15, 0.15, HGT - 0.0265, HGT - 0.025, M_DARK)
    for s in (-1, 1):
        ly = s * (YW - 0.62)
        box("tube%d" % s, -L / 2 + 0.3, L / 2 - 0.3, ly - 0.07, ly + 0.07, HGT - 0.06, HGT - 0.02, M_TUBE)
        for e in (-1, 1):   # aluminium lips of the light cover
            box("lip%d_%d" % (s, e), -L / 2 + 0.3, L / 2 - 0.3, ly + e * 0.08 - 0.01, ly + e * 0.08 + 0.01, HGT - 0.065, HGT, M_ALU)
        for i in range(10):  # cover joints every 1.05 m
            jx = -L / 2 + 0.3 + i * 1.05
            box("tjoint%d_%d" % (s, i), jx, jx + 0.015, ly - 0.08, ly + 0.08, HGT - 0.064, HGT - 0.02, M_ALU)

    def solid_span(x0, x1, s):
        """Wall between doors: lower panel, windows with rubber gaskets, upper panel, seams."""
        y = s * YW
        box("wall_low%d_%.1f" % (s, x0), x0, x1, y - 0.02 * s - 0.02, y + 0.02, 0.0, 0.98, M_WALL)
        box("wall_up%d_%.1f" % (s, x0), x0, x1, y - 0.02, y + 0.02, 1.72, HGT, M_WALLUP)
        box("sill%d_%.1f" % (s, x0), x0, x1, y - s * 0.07 - 0.02, y + 0.02, 0.95, 0.99, M_ALU, bev=0.006)
        n = max(1, round((x1 - x0) / 1.6))
        wl = (x1 - x0) / n
        for k in range(n):
            a, b_ = x0 + k * wl, x0 + (k + 1) * wl
            box("pillar%d_%.1f_%d" % (s, x0, k), a, a + 0.12, y - 0.03, y + 0.03, 0.98, 1.72, M_WALL)
            g0, g1 = a + 0.14, b_ - 0.02
            box("glass%d_%.1f_%d" % (s, x0, k), g0, g1, y - 0.004, y + 0.004, 0.99, 1.71, M_GLASS)
            cx = (g0 + g1) / 2
            rrect_tube("gasket%d_%.1f_%d" % (s, x0, k), y - s * 0.012, cx, 1.35, g1 - g0, 0.72, 0.06, 0.011, M_RUB)
            box("transom%d_%.1f_%d" % (s, x0, k), g0, g1, y - s * 0.02 - 0.01, y + 0.01, 1.47, 1.49, M_ALU)
        box("pillar%d_%.1f_end" % (s, x0), x1 - 0.02, x1, y - 0.03, y + 0.03, 0.98, 1.72, M_WALL)
        for k in range(int((x1 - x0) / 0.8)):   # laminate panel seams on the lower wall
            sx = x0 + 0.4 + k * 0.8
            box("seam%d_%.1f_%d" % (s, x0, k), sx, sx + 0.004, y - s * 0.041 - 0.001, y - s * 0.041 + 0.001, 0.08, 0.95, M_DARK)

    def door(dx, s):
        y = s * YW
        x0, x1 = dx - DW / 2, dx + DW / 2
        box("dheader%d_%.0f" % (s, dx), x0 - 0.06, x1 + 0.06, y - 0.03, y + 0.03, 1.92, HGT, M_WALLUP)
        for e, xe in ((-1, x0), (1, x1)):
            box("dpost%d_%.0f_%d" % (s, dx, e), xe - (0.06 if e < 0 else 0), xe + (0.06 if e > 0 else 0), y - s * 0.06 - 0.03, y + 0.03, 0, 1.92, M_DOOR)
            box("dedge%d_%.0f_%d" % (s, dx, e), xe - 0.008, xe + 0.008, y - s * 0.062 - 0.004, y - s * 0.062 + 0.004, 0.05, 1.88, M_ORANGE)
        for leaf, (a, b_) in enumerate(((x0, dx), (dx, x1))):
            yy = y - s * 0.035
            box("dleaf%d_%.0f_%d" % (s, dx, leaf), a, b_, yy - 0.015, yy + 0.015, 0.0, 1.9, M_DOOR, bev=0.004)
            cx = (a + b_) / 2
            ff = yy - s * 0.0155
            rrect_face("dwin%d_%.0f_%d" % (s, dx, leaf), lambda u: u, ff, cx, 1.28, 0.42, 0.95, 0.12, M_DWIN, -s)
            rrect_tube("dgask%d_%.0f_%d" % (s, dx, leaf), ff - s * 0.002, cx, 1.28, 0.42, 0.95, 0.12, 0.012, M_RUB)
            # stickers: caution hand low on the window, small logo
            st = image_mat("st_caution_m", P + "st_caution.png", rough=0.4, alpha=True) if "st_caution_m" not in bpy.data.materials else bpy.data.materials["st_caution_m"]
            sx = cx + (0.1 if leaf else -0.1)
            quad("sticker%d_%.0f_%d" % (s, dx, leaf), [(sx - 0.05, ff - s * 0.003, 0.88), (sx + 0.05, ff - s * 0.003, 0.88),
                                                   (sx + 0.05, ff - s * 0.003, 0.98), (sx - 0.05, ff - s * 0.003, 0.98)] if s > 0 else
                 [(sx + 0.05, ff - s * 0.003, 0.88), (sx - 0.05, ff - s * 0.003, 0.88), (sx - 0.05, ff - s * 0.003, 0.98), (sx + 0.05, ff - s * 0.003, 0.98)], st)
        for leaf, (a, b_) in enumerate(((x0, dx), (dx, x1))):
            yy2 = y - s * 0.035 - s * 0.0158
            box("dkick%d_%.0f_%d" % (s, dx, leaf), a + 0.02, b_ - 0.02, min(yy2, yy2 - s * 0.003), max(yy2, yy2 - s * 0.003), 0.03, 0.26, M_PLATE, bev=0.002)
            box("dline%d_%.0f_%d" % (s, dx, leaf), a + 0.02, b_ - 0.02, min(yy2, yy2 - s * 0.002), max(yy2, yy2 - s * 0.002), 0.30, 0.305, M_RUB)
        box("dseal%d_%.0f" % (s, dx), dx - 0.012, dx + 0.012, y - s * 0.052 - 0.006, y - s * 0.052 + 0.006, 0.02, 1.9, M_RUB, bev=0.004)
        # LCD above the door + its housing
        lcd = image_mat("lcd_m", P + "lcd.jpg", rough=0.2, emit=1.2) if "lcd_m" not in bpy.data.materials else bpy.data.materials["lcd_m"]
        hy = y - s * 0.07
        box("lcdbox%d_%.0f" % (s, dx), dx - 0.34, dx + 0.34, hy - 0.04, hy + 0.04, 1.96, 2.14, M_DARK, bev=0.008)
        fy = hy - s * 0.0405
        c = [(dx - 0.3, fy, 1.98), (dx + 0.3, fy, 1.98), (dx + 0.3, fy, 2.12), (dx - 0.3, fy, 2.12)]
        if s < 0:
            c = [(dx + 0.3, fy, 1.98), (dx - 0.3, fy, 1.98), (dx - 0.3, fy, 2.12), (dx + 0.3, fy, 2.12)]
        quad("lcd%d_%.0f" % (s, dx), c, lcd)

    for s in (-1, 1):
        edges = [-L / 2] + sum([[d - DW / 2 - 0.06, d + DW / 2 + 0.06] for d in DOORS], []) + [L / 2]
        for i in range(0, len(edges), 2):
            solid_span(edges[i], edges[i + 1], s)
        for dx in DOORS:
            door(dx, s)

    # ---- benches: cushion with seat seams, backrest, skirt, white curved end screens with poles
    for s in (-1, 1):
        y = s * YW
        for bi, (b0, b1) in enumerate(BENCH):
            sy0, sy1 = y - s * 0.50, y - s * 0.04
            box("seatbase%d_%d" % (s, bi), b0, b1, min(sy0, sy1), max(sy0, sy1), 0.38, 0.41, M_DARK)
            npl = max(1, round((b1 - b0) / 0.46))
            for k in range(npl):   # one padded cushion per seat place: rounded, slightly domed, small gaps
                c0, c1 = b0 + k * (b1 - b0) / npl + 0.006, b0 + (k + 1) * (b1 - b0) / npl - 0.006
                cu = box("seat%d_%d_%d" % (s, bi, k), c0, c1, min(sy0, sy1), max(sy0, sy1), 0.40, 0.47, M_SEAT, bev=0.035, seg=5)
                dm = cu.modifiers.new("dome", "CAST"); dm.cast_type = "SPHERE"; dm.factor = 0.06; dm.use_z = True; dm.use_x = False; dm.use_y = False
            box("skirt%d_%d" % (s, bi), b0 + 0.02, b1 - 0.02, min(sy0 + s * 0.04, sy0 + s * 0.08), max(sy0 + s * 0.04, sy0 + s * 0.08), 0.06, 0.40, M_WALL, bev=0.01)
            box("back%d_%d" % (s, bi), b0, b1, min(y - s * 0.15, y - s * 0.05), max(y - s * 0.15, y - s * 0.05), 0.47, 0.95, M_SEAT, bev=0.035, seg=4)
            n = max(1, round((b1 - b0) / 0.46))
            for k in range(1, n):   # seat seams: shallow dark grooves between seat places
                sx = b0 + k * (b1 - b0) / n
                pass
            # end screens: rounded FRP panel at each bench end that faces a door
            for xe, side in ((b0, -1), (b1, 1)):
                if abs(abs(xe) - L / 2) < 0.2:
                    continue
                prof = []
                for t in range(13):   # outline: wall -> top curve -> front edge down to seat
                    a = math.radians(90 * t / 12)
                    prof.append((y - s * (0.06 + 0.5 * math.sin(a)), 1.08 + 0.18 * math.cos(a) - 0.0 * t))
                prof += [(y - s * 0.6, 0.46), (y - s * 0.06, 0.30)]
                extrude_profile("screen%d_%d_%d" % (s, bi, side), prof, xe + side * 0.0, xe + side * 0.035, M_FRP)
                # grab pole: up the screen edge, bending into the ceiling
                px = xe + side * 0.06
                tube("spole%d_%d_%d" % (s, bi, side), [(px, y - s * 0.6, 0.5), (px, y - s * 0.6, 1.25), (px, y - s * 0.62, 1.6),
                                                       (px, y - s * 0.56, 1.92), (px, y - s * 0.5, HGT)], 0.0175, M_STEEL, res=8, fillet=0.15)
        # middle pole of the long bench
        cyl("mpole%d" % s, 0.0175, HGT - 0.46, loc=(0.0, y - s * 0.56, 0.46 + (HGT - 0.46) / 2), mat=M_STEEL, n=20)
        # longitudinal grab rail over the bench edge, held by brackets
        cyl("rail%d" % s, 0.016, L - 0.3, loc=(0, y - s * 0.56, 1.92), mat=M_STEEL, n=16, rot=(0, math.radians(90), 0))
        for i in range(8):
            bx = -L / 2 + 0.5 + i * 1.43
            tube("rbr%d_%d" % (s, i), [(bx, y - s * 0.56, 1.92), (bx, y - s * 0.56, HGT - 0.06), (bx, y - s * 0.3, HGT)], 0.009, M_STEEL, res=6, fillet=0.08)
        # luggage rack above the windows: brackets + rods
        for i in range(9):
            bx = -L / 2 + 0.4 + i * 1.28
            if any(abs(bx - d) < 0.75 for d in DOORS):
                continue
            tube("rkb%d_%d" % (s, i), [(bx, y - s * 0.02, 1.86), (bx, y - s * 0.32, 1.80), (bx, y - s * 0.32, 1.76)], 0.007, M_STEEL, res=6, fillet=0.03)
        for spn in ((-3.2, 3.2), (4.65, L / 2 - 0.1), (-L / 2 + 0.1, -4.65)):
            for r in range(6):
                ry = y - s * (0.07 + r * 0.05)
                cyl("rkr%d_%.0f_%d" % (s, spn[0], r), 0.005, spn[1] - spn[0], loc=((spn[0] + spn[1]) / 2, ry, 1.80 + 0.0 * r),
                    mat=M_STEEL, n=8, rot=(0, math.radians(90), 0))
        # straps with triangular handles, on the rail
        for i in range(int((L - 0.8) / 0.33)):
            sx = -L / 2 + 0.4 + i * 0.33
            ry = y - s * 0.56
            box("strap%d_%d" % (s, i), sx - 0.012, sx + 0.012, ry - 0.003, ry + 0.003, 1.72, 1.91, M_STRAP)
            tri = [(sx, ry, 1.725), (sx + 0.055, ry, 1.615), (sx - 0.055, ry, 1.615)]
            tube("handle%d_%d" % (s, i), tri, 0.011, M_HANDLE, res=5, closed=True, fillet=0.025)

    # ---- plain angled cove panels above the luggage racks (signs removed)
    for s in (-1, 1):
        y = s * YW; tilt = math.radians(32)
        yb, zb = y - s * 0.03, 1.93
        yt, zt = yb - s * 0.4 * math.sin(tilt), zb + 0.4 * math.cos(tilt)
        bm = bmesh.new()
        vs = [bm.verts.new(p) for p in ((-L / 2, yb, zb), (L / 2, yb, zb), (L / 2, yt, zt), (-L / 2, yt, zt))]
        bm.faces.new(vs); mesh_ob("cove%d" % s, bm, M_WALLUP)
        for i in range(12):
            jx = -L / 2 + 0.45 + i * 0.92
            tube("covejoint%d_%d" % (s, i), [(jx, yb - s * 0.002, zb), (jx, yt - s * 0.002, zt)], 0.003, M_DARK, res=3)
    # ---- door zone detail: vertical grab bars by each door, open buttons, emergency handle, rubber step edge
    M_BTN = flat("btn_green", (0.1, 0.55, 0.25), rough=0.3); M_EM = flat("em_red", (0.6, 0.04, 0.03), rough=0.35)
    for s in (-1, 1):
        y = s * YW
        for dx in DOORS:
            for e in (-1, 1):
                gx = dx + e * (DW / 2 + 0.16)
                tube("dbar%d_%.0f_%d" % (s, dx, e), [(gx, y - s * 0.02, 0.85), (gx, y - s * 0.09, 0.88), (gx, y - s * 0.09, 1.72), (gx, y - s * 0.02, 1.75)], 0.014, M_STEEL, res=6, fillet=0.04)
                bx = dx + e * (DW / 2 + 0.1)
                box("dbtnplate%d_%.0f_%d" % (s, dx, e), bx - 0.035, bx + 0.035, y - s * 0.045 - 0.006, y - s * 0.045 + 0.006, 1.18, 1.30, M_ALU, bev=0.004)
                cyl("dbtn%d_%.0f_%d" % (s, dx, e), 0.018, 0.012, loc=(bx, y - s * 0.053, 1.24), mat=M_BTN, n=20, rot=(math.radians(90), 0, 0))
            box("demcover%d_%.0f" % (s, dx), dx + DW / 2 + 0.07, dx + DW / 2 + 0.2, y - s * 0.05 - 0.02, y - s * 0.05 + 0.02, 2.0, 2.12, M_EM, bev=0.006)
            box("dstep%d_%.0f" % (s, dx), dx - DW / 2, dx + DW / 2, y - s * 0.09 - 0.02, y - s * 0.09 + 0.02, 0.0, 0.012, M_RUB)
            box("dtrack%d_%.0f" % (s, dx), dx - DW / 2 - 0.06, dx + DW / 2 + 0.06, y - s * 0.035 - 0.02, y - s * 0.035 + 0.02, 1.9, 1.93, M_ALU)
    # ---- end walls: gangway doors with tall rounded windows, line map above, extinguisher, intercom
    for e in (-1, 1):
        ex = e * L / 2
        box("endwall%d" % e, min(ex, ex + e * 0.05), max(ex, ex + e * 0.05), -YW, YW, 0, HGT, M_WALL)
        fx = ex - e * 0.02
        box("enddoor%d" % e, min(fx, ex), max(fx, ex), -0.42, 0.42, 0, 1.95, M_DOOR, bev=0.004)
        for side in (-1, 1):
            box("endpost%d_%d" % (e, side), min(fx - e * 0.03, ex), max(fx - e * 0.03, ex), side * 0.42 - 0.04, side * 0.42 + 0.04, 0, 2.0, M_ALU)
        # window (faces the inside of the car: along y, at x = fx)
        bm = bmesh.new()
        vs = [bm.verts.new((fx - e * 0.001, u, v)) for u, v in rrect_pts(0, 1.35, 0.42, 0.72, 0.1)]
        bm.faces.new(vs if e > 0 else vs[::-1])
        mesh_ob("enddoor_glass%d" % e, bm, M_GLASS if e > 0 else M_DWIN)
        tube("endgask%d" % e, [(fx - e * 0.004, u, v) for u, v in rrect_pts(0, 1.35, 0.42, 0.72, 0.1)], 0.012, M_RUB, res=4, closed=True)
        box("endhandle%d" % e, min(fx, fx - e * 0.04), max(fx, fx - e * 0.04), 0.30, 0.33, 0.9, 1.15, M_ALU, bev=0.005)
        mp = image_mat("map_m", P + "map_strip.jpg", rough=0.3) if "map_m" not in bpy.data.materials else bpy.data.materials["map_m"]
        mx = ex - e * 0.036
        c = [(mx, 0.75, 2.02), (mx, -0.75, 2.02), (mx, -0.75, 2.27), (mx, 0.75, 2.27)]
        if e < 0:
            c = [c[1], c[0], c[3], c[2]]
        quad("linemap%d" % e, c, mp)
        box("mapframe%d" % e, min(mx + e * 0.002, mx + e * 0.012), max(mx + e * 0.002, mx + e * 0.012), -0.78, 0.78, 2.0, 2.29, M_ALU)
        # fire extinguisher cabinet and intercom near the end door
        box("extcab%d" % e, min(ex - e * 0.11, ex), max(ex - e * 0.11, ex), 0.62, 0.92, 0.55, 1.05, flat("ext_red", (0.5, 0.04, 0.03), rough=0.4), bev=0.01)
        box("intercom%d" % e, min(ex - e * 0.04, ex), max(ex - e * 0.04, ex), -0.85, -0.65, 1.25, 1.5, M_ALU, bev=0.008)
        sphere("icbtn%d" % e, 0.02, (ex - e * 0.045, -0.75, 1.32), mat=flat("btn_red", (0.7, 0.05, 0.04), rough=0.3), scale=(0.5, 1, 1))
        # wall detail around the end door: panel seams, speaker grille, vent, info plates, grab bar, door frame rubber, number plate
        wx_ = ex - e * 0.012
        for zz in (0.5, 1.0, 1.6):
            box("endseam%d_%.1f" % (e, zz), min(wx_, wx_ - e * 0.002), max(wx_, wx_ - e * 0.002), -YW + 0.05, -0.5, zz, zz + 0.004, M_DARK)
            box("endseamR%d_%.1f" % (e, zz), min(wx_, wx_ - e * 0.002), max(wx_, wx_ - e * 0.002), 0.5, YW - 0.05, zz, zz + 0.004, M_DARK)
        box("speaker%d" % e, min(ex - e * 0.015, ex), max(ex - e * 0.015, ex), 0.55, 0.85, 1.95, 2.0, M_ALU, bev=0.003)
        for k in range(8):
            box("spk_slot%d_%d" % (e, k), min(ex - e * 0.017, ex - e * 0.015), max(ex - e * 0.017, ex - e * 0.015), 0.57 + k * 0.035, 0.585 + k * 0.035, 1.955, 1.995, M_DARK)
        box("endvent%d" % e, min(ex - e * 0.015, ex), max(ex - e * 0.015, ex), -0.95, -0.6, 0.08, 0.28, M_ALU, bev=0.004)
        for k in range(7):
            box("endvslot%d_%d" % (e, k), min(ex - e * 0.017, ex - e * 0.015), max(ex - e * 0.017, ex - e * 0.015), -0.93, -0.62, 0.1 + k * 0.025, 0.112 + k * 0.025, M_DARK)
        tube("endbar%d" % e, [(ex - e * 0.01, 0.5, 0.9), (ex - e * 0.07, 0.5, 0.93), (ex - e * 0.07, 0.5, 1.6), (ex - e * 0.01, 0.5, 1.63)], 0.014, M_STEEL, res=6, fillet=0.04)
        for side in (-1, 1):
            box("endrub%d_%d" % (e, side), min(fx - e * 0.004, fx - e * 0.012), max(fx - e * 0.004, fx - e * 0.012), side * 0.43 - 0.008, side * 0.43 + 0.008, 0.0, 1.96, M_RUB)
        box("endtop_rub%d" % e, min(fx - e * 0.004, fx - e * 0.012), max(fx - e * 0.004, fx - e * 0.012), -0.43, 0.43, 1.95, 1.965, M_RUB)
        box("carno%d" % e, min(ex - e * 0.012, ex), max(ex - e * 0.012, ex), -0.7, -0.52, 1.75, 1.84, flat("plate_white", (0.85, 0.85, 0.82), rough=0.4), bev=0.004)
        box("carno_txt%d" % e, min(ex - e * 0.0135, ex - e * 0.012), max(ex - e * 0.0135, ex - e * 0.012), -0.68, -0.54, 1.78, 1.81, M_DARK)
        box("exitsign%d" % e, min(ex - e * 0.06, ex - e * 0.05), max(ex - e * 0.06, ex - e * 0.05), -0.2, 0.2, 2.25, 2.30, emis("exit_green", (0.1, 0.9, 0.35), 3.0))
    # priority-seat stickers on the windows by the end benches
    pr = image_mat("st_priority_m", P + "st_priority.png", rough=0.4, alpha=True)
    for s in (-1, 1):
        yy = s * YW - s * 0.006
        for xc in (5.0, -5.0):
            c = [(xc - 0.05, yy, 1.55), (xc + 0.05, yy, 1.55), (xc + 0.05, yy, 1.65), (xc - 0.05, yy, 1.65)]
            if s < 0:
                c = [c[1], c[0], c[3], c[2]]
            quad("stprio%d_%.0f" % (s, xc), c, pr)
    sphere("cctv", 0.06, (2.0, 0.0, HGT - 0.03), mat=flat("cctv", (0.05, 0.05, 0.06), rough=0.3), scale=(1, 1, 0.6))
    return M_SEAT
