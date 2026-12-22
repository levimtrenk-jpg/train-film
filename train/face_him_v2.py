import hairclump, math, os as _os
if _os.environ.get("HIMHAIR", "old") == "new":
    # short, soft, combed hair lying on the head (not the stiff curly cap): grown from his scalp like hers
    _pts, _ = chars.long_hair(rig, body, n=int(_os.environ.get("HIMN", "160000")), length=float(_os.environ.get("HIMLEN", "0.022")), wave=0.003, part_x=0.035, melanin=0.92, redness=0.25)
    _hob = chars.make_hair_object("him_short_hair", _pts, melanin=0.92, redness=0.25)
    chars.attach_to_head(_hob, rig, body)
    hairclump.apply(_hob, clump=0.45, frac=0.01, frizz=0.0015, radius=0.00013, fly=0.02, flyamp=0.006, maxoff=0.006)
    for _n in ("him.hair_strands", "him.short02"):
        if bpy.data.objects.get(_n): bpy.data.objects[_n].hide_render = True
elif _os.environ.get("HIMHAIR", "old") == "taper":
    # Dec 22 the director approved a new short cut for all stills: region-based taper cut + dark scalp card (leads.short_cut)
    import leads as _ldsc
    _hob, _card = _ldsc.short_cut(rig, body, n=int(_os.environ.get("HIMN", "160000")))
    chars.attach_to_head(_hob, rig, body); chars.attach_to_head(_card, rig, body)
    # Proven tool, not hand code (the director 15:30): Blender's own Essentials hair node groups keep short hair ON the scalp.
    # Shrinkwrap Hair Curves (surface = his body, 1.5 mm out, roots locked, 3 smoothing steps) -> Smooth Hair Curves
    # (preserve length) -> Hair Curves Noise (0.6 mm, natural irregularity)
    _ap = "/usr/local/lib/python3.13/dist-packages/bpy/5.3/datafiles/assets/nodes/procedural_hair_node_assets.blend"
    _need = [g for g in ("Shrinkwrap Hair Curves", "Smooth Hair Curves", "Hair Curves Noise") if g not in bpy.data.node_groups]
    if _need:
        with bpy.data.libraries.load(_ap) as (_src, _dst): _dst.node_groups = _need
    def _gn(name, vals):
        _m = _hob.modifiers.new(name, "NODES"); _m.node_group = bpy.data.node_groups[name]
        for _it in _m.node_group.interface.items_tree:
            if _it.item_type == "SOCKET" and _it.in_out == "INPUT" and _it.name in vals:
                try:   # Blender 5.x: inputs live on modifier.properties.inputs.<identifier>.value (no ID props)
                    _x = getattr(_m.properties.inputs, _it.identifier, None)
                    if _x is not None and hasattr(_x, "value"): _x.value = vals[_it.name]; print("GNSET", name, _it.name)
                    else: _m[_it.identifier] = vals[_it.name]
                except Exception as _e: print("GNSET skip", name, _it.name, _e)
        return _m
    if _os.environ.get("SCGN", "1") == "1":
        _gn("Shrinkwrap Hair Curves", {"Surface": body, "Offset Distance": float(_os.environ.get("SCOFF", "0.004")), "Smoothing Steps": 3, "Lock Roots": True, "Factor": float(_os.environ.get("SCFAC", "0.85"))})
        _gn("Smooth Hair Curves", {"Amount": 0.6, "Iterations": 6, "Preserve Length": True})
        if _os.environ.get("SCNOISEGN", "0") == "1": _gn("Hair Curves Noise", {"Distance": 0.0006, "Scale": 400.0, "Preserve Length": True})   # hair16: brought the curly lumps back
        print("HIMHAIR GN stack", [m.name for m in _hob.modifiers])
    # hair2/hair3: long flat panels hung off the back of the head; every other hair object was hidden (VIS list), so
    # suspect the scalp card. Card off by default until proven
    if _os.environ.get("SCALPCARD", "0") != "1": _card.hide_render = True; _card.hide_viewport = True
    try: hairclump.apply(_hob, clump=float(_os.environ.get("SCCLUMP", "0.0")), frac=0.01, frizz=0.0002, radius=0.00008, fly=0.0, flyamp=0.0, maxoff=0.0015)   # hair7: 0.3 made flat ribbons   # hair1: orange flyaway halo
    except Exception as _e: print("SC clump skip", _e)
    # hair1: the old MakeHuman card (long flat panels at the back) still rendered: hide EVERY old hair object on this rig
    for _o in rig.children_recursive:
        _mn = " ".join(m.name.lower() for m in getattr(getattr(_o, "data", None), "materials", []) if m)
        if _o not in (_hob, _card) and (any(k in _o.name.lower() for k in ("hair", "short02", "short0")) or any(k in _mn for k in ("hair", "short0", "strand"))):
            _o.hide_render = True; print("HIDE old hair", _o.name)
    # 5h: the short taper sides read as dotted rows (skin between 4-8 mm strands). Real fades read as a dark shadow:
    # tint the scalp skin under the hair (as the old hair did, 'him_scalp_dark'), full within 6 mm, fading over 5 mm
    from mathutils import kdtree as _kdt
    bpy.context.view_layer.update()
    _pp = [_hob.matrix_world @ p_.position for p_ in _hob.data.points][::3]
    _t = _kdt.KDTree(len(_pp))
    for _k, _q in enumerate(_pp): _t.insert(_q, _k)
    _t.balance()
    _offm = [m for m in body.modifiers if m.type in ("SUBSURF", "MULTIRES", "DECIMATE", "REMESH", "MASK") and m.show_viewport]
    for m in _offm: m.show_viewport = False
    bpy.context.view_layer.update(); _dg = bpy.context.evaluated_depsgraph_get()
    _be = body.evaluated_get(_dg); _bm = _be.to_mesh()
    if len(_bm.vertices) == len(body.data.vertices):
        _at = body.data.color_attributes.new("him_scalp_dark", "FLOAT_COLOR", "POINT")
        _SCD = float(_os.environ.get("SCD", "0.006"))
        # hair18: a 5 mm fade gave a hard skin/dark line round the head (bowl look). A real fade darkens with hair
        # DENSITY and length: weight = local hair-point count within 8 mm / the count on top (saturates), soft 15 mm edge
        _cnt = []; _ww = []
        for _i, _v in enumerate(_bm.vertices):
            _P = _be.matrix_world @ _v.co; _d = _t.find(_P)[2]
            _c = len(_t.find_range(_P, 0.008)) if _d < 0.02 else 0
            _cnt.append(_c); _ww.append(1.0 if _d < _SCD else max(0.0, 1.0 - (_d - _SCD) / 0.015))
        import numpy as _np_
        _cn = _np_.array(_cnt, float); _ref = _np_.percentile(_cn[_cn > 0], 80) if (_cn > 0).any() else 1.0
        for _i in range(len(_cnt)):
            _w = _ww[_i] * min(1.0, (_cn[_i] / _ref) ** 0.7) if _cn[_i] > 0 else 0.0
            _at.data[_i].color = (_w, _w, _w, 1)
        _be.to_mesh_clear()
        for m in _offm: m.show_viewport = True
        chars.tint_by(body, _at.name, (0.07, 0.055, 0.045), float(_os.environ.get("SCALPAMT", "0.85")), mode="MIX")
        print("HIMHAIR scalp tint density ref", _ref)
    else:
        _be.to_mesh_clear()
        for m in _offm: m.show_viewport = True
    print("HIMHAIR taper")
