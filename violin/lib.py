"""Shared helpers for the violin film (copied from ads/bathroom/build.py, landscape 16:9)."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
A = os.environ.get("ASSETS", os.path.join(HERE, "assets"))
FPS = int(os.environ.get("FPS", "30"))
rnd = random.Random(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = int(os.environ.get("SMP", "64"))
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.03
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 8
sc.cycles.glossy_bounces = 4
sc.cycles.transmission_bounces = 8
sc.cycles.volume_bounces = 1
sc.cycles.caustics_reflective = False
sc.cycles.caustics_refractive = False
sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
sc.render.resolution_percentage = int(os.environ.get("RES", "100"))
sc.render.fps = FPS
if float(os.environ.get("DUR", "0")) > 0:   # v2: real motion blur on moving shots (soft falling snow, bowing)
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.5
sc.view_settings.view_transform = "AgX"
for look in ("AgX - Medium High Contrast", "Medium High Contrast"):
    try:
        sc.view_settings.look = look
        break
    except Exception:
        pass
sc.view_settings.exposure = float(os.environ.get("EXPO", "0.0"))
def tex_path(name, m):
    for ext in ("jpg", "png"):
        p = os.path.join(A, "tex", name, f"{m}.{ext}")
        if os.path.exists(p):
            return p
    return None


_imgs = {}
def img(path, color=True):
    if path not in _imgs:
        im = bpy.data.images.load(path, check_existing=True)
        if not color:
            im.colorspace_settings.name = "Non-Color"
        _imgs[path] = im
    return _imgs[path]


# ---------------------------------------------------------------- materials
def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], nt.nodes["Material Output"].inputs[0])
    return m, nt, bsdf


def set_in(b, key, v):
    if key in b.inputs:
        b.inputs[key].default_value = v


def coords(nt, scale=1.0, kind="Object", rot=(0, 0, 0), loc=(0, 0, 0)):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    mp.inputs["Rotation"].default_value = rot
    mp.inputs["Location"].default_value = loc
    nt.links.new(tc.outputs[kind], mp.inputs[0])
    return mp.outputs[0]


def pbr(name, tex, size=2.0, tint=(1, 1, 1), bright=1.0, rough_mul=1.0, rough_min=0.0, bump=1.0,
        kind="Object", rot=(0, 0, 0), spec=0.35, sat=1.0, loc=(0, 0, 0)):
    """Poly Haven texture set, box-projected in metres (size = metres covered by one image)."""
    m, nt, b = new_mat(name)
    vec = coords(nt, 1.0 / size, kind, rot, loc)
    def imtex(mapname, color):
        p = tex_path(tex, mapname)
        if not p:
            return None
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img(p, color)
        t.projection = "BOX"
        t.projection_blend = 0.25
        nt.links.new(vec, t.inputs[0])
        return t
    d = imtex("diff", True)
    if d:
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = sat
        hsv.inputs["Value"].default_value = bright
        nt.links.new(d.outputs[0], hsv.inputs["Color"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        nt.links.new(hsv.outputs[0], mix.inputs[6])
        mix.inputs[7].default_value = (*tint, 1)
        nt.links.new(mix.outputs[2], b.inputs["Base Color"])
    r = imtex("rough", False)
    if r:
        mr = nt.nodes.new("ShaderNodeMath")
        mr.operation = "MULTIPLY_ADD"
        mr.inputs[1].default_value = rough_mul
        mr.inputs[2].default_value = rough_min
        nt.links.new(r.outputs[0], mr.inputs[0])
        nt.links.new(mr.outputs[0], b.inputs["Roughness"])
    n = imtex("nor", False)
    if n:
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = bump
        nt.links.new(n.outputs[0], nm.inputs["Color"])
        nt.links.new(nm.outputs[0], b.inputs["Normal"])
    set_in(b, "Specular IOR Level", spec)
    return m


def noise_rough(nt, b, base, amp, scale=6.0):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nt.links.new(tc.outputs["Object"], nz.inputs[0])
    mr = nt.nodes.new("ShaderNodeMath")
    mr.operation = "MULTIPLY_ADD"
    mr.inputs[1].default_value = amp
    mr.inputs[2].default_value = base - amp / 2
    nt.links.new(nz.outputs[0], mr.inputs[0])
    nt.links.new(mr.outputs[0], b.inputs["Roughness"])


def bump_noise(nt, b, scale=200, strength=0.05, dist=0.002, detail=6):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = detail
    nt.links.new(tc.outputs["Object"], nz.inputs[0])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = strength
    bp.inputs["Distance"].default_value = dist
    nt.links.new(nz.outputs[0], bp.inputs["Height"])
    if b.inputs["Normal"].is_linked:
        nt.links.new(b.inputs["Normal"].links[0].from_socket, bp.inputs["Normal"])
    nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return bp


def flat(name, col, rough=0.5, metal=0.0, spec=0.4, coat=0.0, trans=0.0, ior=1.45, bump=0.0, bscale=300,
         rough_var=0.08):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Metallic"].default_value = metal
    set_in(b, "Specular IOR Level", spec)
    set_in(b, "Coat Weight", coat)
    set_in(b, "Transmission Weight", trans)
    b.inputs["IOR"].default_value = ior
    if rough_var > 0:
        noise_rough(nt, b, rough, rough_var)
    else:
        b.inputs["Roughness"].default_value = rough
    if bump > 0:
        bump_noise(nt, b, bscale, bump)
    return m


def tube(name, pts, r, mat, res=12, closed=False, fillet=0.0):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = 4
    cu.use_fill_caps = True
    sp = cu.splines.new("POLY")
    P = pts
    if fillet > 0:   # round the corners with small arcs
        P = [Vector(pts[0])]
        for i in range(1, len(pts) - 1):
            a, b, c = Vector(pts[i - 1]), Vector(pts[i]), Vector(pts[i + 1])
            d1, d2 = (a - b).normalized(), (c - b).normalized()
            f = min(fillet, (a - b).length / 2, (c - b).length / 2)
            p0, p2 = b + d1 * f, b + d2 * f
            for k in range(res + 1):
                t = k / res
                P.append((1 - t) ** 2 * p0 + 2 * (1 - t) * t * b + t * t * p2)
        P.append(Vector(pts[-1]))
    sp.points.add(len(P) - 1)
    for i, p in enumerate(P):
        sp.points[i].co = (*p, 1)
    sp.use_cyclic_u = closed
    ob = link(bpy.data.objects.new(name, cu))
    ob.data.materials.append(mat)
    return ob


def import_gltf(name, scale=1.0):
    p = os.path.join(A, "models", name, f"{name}.gltf")
    if not os.path.exists(p):
        return None
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=p)
    new = [o for o in bpy.data.objects if o not in before]
    root = bpy.data.objects.new(name + "_root", None)
    link(root)
    for o in new:
        if o.parent is None:
            o.parent = root
    root.scale = (scale,) * 3
    return root


def key_loc(ob, frames_vals, attr="location"):
    for f, v in frames_vals:
        setattr(ob, attr, v)
        ob.keyframe_insert(attr, frame=f)


# ---------------------------------------------------------------- timing helpers
def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def ease_out_back(x, s=1.4):
    x = max(0.0, min(1.0, x))
    x -= 1
    return 1 + x * x * ((s + 1) * x + s)


def lerp(a, b, t):
    return a + (b - a) * t


def vlerp(a, b, t):
    return Vector(a).lerp(Vector(b), t)


# All animation is a pure function of time t (seconds in the shot). For video every frame is keyed by
# evaluating these functions; for stills t = T.
ANIM = []     # (object, attr, fn(t) -> value)
def animate(ob, attr, fn):
    ANIM.append((ob, attr, fn))


def chrome(name="chrome", col=(0.9, 0.9, 0.92), rough=0.08):
    return flat(name, col, rough=rough, metal=1.0, rough_var=0.03)


def glass(name="glass"):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = (0.92, 0.97, 0.96, 1)
    b.inputs["Roughness"].default_value = 0.0
    set_in(b, "Transmission Weight", 1.0)
    b.inputs["IOR"].default_value = 1.5
    return m


# ---------------------------------------------------------------- geometry helpers
def link(ob):
    bpy.context.scene.collection.objects.link(ob)
    return ob


def mesh_ob(name, bm, mat=None, smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = link(bpy.data.objects.new(name, me))
    if mat:
        ob.data.materials.append(mat)
    if smooth:
        for p in ob.data.polygons:
            p.use_smooth = True
    return ob


def box(name, x0, x1, y0, y1, z0, z1, mat=None, bev=0.0, seg=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = x0 if v.co.x < 0 else x1
        v.co.y = y0 if v.co.y < 0 else y1
        v.co.z = z0 if v.co.z < 0 else z1
    ob = mesh_ob(name, bm, mat)
    if bev > 0:
        md = ob.modifiers.new("bev", "BEVEL")
        md.width = bev
        md.segments = seg
        md.limit_method = "ANGLE"
        md.harden_normals = False
        for p in ob.data.polygons:
            p.use_smooth = True
    return ob


def subsurf(ob, lv=2):
    md = ob.modifiers.new("sub", "SUBSURF")
    md.levels = lv
    md.render_levels = lv
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob


def loft(name, rings, mat=None, n=40, cap_bottom=True, sub=2, close_top=False):
    """rings: list of (z, cx, cy, rx, ry, p) superellipse cross-sections stacked in order."""
    bm = bmesh.new()
    prev = None
    first = None
    for (z, cx, cy, rx, ry, p) in rings:
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n
            c, s = math.cos(a), math.sin(a)
            x = cx + rx * math.copysign(abs(c) ** (2 / p), c)
            y = cy + ry * math.copysign(abs(s) ** (2 / p), s)
            ring.append(bm.verts.new((x, y, z)))
        if prev:
            for i in range(n):
                bm.faces.new((prev[i], prev[(i + 1) % n], ring[(i + 1) % n], ring[i]))
        else:
            first = ring
        prev = ring
    if cap_bottom:
        bm.faces.new(list(reversed(first)))
    if close_top:
        bm.faces.new(prev)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = mesh_ob(name, bm, mat, smooth=True)
    if sub:
        subsurf(ob, sub)
    return ob




def camera(loc, look, lens=35, fstop=4.0, focus=None):
    cd = bpy.data.cameras.new("cam")
    cd.lens = lens
    cd.sensor_fit = "HORIZONTAL"
    cd.sensor_width = 36
    cd.clip_start = 0.01
    cd.clip_end = 400
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = fstop
    co = link(bpy.data.objects.new("cam", cd))
    sc.camera = co
    co.location = loc
    d = Vector(look) - Vector(loc)
    co.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cd.dof.focus_distance = focus if focus else d.length
    return co, cd


def light(kind, name, loc, energy, col=(1, 1, 1), size=0.5, look=None, rot=None, spot=40, blend=0.4,
          cam=False, glossy=True, shadow_soft=None):
    l = bpy.data.lights.new(name, kind)
    l.energy = energy
    l.color = col
    if kind == "AREA":
        l.size = size
    elif kind in ("SPOT", "POINT"):
        l.shadow_soft_size = size if shadow_soft is None else shadow_soft
        if kind == "SPOT":
            l.spot_size = math.radians(spot)
            l.spot_blend = blend
    elif kind == "SUN":
        l.angle = math.radians(size)
    o = link(bpy.data.objects.new(name, l))
    o.location = loc
    if look is not None:
        o.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    elif rot is not None:
        o.rotation_euler = rot
    o.visible_camera = cam
    o.visible_glossy = glossy
    return o


def world(top=(0.02, 0.02, 0.025), bottom=None, strength=1.0, hdri=None, hdri_strength=0.3, rot=0.0,
          fog=0.0, fog_col=(1, 1, 1), anis=0.3, hdri_visible=False):
    """Background gradient for the camera, optional HDRI for lighting, optional uniform haze (volume)."""
    w = bpy.data.worlds.new("world")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    out = nt.nodes["World Output"]
    bg = nt.nodes["Background"]
    bottom = bottom or top
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Window"], sep.inputs[0])
    cr = nt.nodes.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].color = (*bottom, 1)
    cr.color_ramp.elements[1].color = (*top, 1)
    nt.links.new(sep.outputs[1], cr.inputs[0])
    nt.links.new(cr.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = strength
    if hdri:
        hp = os.path.join(A, "hdri", hdri + ".hdr")
        if os.path.exists(hp):
            et = nt.nodes.new("ShaderNodeTexEnvironment")
            et.image = bpy.data.images.load(hp)
            mp = nt.nodes.new("ShaderNodeMapping")
            mp.inputs["Rotation"].default_value = (0, 0, rot)
            tc2 = nt.nodes.new("ShaderNodeTexCoord")
            nt.links.new(tc2.outputs["Generated"], mp.inputs[0])
            nt.links.new(mp.outputs[0], et.inputs[0])
            b2 = nt.nodes.new("ShaderNodeBackground")
            nt.links.new(et.outputs[0], b2.inputs[0])
            b2.inputs[1].default_value = hdri_strength
            if hdri_visible:
                nt.links.new(b2.outputs[0], out.inputs[0])
            else:
                lp = nt.nodes.new("ShaderNodeLightPath")
                mx = nt.nodes.new("ShaderNodeMixShader")
                nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
                nt.links.new(b2.outputs[0], mx.inputs[1])
                nt.links.new(bg.outputs[0], mx.inputs[2])
                nt.links.new(mx.outputs[0], out.inputs[0])
    if fog > 0:
        vs = nt.nodes.new("ShaderNodeVolumePrincipled")
        vs.inputs["Density"].default_value = fog
        vs.inputs["Color"].default_value = (*fog_col, 1)
        vs.inputs["Anisotropy"].default_value = anis
        nt.links.new(vs.outputs[0], out.inputs["Volume"])
    return w


def cyl(name, r, h, loc=(0, 0, 0), mat=None, n=24, rot=(0, 0, 0), bev=0.0, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=h)
    ob = mesh_ob(name, bm, mat)
    ob.location = loc
    ob.rotation_euler = rot
    if bev:
        md = ob.modifiers.new("bev", "BEVEL"); md.width = bev; md.segments = 2; md.limit_method = "ANGLE"
        for p in ob.data.polygons:
            p.use_smooth = True
    return ob


def sphere(name, r, loc=(0, 0, 0), mat=None, sub=3, scale=(1, 1, 1)):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    ob = mesh_ob(name, bm, mat, smooth=True)
    ob.location = loc
    ob.scale = scale
    return ob


def place(name, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    r = import_gltf(name, scale)
    if r is not None:
        r.location = loc
        r.rotation_euler = rot
    return r


def text(name, s, loc, rot=(math.radians(90), 0, 0), size=0.1, mat=None, extrude=0.0, align="CENTER", font=None):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = s
    cu.size = size
    cu.extrude = extrude
    cu.align_x = align
    cu.align_y = "CENTER"
    if font and os.path.exists(font):
        cu.font = bpy.data.fonts.load(font)
    ob = link(bpy.data.objects.new(name, cu))
    ob.location = loc
    ob.rotation_euler = rot
    if mat:
        ob.data.materials.append(mat)
    return ob


GLOSS_OK = ("glass", "bulb", "flame", "water", "eye", "cornea", "teeth", "tongue", "lash", "brow", "hair", "pearl")


def finish_all():
    """the director's rule: nothing smooth or shiny. Before rendering, every surface gets roughness >= 0.6 (metal 0.38,
    skin 0.5), no clear coat, specular <= 0.3. Only glass, lights, eyes and wet things may stay glossy."""
    n = 0
    for m in bpy.data.materials:
        if not m.use_nodes or any(k in m.name.lower() for k in GLOSS_OK):
            continue
        nt = m.node_tree
        for b in [x for x in nt.nodes if x.type == "BSDF_PRINCIPLED"]:
            tw = b.inputs.get("Transmission Weight")
            if tw is not None and not tw.is_linked and tw.default_value > 0.5:
                continue
            es = b.inputs.get("Emission Strength")
            if es is not None and (es.is_linked or es.default_value > 0.0) and b.inputs["Emission Color"].default_value[:3] != (0.0, 0.0, 0.0) and es.default_value > 0.5:
                continue
            metal = b.inputs["Metallic"].default_value if not b.inputs["Metallic"].is_linked else 0.0
            floor = 0.38 if metal > 0.5 else (0.5 if "body" in m.name.lower() or "skin" in m.name.lower() else 0.6)
            r = b.inputs["Roughness"]
            if r.is_linked:
                src = r.links[0].from_socket
                mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MAXIMUM"; mx.inputs[1].default_value = floor
                nt.links.new(src, mx.inputs[0]); nt.links.new(mx.outputs[0], r)
            else:
                r.default_value = max(r.default_value, floor)
            set_in(b, "Coat Weight", 0.0)
            sp = b.inputs.get("Specular IOR Level")
            if sp is not None and not sp.is_linked:
                sp.default_value = min(sp.default_value, 0.3)
            n += 1
    print("finish_all: matte pass on", n, "shaders")
