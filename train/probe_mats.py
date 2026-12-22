import bpy
for o in bpy.data.objects:
    if (o.name.startswith("him.") or o.name.startswith("her.")) and o.type=="MESH":
        for m in o.data.materials:
            if not m: continue
            ns=[(n.type, getattr(getattr(n,'image',None),'name',None)) for n in m.node_tree.nodes] if m.use_nodes else []
            print("MT",o.name,m.name,ns[:8], "mods",[md.type for md in o.modifiers], len(o.data.vertices))