elif _os.environ.get("HIMHAIR", "old") == "crop" and bpy.data.objects.get("him.short02"):
    # new haircut: a natural short cut with a soft side part and a little fringe, combed forward and to the side
    # (the old strands were combed straight back from a high hairline)
    import sys as _sys
    if "/home/claude/b3d/humans" not in _sys.path: _sys.path.insert(0, "/home/claude/b3d/humans")
    import hhair
    for _n in ("him.hair_strands",):
        if bpy.data.objects.get(_n): bpy.data.objects[_n].hide_render = True; bpy.data.objects[_n].hide_viewport = True
    _card = bpy.data.objects["him.short02"]; _card.hide_viewport = False; _card.hide_set(False); bpy.context.view_layer.update()
    # the MakeHuman card (short02) is a receding style with no crown, so the roots came out bald on top and swept back.
    # Build our own card: his scalp, cut at a natural hairline, pushed out a little; the strands grow under it.
    import bmesh as _bmesh
    _mc = chars.mixed_coords(body); _hd = rig.data.bones["head"].head_local
    _S = (max(c[2] for c in _mc) - _hd.z) / 0.245
    _keep = []
    for _i, _c in enumerate(_mc):
        _rx, _ry, _rz = (_c[0] - _hd.x) / _S, (_c[1] - _hd.y) / _S, (_c[2] - _hd.z) / _S
        _ok = _rz > 0.135 or (_ry > 0.03 and _rz > 0.05)               # top, and the back of the head down to the nape
        if _ry < -0.045 and _rz < 0.2: _ok = False                       # forehead below a natural hairline
        if abs(_rx) > 0.065 and _rz < 0.155 and _ry < 0.03: _ok = False  # temples and in front of the ears
        _keep.append(_ok)
    _offm = [m for m in body.modifiers if m.show_viewport and m.type in ("SUBSURF", "MASK")]
    for m in _offm: m.show_viewport = False
    bpy.context.view_layer.update(); _dg = bpy.context.evaluated_depsgraph_get()
    _be = body.evaluated_get(_dg); _bm = _bmesh.new(); _bm.from_mesh(_be.to_mesh()); _be.to_mesh_clear()
    for m in _offm: m.show_viewport = True
    _bm.verts.ensure_lookup_table()
    _bmesh.ops.delete(_bm, geom=[v for v in _bm.verts if not _keep[v.index]], context="VERTS")
    for v in _bm.verts: v.co = v.co + v.normal * 0.012
    _cme = bpy.data.meshes.new("him_crop_card"); _bm.to_mesh(_cme); _bm.free()
    _cc = bpy.data.objects.new("him.crop_card", _cme); _cc.matrix_world = body.matrix_world.copy()
    bpy.context.scene.collection.objects.link(_cc); _cc.hide_render = True; bpy.context.view_layer.update(); _card = _cc
    _hob, _nst = hhair.make_short_hair(body, _card, rig, count=int(_os.environ.get("HCNT", "220000")), top_len=(0.028, 0.05), side_len=(0.007, 0.013),
                                 hairline=(0.095, 0.02), crown_off=(0.035, 0.03, 0.09), melanin=0.9, redness=0.18, rough=0.42,
                                 radius=(0.00006, 0.00002), lift=0.006, back_comb=0.0, seed=11, name="him.hair_crop", tint=(0.03, 0.022, 0.016))
    _card.hide_render = True
    try: hairclump.apply(_hob, clump=0.15, frac=0.02, frizz=0.0008, radius=0.0001, fly=0.02, flyamp=0.004)
    except Exception as _e: print("CROP clump skip", _e)
    print("HIMHAIR crop", _hob.name if _hob else None)
