"""Turn a skinned MakeHuman garment into simulated cloth on the seated body: the fabric is made ~7% larger
(negative shrink) so it buckles into real folds at the knee, lap and hips; the waist band (or the jacket part)
is pinned; the full (unmasked) body is the collider."""
import bpy
def full_body_collider(body):
    mods = list(body.modifiers)
    col = [m for m in mods if m.type == "COLLISION"]
    if not col:
        body.modifiers.new("collide", "COLLISION"); col = [m for m in body.modifiers if m.type == "COLLISION"]
    # collide with the whole body: move collision right after the armature, before the masks
    arm = [i for i, m in enumerate(body.modifiers) if m.type == "ARMATURE"][0]
    body.modifiers.move([m.name for m in body.modifiers].index(col[0].name), arm + 1)
    body.collision.thickness_outer = 0.001; body.collision.cloth_friction = 6
def simulate(ob, pin_weight_fn, frames, expand=0.07, mass=0.15, bend=0.05, goal=0.55, goal_stiff=0.6):
    vg = ob.vertex_groups.new(name="gpin")
    for v in ob.data.vertices:
        w = max(goal, min(1.0, pin_weight_fn(v.co)))
        vg.add([v.index], w, "REPLACE")
    # remove the fake displacement creases, the simulation makes real ones
    for m in list(ob.modifiers):
        if m.type == "DISPLACE" and m.name.startswith("wr_"): ob.modifiers.remove(m)
    subs = [m for m in ob.modifiers if m.type == "SUBSURF"]
    for m in subs: m.levels = 1; m.render_levels = 1
    cl = ob.modifiers.new("gcloth", "CLOTH"); st = cl.settings
    st.quality = 8; st.mass = mass; st.air_damping = 2.0
    st.tension_stiffness = 20; st.compression_stiffness = 20; st.shear_stiffness = 10; st.bending_stiffness = bend
    st.shrink_min = -expand
    st.vertex_group_mass = "gpin"; st.pin_stiffness = goal_stiff
    cs = cl.collision_settings; cs.distance_min = 0.0015; cs.collision_quality = 4; cs.use_self_collision = True; cs.self_distance_min = 0.002
    cl.point_cache.frame_start = 1; cl.point_cache.frame_end = frames
    # cloth right after the subdivision so it simulates the finer mesh; solidify / smoothing after it
    idx = [m.name for m in ob.modifiers]
    si = idx.index(subs[0].name) if subs else len(idx) - 1
    ob.modifiers.move(idx.index("gcloth"), si + 1)
    sm = ob.modifiers.new("gsmooth", "SUBSURF"); sm.levels = 0; sm.render_levels = 1
    return cl
