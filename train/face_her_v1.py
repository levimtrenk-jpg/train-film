kb = body.data.shape_keys.key_blocks
kb["eyeWideLeft"].value = kb["eyeWideRight"].value = 0.12
chars.reshape_face(body, rig, [
    ((0, -0.09, -0.032), 0.05, (0, 0.002, 0.009), False),      # chin up a little (shorter lower face)
    ((0.05, -0.05, -0.02), 0.04, (-0.004, 0, 0.003), True),    # softer, narrower jaw
    ((0, -0.117, 0.012), 0.02, (0, -0.0025, 0.0012), False),   # fuller upper lip
    ((0, -0.112, -0.003), 0.018, (0, -0.0032, -0.0008), False), # fuller lower lip
    ((0, -0.128, 0.047), 0.018, (0, 0.0025, 0.0), False),      # finer nose tip
    ((0.05, -0.085, 0.06), 0.03, (0.002, -0.003, 0.002), True), # higher, fuller cheekbones
])
