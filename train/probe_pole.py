import bpy, math
for r in [o for o in bpy.data.objects if o.type=="ARMATURE"]:
    for side in "lr":
        c=[c for c in r.pose.bones["calf_"+side].constraints if c.type=="IK"][0]
        for a in ([-112] if side=="l" else [-68]):
            c.pole_angle=math.radians(a); bpy.context.view_layer.update()
            th=r.pose.bones["thigh_"+side]; ca=r.pose.bones["calf_"+side]
            print("PL",r.name,side,a,"hip",[round(v,3) for v in r.matrix_world@th.head],"knee",[round(v,3) for v in r.matrix_world@ca.head],"foot",[round(v,3) for v in r.matrix_world@ca.tail])

