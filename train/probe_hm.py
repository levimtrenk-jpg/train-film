import bpy
for n in ("woman.ponytail01.strands.mat","man.hair_strands.mat"):
    m=bpy.data.materials[n]; print("HM",n,[(x.type,x.name) for x in m.node_tree.nodes])
    for x in m.node_tree.nodes:
        if x.type.startswith("BSDF"): print("HMI",[ (i.name, i.default_value if not hasattr(i.default_value,'__len__') else tuple(i.default_value)) for i in x.inputs if not i.is_linked and hasattr(i,'default_value')][:20])
o=bpy.data.objects["her.ponytail01"]; print("HMcard",o.hide_render)
