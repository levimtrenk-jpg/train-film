import hairclump
if bpy.data.objects.get("him.hair_strands"):
    hairclump.apply(bpy.data.objects["him.hair_strands"], clump=0.75, frac=0.01, frizz=0.002, radius=0.00016, fly=0.03, flyamp=0.012)
    if bpy.data.objects.get("him.short02"): bpy.data.objects["him.short02"].hide_render = True
kb = body.data.shape_keys.key_blocks
kb["browDownLeft"].value = kb["browDownRight"].value = 0.15
kb["mouthSmileLeft"].value = kb["mouthSmileRight"].value = 0.12
# stubble shadow on the jaw, chin and upper lip (darker, slightly blue-grey skin under short beard)
chars.paint_region(body, rig, "stubble", [((0, -0.12, -0.03), 0.06, False), ((0.05, -0.08, -0.02), 0.05, True), ((0, -0.13, 0.012), 0.025, False)])
chars.tint_by(body, "stubble", (0.55, 0.5, 0.5), 0.55, mode="MULTIPLY")