elif bpy.data.objects.get("him.hair_strands"):
    if _os.environ.get("HDUP", "2") != "0":
        _src = bpy.data.objects["him.hair_strands"]
        import random as _r; _r.seed(5)
        for _k in range(int(_os.environ.get("HDUP", "2"))):
            _c = _src.copy(); _c.data = _src.data.copy(); _c.name = "him.hair_dup%d" % _k
            for _col in _src.users_collection: _col.objects.link(_c)
            _c.rotation_euler = (_src.rotation_euler.x + math.radians(_r.uniform(-1.5, 1.5)), _src.rotation_euler.y + math.radians(_r.uniform(-1.5, 1.5)), _src.rotation_euler.z + math.radians(_r.uniform(-2, 2)))
            hairclump.apply(_c, clump=float(_os.environ.get("HCL", "0.12")), frac=0.02, frizz=0.0, radius=0.00011, fly=0.01, flyamp=0.004)
    hairclump.apply(bpy.data.objects["him.hair_strands"], clump=float(_os.environ.get("HCL", "0.12")), frac=0.02, frizz=0.0, radius=0.00011, fly=0.01, flyamp=0.004)
    if bpy.data.objects.get("him.short02"):
        _s2 = bpy.data.objects["him.short02"]
        if _os.environ.get("UNDER", "0") == "1":
            # keep the hair-card mesh as a dark matte underlay that fills the gaps between strand clumps
            _um = bpy.data.materials.new("him_hair_under"); _um.use_nodes = True
            _ub = _um.node_tree.nodes["Principled BSDF"]; _ub.inputs["Base Color"].default_value = (0.035, 0.026, 0.02, 1); _ub.inputs["Roughness"].default_value = 0.75
            _s2.data.materials.clear(); _s2.data.materials.append(_um)
            _sw = _s2.modifiers.new("under_hug", "SHRINKWRAP"); _sw.target = body; _sw.wrap_method = "NEAREST_SURFACEPOINT"; _sw.wrap_mode = "ABOVE_SURFACE"; _sw.offset = float(_os.environ.get("UNDOFF", "0.0015"))
            _s2.hide_render = False
        else:
            _s2.hide_render = True
    if _os.environ.get("SCALP", "1") == "1":
        # dark scalp under the strands, so gaps between clumps read as hair, not skin in rows
        from mathutils import kdtree as _kd
        _dg = bpy.context.evaluated_depsgraph_get()
        _ho = bpy.data.objects["him.hair_strands"].evaluated_get(_dg)
        _pts = [_ho.matrix_world @ p.position for p in _ho.data.points] if _ho.type == "CURVES" else [_ho.matrix_world @ v.co for v in _ho.to_mesh().vertices]
        _t = _kd.KDTree(len(_pts))
        for _i, _q in enumerate(_pts): _t.insert(_q, _i)
        _t.balance()
        SCD = float(_os.environ.get("SCD", "0.008"))
        print("HAIRPTS", len(_pts))
        _s2 = bpy.data.objects.get("him.short02")
        if _s2 and not _s2.hide_render:
            import bmesh as _bmesh
            _se = _s2.evaluated_get(_dg); _sm = _se.to_mesh()
            _far = [i for i, v in enumerate(_sm.vertices) if _t.find(_se.matrix_world @ v.co)[2] > float(_os.environ.get("UNDCUT", "0.007"))]
            _se.to_mesh_clear()
            _b = _bmesh.new(); _b.from_mesh(_s2.data); _b.verts.ensure_lookup_table()
            _bmesh.ops.delete(_b, geom=[_b.verts[i] for i in _far], context="VERTS"); _b.to_mesh(_s2.data); _b.free()
            print("UNDERLAY cut", len(_far))
        _offm = [m for m in body.modifiers if m.type in ("SUBSURF", "MULTIRES", "DECIMATE", "REMESH", "MASK") and m.show_viewport]
        for m in _offm: m.show_viewport = False
        bpy.context.view_layer.update(); _dg = bpy.context.evaluated_depsgraph_get()
        _be = body.evaluated_get(_dg); _bm = _be.to_mesh()
        assert len(_bm.vertices) == len(body.data.vertices), "scalp: vertex count changed"
        _at = body.data.color_attributes.new("him_scalp_dark", "FLOAT_COLOR", "POINT")
        for _i, _v in enumerate(_bm.vertices):
            _d = _t.find(_be.matrix_world @ _v.co)[2]
            _w = 1.0 if _d < SCD else max(0.0, 1.0 - (_d - SCD) / 0.005)
            _at.data[_i].color = (_w, _w, _w, 1)
        _be.to_mesh_clear()
        for m in _offm: m.show_viewport = True
        chars.tint_by(body, _at.name, (0.07, 0.055, 0.045), float(_os.environ.get("SCALPAMT", "0.85")), mode="MIX")
