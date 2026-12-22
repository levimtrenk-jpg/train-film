"""stylize.py BLEND OUT LOOK: re-shade a saved still as stylized animation (the director Dec 22 17:33: stylized animation).
Cycles has no Shader-to-RGB, so the proven Cycles NPR method is used: emission = flat colour x colour ramp of
dot(normal, key direction) (BNPR / 'basic toon shading in Cycles'), outlines by Freestyle (CPU, works headless).
LOOK: ink  = comic: 2 hard tones, thick black ink lines, saturated
      paint = painted: 3 soft tones, warm palette, thin brown lines, paper grain
      flat  = storybook: 2 tones with blue-violet shadow colour, no lines, flat"""
import bpy, sys, os
import numpy as np
from mathutils import Vector
blend, OUT, LOOK = sys.argv[-3], sys.argv[-2], sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene; cam = sc.camera
os.makedirs(OUT, exist_ok=True)
W = int(os.environ.get("W", "960")); sc.render.resolution_x = W; sc.render.resolution_y = W * 9 // 16
sc.render.resolution_percentage = 100; sc.render.use_border = False
sc.cycles.samples = int(os.environ.get("SMP", "16")); sc.cycles.use_denoising = True
sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"
sc.view_settings.exposure = 0.0; sc.view_settings.gamma = 1.0
# key light direction: from upper left of the camera, slightly toward it (reads as a window/ceiling light)
KEY = (cam.matrix_world.to_3x3() @ Vector((-0.55, 0.65, 0.55))).normalized()

def avg_colour(m):
    """flat colour of a material: Principled base colour, or the mean of its base-colour image."""
    if not m or not m.use_nodes: return (0.6, 0.6, 0.6)
    nt = m.node_tree
    for n in nt.nodes:
        if n.type == "BSDF_HAIR_PRINCIPLED":
            return (0.035, 0.024, 0.018) if "her" in m.name.lower() or "long" in m.name.lower() else (0.05, 0.035, 0.025)
    b = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if not b: return (0.6, 0.6, 0.6)
    s = b.inputs["Base Color"]
    if s.is_linked:
        # walk back to an image texture
        stack = [s.links[0].from_node]; seen = set()
        while stack:
            n = stack.pop()
            if n in seen: continue
            seen.add(n)
            if n.type == "TEX_IMAGE" and n.image and n.image.size[0] > 0:
                try:
                    im = n.image.copy(); im.scale(16, 16); px = np.array(im.pixels[:]).reshape(-1, 4)[:, :3]
                    bpy.data.images.remove(im); return tuple(px.mean(0))
                except Exception: pass
            if n.type == "RGB": return tuple(n.outputs[0].default_value[:3])
            for i in n.inputs:
                for l in i.links: stack.append(l.from_node)
        return (0.55, 0.5, 0.48)
    return tuple(s.default_value[:3])

def stylize_colour(c, name):
    c = np.array(c, float); n = name.lower()
    if any(k in n for k in ("skin", "body", "head")) and not any(k in n for k in ("sweater", "suit", "shirt", "pant")):
        c = np.array((0.78, 0.55, 0.43))                       # one clean skin tone (no texture blotches)
    # sty1 flat: texture means lost the story colours -> fixed palette for the key props
    if "bag" in n or "leather" in n: c = np.array((0.62, 0.06, 0.07))           # her red bag (motif)
    elif "glass" in n or "window" in n: c = np.array((0.03, 0.04, 0.09))        # night outside
    elif "suit" in n and "him" in n: c = np.array((0.13, 0.13, 0.15))          # his dark suit
    lum = c.mean(); sat = {"ink": 1.5, "paint": 1.2, "flat": 1.35}[LOOK]
    c = np.clip(lum + (c - lum) * sat, 0, 1)
    if LOOK == "paint": c = np.clip(c * np.array((1.06, 1.0, 0.9)), 0, 1)   # warm palette
    return tuple(c)

