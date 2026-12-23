"""Still 10: old age. The same two leads, grey haired, on a bench by a station platform; her head on his shoulder.
Cold, almost grey light; wide and locked, they are small in the frame. Real backdrop (Poly Haven HDRI)."""
import os, math, random
from dreamlib import *  # noqa
random.seed(10)
world(hdri=os.environ.get("HDRI", "bloem_train_track_clear"), hdri_strength=float(os.environ.get("HS", "0.8")), hdri_visible=True,
      rot=math.radians(float(os.environ.get("HROT", "0"))))
M_PL = pbr("platform", "concrete_floor_worn_001", size=3.0, bright=float(os.environ.get("FB", "0.5")), bump=0.6)
box("platform", -15, 15, -15, 15, -0.05, 0.0, M_PL)
# platform edge strip (worn yellow line), a little station clock on a post: 23:4x echo
M_Y = flat("edge_line", (0.55, 0.45, 0.12), rough=0.8, bump=0.4, bscale=200)
box("edge_line", -15, 15, 1.6, 1.72, 0.0, 0.004, M_Y)

if os.environ.get("BENCH", "park") == "park":
    bench = park_bench(seat_h=0.45)   # 10: the Poly Haven bench read as a church pew
else:
    bench = import_gltf("painted_wooden_bench"); bench.scale = (1.2, 0.85, 0.7); bench.rotation_euler = (0, 0, 0)
bpy.context.view_layer.update()

people.POSES["sit"] = ("13_01.bvh", 2100)
SEAT = float(os.environ.get("SEATZ", "0.47"))
him, her = couple((-0.3, 0.0, -0.06), math.radians(4), (0.26, 0.0, -0.06), math.radians(-6), him_pose="sit", her_pose="sit", age=float(os.environ.get("STOOP", "1.3")))
# her whole upper body leans toward him so her head rests on his shoulder
her.rotation_euler.y = math.radians(-float(os.environ.get("LEAN", "17")))
bpy.context.view_layer.update()
for r in (him, her):
    r.location.z += SEAT + 0.13 - bw(r, "pelvis").z
bpy.context.view_layer.update()
_ftE = []
for rig in (him, her):
    _fs = float(os.environ.get("FOOTSIGN", "-1"))
    for s_, lx in (("l", 0.16 * _fs), ("r", -0.16 * _fs)):   # 10: +-0.12 crossed his knees into an X
        ft = rig.matrix_world @ Vector((lx, -0.42, 0.0)); ft.z = 0.075
        _ftE.append((rig, s_, people.reach(rig, "calf_" + s_, ft, chain=2, pole=rig.matrix_world @ Vector((lx * 2.2, -1.5, 0.7)))))
bpy.context.view_layer.update()
# MEASURED ground contact: the lowest point of each shoe sits on the platform (his shoes sank ~4 cm in 10-1355)
for _it in range(3):
    for rig, s_, e in _ftE:
        _sh = [o for o in rig.children_recursive if o.type == "MESH" and "shoe" in o.name.lower()]
        _fb = rig.pose.bones["foot_" + s_]; _low = min((rig.matrix_world @ _fb.head).z, (rig.matrix_world @ _fb.tail).z)
        if _sh:
            _dg = bpy.context.evaluated_depsgraph_get(); _ev = _sh[0].evaluated_get(_dg); _m = _ev.to_mesh()
            _fw = rig.matrix_world @ _fb.tail
            _zs = [(_sh[0].matrix_world @ v.co).z for v in _m.vertices if ((_sh[0].matrix_world @ v.co) - _fw).length < 0.2]
            _ev.to_mesh_clear()
            if _zs: _low = min(_zs)
        e.location.z += (0.003 - _low) * 0.9
    bpy.context.view_layer.update()
print("FEET grounded")