kb = body.data.shape_keys.key_blocks
kb["browDownLeft"].value = kb["browDownRight"].value = 0.15
kb["mouthSmileLeft"].value = kb["mouthSmileRight"].value = 0.12
chars.reshape_face(body, rig, [((0.06, -0.06, -0.07), 0.045, (0.003, 0, -0.002), True), ((0, -0.105, -0.085), 0.035, (0, -0.003, -0.002), False)], mixed=True)
_at_all = body.data.color_attributes.new("him_even", "FLOAT_COLOR", "POINT")
for _d in _at_all.data: _d.color = (1, 1, 1, 1)
chars.tint_by(body, _at_all.name, tuple(float(v) for v in _os.environ.get("HIMSKIN", "0.6,0.43,0.34").split(",")), float(_os.environ.get("HIMEVEN", "0.3")), mode="MIX")   # even, a touch darker skin: the texture's blotches fade
if _os.environ.get("HIMBEARD", "0") == "1":   # older: a short trimmed beard
    REG = [((0, -0.11, -0.075), 0.05, False), ((0.055, -0.075, -0.06), 0.045, True), ((0, -0.128, -0.018), 0.02, False)]
    chars.paint_region(body, rig, "stubble", REG, mixed=True)
    chars.tint_by(body, "stubble", tuple(float(v) for v in _os.environ.get("BEARDCOL", "0.3,0.25,0.22").split(",")), float(_os.environ.get("BEARDMIX", "0.4")), mode="MIX")   # 0.8 read as a grey mask; short stubble is a light shadow
    chars.stubble_shade(body)
