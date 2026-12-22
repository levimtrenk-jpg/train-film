kb = body.data.shape_keys.key_blocks
kb["eyeWideLeft"].value = kb["eyeWideRight"].value = 0.15
kb["browDownLeft"].value = kb["browDownRight"].value = 0.25
kb["mouthSmileLeft"].value = kb["mouthSmileRight"].value = 0.22
chars.reshape_face(body, rig, [
    ((0, -0.095, -0.03), 0.035, (0, -0.005, 0.005), False),       # chin a little forward and up
    ((0.055, -0.04, -0.012), 0.045, (-0.007, 0, 0.003), True),     # slimmer jaw (soft V)
    ((0.035, -0.07, -0.03), 0.03, (-0.004, 0, 0.002), True),       # narrower jaw near the chin
    ((0, -0.117, 0.012), 0.02, (0, -0.003, 0.0012), False),        # fuller upper lip
    ((0, -0.112, -0.003), 0.018, (0, -0.0035, -0.0008), False),    # fuller lower lip
    ((0, -0.128, 0.047), 0.018, (0, 0.003, 0.0), False),           # finer nose tip
    ((0.012, -0.12, 0.04), 0.012, (-0.002, 0, 0), True),           # narrower nostrils
    ((0.052, -0.085, 0.062), 0.03, (0.002, -0.003, 0.002), True),  # higher cheekbones
])
chars.paint_region(body, rig, "lips", [((0, -0.114, 0.005), 0.024, False)])
chars.tint_by(body, "lips", (0.36, 0.11, 0.12), 0.55, mode="MIX")
chars.paint_region(body, rig, "lids", [((0.032, -0.105, 0.1), 0.02, True)])
chars.tint_by(body, "lids", (0.6, 0.4, 0.33), 0.6, mode="MIX")
for o in rig.children_recursive:
    if "eyelash" in o.name or "eyebrow" in o.name:
        for m in o.data.materials:
            b = [n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"]
            if b and not b[0].inputs["Base Color"].is_linked: b[0].inputs["Base Color"].default_value = (0.01, 0.008, 0.006, 1)
import numpy as np
pts, _ = chars.long_hair(rig, body, n=int(os.environ.get("NH", "90000")), wave=0.02)
hob = chars.make_hair_object("her_long_hair", pts)
chars.attach_to_head(hob, rig, body)
import hairclump
hairclump.apply(hob, clump=0.85, frac=0.004, frizz=0.004, radius=0.00016, fly=0.06, flyamp=0.03)
for o in rig.children_recursive:
    if "ponytail" in o.name: o.hide_render = True