# grey hair for both: melanin down on every hair material of the two leads
def grey(rig, mel=0.14, red=0.1):   # 10c: 0.06 rendered as solid plaster sheets
    for o in rig.children_recursive:
        for sl in o.material_slots:
            m = sl.material
            if not m or not m.use_nodes: continue
            for n in m.node_tree.nodes:
                if n.bl_idname == "ShaderNodeBsdfHairPrincipled":
                    try:
                        n.parametrization = "MELANIN"
                        n.inputs["Melanin"].default_value = mel; n.inputs["Melanin Redness"].default_value = red
                        for l in list(m.node_tree.links):
                            if l.to_node == n and l.to_socket.name == "Melanin": m.node_tree.links.remove(l)
                        # 10f: one melanin for every strand read blond-straw under warm light. Real grey hair is
                        # salt-and-pepper: mostly white (no pigment) strands mixed with some still-dark ones.
                        # Per-strand random: SALT 70% white (mel 0.03, red 0.02), the rest dark (mel 0.75)
                        if os.environ.get("SALTPEP", "1") == "1":
                            nt = m.node_tree; hi = nt.nodes.new("ShaderNodeHairInfo")
                            gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = float(os.environ.get("SALT", "0.7"))
                            mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.03; mr.inputs["To Max"].default_value = 0.75
                            nt.links.new(hi.outputs["Random"], gt.inputs[0]); nt.links.new(gt.outputs[0], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], n.inputs["Melanin"])
                            n.inputs["Melanin Redness"].default_value = 0.02
                    except Exception as e: print("GREYSKIP", e)
            if "eyebrow" in o.name.lower() and m.use_nodes:
                b = m.node_tree.nodes.get("Principled BSDF")
                if b: b.inputs["Base Color"].default_value = (0.55, 0.53, 0.5, 1)
grey(him); grey(her)

def age_skin(rig, amt=1.0):
    """Old skin: fine horizontal creases (forehead, neck, hands), a looser coarse fold pattern, and age spots."""
    import leads
    body = [o for o in rig.children_recursive if o.name.endswith(".body")][0]
    for m in body.data.materials:
        if not m or not m.use_nodes: continue
        for nt in leads._trees(m):
            b = [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]
            if not b: continue
            b = b[0]
            tc = nt.nodes.new("ShaderNodeTexCoord")
            wv = nt.nodes.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "Z"
            wv.inputs["Scale"].default_value = 70; wv.inputs["Distortion"].default_value = 14; wv.inputs["Detail"].default_value = 6
            vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = 110
            nt.links.new(tc.outputs["Object"], wv.inputs[0]); nt.links.new(tc.outputs["Object"], vo.inputs[0])
            mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MULTIPLY_ADD"; mx.inputs[1].default_value = 0.12   # creases faint; crepey cells carry most of it
            nt.links.new(wv.outputs["Fac"], mx.inputs[0]); nt.links.new(vo.outputs["Distance"], mx.inputs[2])
            bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = float(os.environ.get("CREPE", "0.1")) * amt   # 10c: 0.3 read as dirt/distortion; bp.inputs["Distance"].default_value = 0.0011
            nt.links.new(mx.outputs[0], bp.inputs["Height"])
            if b.inputs["Normal"].is_linked: nt.links.new(b.inputs["Normal"].links[0].from_socket, bp.inputs["Normal"])
            nt.links.new(bp.outputs[0], b.inputs["Normal"])
            # age spots and a duller, slightly greyer complexion
            sp = nt.nodes.new("ShaderNodeTexNoise"); sp.inputs["Scale"].default_value = 90; sp.inputs["Detail"].default_value = 2
            nt.links.new(tc.outputs["Object"], sp.inputs[0])
            cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].position = 0.68; cr.color_ramp.elements[1].position = 0.74   # 10c: big brown blotches on his face
            cr.color_ramp.elements[0].color = (1, 1, 1, 1); cr.color_ramp.elements[1].color = (0.92, 0.86, 0.8, 1)
            nt.links.new(sp.outputs[0], cr.inputs[0])
            if b.inputs["Base Color"].is_linked:
                src = b.inputs["Base Color"].links[0].from_socket
                mu = nt.nodes.new("ShaderNodeMix"); mu.data_type = "RGBA"; mu.blend_type = "MULTIPLY"; mu.inputs[0].default_value = 1.0
                nt.links.new(src, mu.inputs[6]); nt.links.new(cr.outputs[0], mu.inputs[7])
                hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 0.85
                nt.links.new(mu.outputs[2], hs.inputs["Color"]); nt.links.new(hs.outputs[0], b.inputs["Base Color"])
            set_in(b, "Roughness", 0.55)
