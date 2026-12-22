kb = body.data.shape_keys.key_blocks
kb["eyeWideLeft"].value = kb["eyeWideRight"].value = 0.0
for _k in ("eyeSquintLeft", "eyeSquintRight"): kb[_k].value = 0.12   # relaxed lower lids, a softer look
for _k in ("eyeBlinkLeft", "eyeBlinkRight"):
    if _k in kb: kb[_k].value = 0.14   # upper lids a little lower: calm, not startled
kb["browDownLeft"].value = kb["browDownRight"].value = 0.08
kb["mouthSmileLeft"].value = kb["mouthSmileRight"].value = 0.17
chars.reshape_face(body, rig, [
    ((0, -0.095, -0.03), 0.035, (0, -0.005, 0.005), False),       # chin a little forward and up
    ((0.055, -0.04, -0.012), 0.045, (-0.007, 0, 0.003), True),     # slimmer jaw (soft V)
    ((0.035, -0.07, -0.03), 0.03, (-0.004, 0, 0.002), True),       # narrower jaw near the chin
    ((0, -0.117, 0.012), 0.02, (0, -0.0045, 0.0022), False),       # fuller upper lip, a real cupid's bow
    ((0.024, -0.104, 0.003), 0.011, (-0.0045, 0.001, 0.001), True), # mouth corners in: a smaller, softer mouth
    ((0, -0.112, -0.003), 0.018, (0, -0.0035, -0.0008), False),    # fuller lower lip
    ((0, -0.128, 0.047), 0.018, (0, 0.003, 0.0), False),           # finer nose tip
    ((0.012, -0.12, 0.04), 0.012, (-0.002, 0, 0), True),           # narrower nostrils
    ((0.052, -0.085, 0.062), 0.03, (0.002, -0.003, 0.002), True),  # higher cheekbones
])
chars.paint_region(body, rig, "lips", [((0, -0.114, 0.005), 0.024, False)])
chars.tint_by(body, "lips", (0.46, 0.13, 0.17), 0.6, mode="MIX")
chars.paint_region(body, rig, "lids", [((0.032, -0.105, 0.1), 0.02, True)])
chars.tint_by(body, "lids", (0.42, 0.3, 0.27), 0.3, mode="MIX")
for o in rig.children_recursive:
    if "eyelash" in o.name or "eyebrow" in o.name:
        for m in o.data.materials:
            b = [n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"]
            if b and not b[0].inputs["Base Color"].is_linked: b[0].inputs["Base Color"].default_value = (0.01, 0.008, 0.006, 1)