def toon(m, col, obname):
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    key = nt.nodes.new("ShaderNodeCombineXYZ"); key.inputs[0].default_value, key.inputs[1].default_value, key.inputs[2].default_value = KEY
    dot = nt.nodes.new("ShaderNodeVectorMath"); dot.operation = "DOT_PRODUCT"
    nt.links.new(geo.outputs["Normal"], dot.inputs[0]); nt.links.new(key.outputs[0], dot.inputs[1])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); cr = ramp.color_ramp
    base = np.array(col)
    if LOOK == "ink":
        cr.interpolation = "CONSTANT"; shade = base * 0.45
        cr.elements[0].position = 0.0; cr.elements[0].color = (*shade, 1); cr.elements[1].position = 0.1; cr.elements[1].color = (*base, 1)
    elif LOOK == "paint":
        cr.interpolation = "EASE"
        cr.elements[0].position = -0.6; cr.elements[0].color = (*(base * np.array((0.42, 0.4, 0.5))), 1)
        e = cr.elements.new(0.05); e.color = (*(base * 0.75), 1)
        cr.elements[2].position = 0.6; cr.elements[2].color = (*np.clip(base * 1.12, 0, 1), 1)
    else:   # flat: shadow is a blue-violet version of the colour, hard edge
        cr.interpolation = "CONSTANT"; shade = base * np.array((0.55, 0.55, 0.85)) * 0.75
        cr.elements[0].position = 0.0; cr.elements[0].color = (*shade, 1); cr.elements[1].position = 0.15; cr.elements[1].color = (*base, 1)
    # map dot from -1..1 to the ramp's 0..1 domain (ramp positions above are in dot units -> remap)
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = -1; mr.inputs["From Max"].default_value = 1
    nt.links.new(dot.outputs["Value"], mr.inputs["Value"])
    for el in cr.elements: el.position = (el.position + 1) / 2
    nt.links.new(mr.outputs["Result"], ramp.inputs["Fac"])
    colout = ramp.outputs["Color"]
    if LOOK == "paint":   # paper grain / brush variation: a large soft noise that shifts the value +-6 %
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 35; nz.inputs["Detail"].default_value = 6
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "OVERLAY"; mix.inputs["Factor"].default_value = 0.12
        nt.links.new(colout, mix.inputs["A"]); nt.links.new(nz.outputs["Fac"], mix.inputs["B"]); colout = mix.outputs["Result"]
    em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(colout, em.inputs["Color"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])

done = {}
for o in bpy.data.objects:
    if o.hide_render or o.type not in ("MESH", "CURVES"): continue
    for sl in o.material_slots:
        m = sl.material
        if not m or m.name in done: continue
        c = stylize_colour(avg_colour(m), m.name + " " + o.name)
        m2 = m; toon(m2, c, o.name); done[m.name] = c
    if o.type == "CURVES":   # strands read as one mass: thicker, flat colour
        try:
            att = o.data.attributes.get("radius") or o.data.attributes.new("radius", "FLOAT", "POINT")
            att.data.foreach_set("value", np.full(len(att.data), float(os.environ.get("HAIRR", "0.0004")), np.float32))
        except Exception as e: print("RADIUS", o.name, e)
print("STYLIZED materials", len(done))
# no lights needed (emission); world: flat colour behind windows
for o in bpy.data.objects:
    if o.type == "LIGHT": o.hide_render = True
w = sc.world
if w and w.use_nodes:
    w.node_tree.nodes.clear(); bg = w.node_tree.nodes.new("ShaderNodeBackground"); wo = w.node_tree.nodes.new("ShaderNodeOutputWorld")
    bg.inputs["Color"].default_value = {"ink": (0.05, 0.06, 0.12, 1), "paint": (0.09, 0.08, 0.14, 1), "flat": (0.12, 0.13, 0.25, 1)}[LOOK]
    w.node_tree.links.new(bg.outputs[0], wo.inputs[0])
# sty1: Freestyle on the full-detail meshes ran out of memory (15 GB). Stylized needs no fine subdivision
for o in bpy.data.objects:
    for md in getattr(o, "modifiers", []):
        if md.type == "SUBSURF": md.render_levels = min(md.render_levels, 1); md.levels = min(md.levels, 1)
        if md.type == "MULTIRES": md.render_levels = 0
# outlines
if LOOK in ("ink", "paint"):
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = "ABSOLUTE"; sc.render.line_thickness = {"ink": 2.2, "paint": 1.0}[LOOK] * W / 960
    vl = sc.view_layers[0]; vl.use_freestyle = True
    fs = vl.freestyle_settings; ls = fs.linesets[0] if fs.linesets else fs.linesets.new("lines")
    ls.select_by_visibility = True; ls.select_silhouette = True; ls.select_border = True; ls.select_crease = False
    if ls.linestyle is None: ls.linestyle = bpy.data.linestyles.new("ink")
    ls.linestyle.color = (0, 0, 0) if LOOK == "ink" else (0.22, 0.12, 0.08)
    if LOOK == "paint":
        tm = ls.linestyle.thickness_modifiers.new("noise", "NOISE"); tm.amplitude = 1.0; tm.period = 30
else:
    sc.render.use_freestyle = False
bpy.ops.render.render(write_still=False)
try: sc.render.image_settings.media_type = "IMAGE"
except Exception: pass
sc.render.image_settings.file_format = "PNG"; sc.render.image_settings.color_depth = "8"
bpy.data.images["Render Result"].save_render(os.path.join(OUT, LOOK + ".png"), scene=sc)
print("SAVED", LOOK)
