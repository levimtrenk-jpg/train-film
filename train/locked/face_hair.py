import numpy as np
pts, _ = chars.long_hair(rig, body, n=int(os.environ.get("NH", "90000")), length=float(os.environ.get("HAIRLEN", "0.34")), wave=0.02, clear=globals().get("CLEAR", 1.0))
hob = chars.make_hair_object("her_long_hair", pts, melanin=float(os.environ.get("HMEL", "0.93")), redness=float(os.environ.get("HRED", "0.14")))   # deep dark brown: the light no longer turns the crown orange
for _n in hob.data.materials[0].node_tree.nodes if hob.data.materials else []:
    if _n.type == "BSDF_HAIR_PRINCIPLED": _n.inputs["Roughness"].default_value = 0.36
chars.attach_to_head(hob, rig, body)
import hairclump
hairclump.apply(hob, clump=0.85, frac=0.004, frizz=0.004, radius=0.00016, fly=0.06, flyamp=0.03, maxoff=0.012)   # RESTORED 17:02 (the director 16:58): the 02:45 change (160k, clump 0.45, frac 0.012) turned his liked soft wavy hair into stiff strips. Locked; any change must be shown to him first
for o in rig.children_recursive:
    if "ponytail" in o.name: o.hide_render = True
if os.environ.get("HERSCALP", "1") == "1":
    # dark scalp under her hair, painted by head region in rest pose (shape keys mixed in): the parting and the crown
    # read as hair, never as an orange skin cap. The forehead below the hairline and the face stay untouched.
    _mc = chars.mixed_coords(body); _hd = rig.data.bones["head"].head_local
    _at = body.data.color_attributes.new("her_scalp_dark", "FLOAT_COLOR", "POINT")
    _S = (max(c[2] for c in _mc) - _hd.z) / 0.245      # this mesh's units: head-bone-to-crown is 0.245 m on her
    print("HERSCALP scale", _S)
    for _i, _c in enumerate(_mc):
        _rx, _ry, _rz = (_c[0] - _hd.x) / _S, (_c[1] - _hd.y) / _S, (_c[2] - _hd.z) / _S
        _w = max(0.0, min(1.0, (_rz - 0.14) / 0.025))
        if _ry < -0.05: _w *= max(0.0, min(1.0, (_rz - 0.168) / 0.015))   # darker scalp reaches the front hairline (scalp showed at the front)     # forehead: only above the hairline
        if abs(_rx) > 0.06 and _rz < 0.17: _w *= max(0.0, min(1.0, (_rz - 0.15) / 0.02))   # temples/ears
        _at.data[_i].color = (_w, _w, _w, 1)
    chars.tint_by(body, _at.name, (0.045, 0.032, 0.025), 0.92, mode="MIX")
    print("HERSCALP painted", sum(1 for d in _at.data if d.color[0] > 0.5))
