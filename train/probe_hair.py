import bpy
for o in bpy.data.objects:
    if o.type=="CURVES": print("HC",o.name,len(o.data.curves),len(o.data.points),o.hide_render,[m.name for m in o.data.materials],[md.type for md in o.modifiers])