age_skin(him); age_skin(her)
# the face itself ages: soft tissue drops (jowls, cheeks), bags under the eyes, deeper smile lines, thinner lips
import leads as _L
AG = float(os.environ.get("AGE", "1.0"))   # 10c: 2.0 dragged jowls/cheeks 1.5 cm and read as a distorted face
AGE_EDITS = [((0.05, -0.065, -0.045), 0.036, (0.0, -0.003 * AG, -0.008 * AG), True),   # heavy jowls
             ((0.045, -0.088, 0.025), 0.034, (0.0, 0.001, -0.007 * AG), True),          # cheeks slide down, hollow under the cheekbone
             ((0.05, -0.07, 0.045), 0.02, (-0.002 * AG, 0.003 * AG, 0.0), True),       # hollow temples/cheekbones show
             ((0.032, -0.102, 0.072), 0.014, (0.0, -0.003 * AG, -0.0025 * AG), True),  # bags under the eyes
             ((0.032, -0.098, 0.092), 0.016, (0.0, -0.001, -0.004 * AG), True),        # upper lids droop
             ((0.022, -0.112, 0.018), 0.013, (0.0, 0.0025 * AG, 0.0), True),           # deep smile lines
             ((0.026, -0.105, -0.008), 0.01, (0.0, 0.0, -0.004 * AG), True),           # mouth corners turn down
             ((0, -0.117, 0.008), 0.02, (0.0, 0.0025 * AG, -0.001), False),            # thin lips
             ((0, -0.128, 0.032), 0.016, (0.0, -0.002 * AG, -0.003 * AG), False),      # longer, heavier nose
             ((0, -0.06, -0.085), 0.035, (0.0, -0.004 * AG, -0.006 * AG), False)]      # loose skin under the chin
for _rig, _mx in ((him, True), (her, False)):
    _b = [o for o in _rig.children_recursive if o.name.endswith(".body")][0]
    _L.reshape_face(_b, _rig, AGE_EDITS, mixed=_mx)
for o in bpy.data.objects:
    if o.type == "CURVES" and ("her" in o.name or "him" in o.name):
        for sl in o.material_slots:
            m = sl.material
            if m and m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.bl_idname == "ShaderNodeBsdfHairPrincipled":
                        for l in list(m.node_tree.links):
                            if l.to_node == n and l.to_socket.name == "Melanin": m.node_tree.links.remove(l)
                        n.inputs["Melanin"].default_value = 0.06; n.inputs["Melanin Redness"].default_value = 0.08
# older clothes: her long grey coat colour on the sweater, him a brown cardigan colour
for o in her.children_recursive:
    if "sweater" in o.name: recolor(o, (0.36, 0.3, 0.26))
for o in him.children_recursive:
    if "casualsuit" in o.name: recolor(o, (0.16, 0.15, 0.13))
    if "shoe" in o.name: recolor(o, (0.05, 0.035, 0.025))
for o in her.children_recursive:
    if "pants" in o.name: recolor(o, (0.16, 0.14, 0.12))
    if "shoe" in o.name: recolor(o, (0.06, 0.04, 0.03))
# old-age clothes: his wool flat cap, her knitted hat; thin wire glasses for him; a walking cane against the bench
NOHATS = True   # hats/glasses floated off the stooped heads; aging is carried by face, posture, hair, clothes and the cane
tube("cane", [(-0.72, -0.25, 0.0), (-0.62, -0.18, 0.86)], 0.012, flat("cane_wood", (0.18, 0.1, 0.05), rough=0.4), res=8)
tube("cane_handle", [(-0.62, -0.18, 0.86), (-0.6, -0.17, 0.9), (-0.55, -0.15, 0.9)], 0.013, flat("cane_wood2", (0.18, 0.1, 0.05), rough=0.4), res=8, fillet=0.8)
# hands: his on his knee, hers holding his (laps)
# r20: with the feet uncrossed his knees swapped sides, so pick the knee nearest her (largest x) for the joined hands
_kn = {s_: bw(him, "thigh_" + s_, tail=True) for s_ in ("l", "r")}; _in = max(_kn, key=lambda s_: _kn[s_].x); _out = "r" if _in == "l" else "l"
_hn = {s_: bw(her, "thigh_" + s_, tail=True) for s_ in ("l", "r")}; _hin = min(_hn, key=lambda s_: _hn[s_].x); _hout = "r" if _hin == "l" else "l"
hk = _kn[_in] + Vector((0.03, -0.02, 0.06))
arm_to(him, _in, hk, bw(him, "spine_02") + Vector((0.5 if _in == "l" else -0.5, 0.4, -0.3)))
arm_to(her, _hin, hk + Vector((0.03, 0.0, 0.03)), bw(her, "spine_02") + Vector((0.3 if _hin == "l" else -0.3, 0.4, -0.4)))
arm_to(her, _hout, _hn[_hout] + Vector((0.0, -0.02, 0.06)), bw(her, "spine_02") + Vector((0.4 if _hout == "l" else -0.4, 0.3, -0.5)))
arm_to(him, _out, (bw(him, "thigh_" + _out) + _kn[_out]) / 2 + Vector((0.0, -0.03, 0.08)), bw(him, "spine_02") + Vector((0.4 if _out == "l" else -0.4, 0.3, -0.5)))
print("OLDHANDS joined", _in, _hin)
# the director Dec 22: the scarf is gone; her object is the small red crossbody bag
if os.environ.get("SCARFC", "0") == "1":
    scarf_cloth(her) if os.environ.get("SCARFC", "1") == "1" else scarf(her, lens=(0.3, 0.25), lean=0.1)
elif os.environ.get("BAGSIDE", "1") == "1":
    import bag2; bag2.beside(her, side=float(os.environ.get("BAGS", "-1")))


# 10b: they still wore the young clothes. Old age wardrobe by material (garment meshes stay): him a brown herringbone
# tweed jacket, her a soft heather-mauve wool; matte, slightly pilled
def _tweed(name, c1, c2, scale):
    m, nt, b = new_mat(name)
    # 10c: stripes on UV showed every UV stretch as warped bands (bodies/clothes read distorted). Mottled wool only:
    # two noise octaves, no directional pattern
    tc = nt.nodes.new("ShaderNodeTexCoord"); wv = nt.nodes.new("ShaderNodeTexNoise")
    wv.inputs["Scale"].default_value = scale * 0.5; wv.inputs["Detail"].default_value = 4
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale * 0.6; nz.inputs["Detail"].default_value = 10
    nt.links.new(tc.outputs["UV"], wv.inputs[0]); nt.links.new(tc.outputs["UV"], nz.inputs[0])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = c1; mx.inputs[7].default_value = c2
    ad = nt.nodes.new("ShaderNodeMath"); ad.operation = "MULTIPLY"; nt.links.new(wv.outputs["Fac"], ad.inputs[0]); nt.links.new(nz.outputs[0], ad.inputs[1])
    nt.links.new(ad.outputs[0], mx.inputs[0]); nt.links.new(mx.outputs[2], b.inputs["Base Color"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.5; bp.inputs["Distance"].default_value = 0.002
    nt.links.new(ad.outputs[0], bp.inputs["Height"]); nt.links.new(bp.outputs[0], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = 0.93; set_in(b, "Sheen Weight", 0.4)
    return m
if os.environ.get("OLDCLOTHES", "1") == "1":
    for _rg, _key, _mt in ((him, "casualsuit", _tweed("old_tweed", (0.11, 0.075, 0.05, 1), (0.2, 0.15, 0.1, 1), 260)),
                           (her, "sweater", _tweed("old_mauve_wool", (0.22, 0.17, 0.2, 1), (0.3, 0.25, 0.28, 1), 420))):
        for _o in _rg.children_recursive:
            if _o.type == "MESH" and _key in _o.name.lower():
                _o.data.materials.clear(); _o.data.materials.append(_mt); print("OLDCLOTHES", _o.name)

# cold overcast light, soft
light("SUN", "sun", (0, 0, 10), float(os.environ.get("SUN", "0.8")), (0.85, 0.9, 1.0), size=8.0,
      rot=(math.radians(55), 0, math.radians(float(os.environ.get("SUNZ", "150")))))
mid = (bw(him, "head") + bw(her, "head")) / 2
light("AREA", "fill", mid + Vector((0.4, -2.5, 0.4)), float(os.environ.get("FILL", "20")), (0.92, 0.95, 1.0), size=2.5, look=tuple(mid))
c0 = Vector(tuple(float(v) for v in os.environ.get("CAM", "0.3,-5.2,1.25").split(",")))
cam, cd = camera(tuple(c0), tuple(mid + Vector((0, 0, float(os.environ.get("AIMZ", "-0.35"))))), lens=float(os.environ.get("LENS", "40")), fstop=4.0, focus=(mid - c0).length)
render()
