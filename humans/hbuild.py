# Build one MPFB character and save humans/out/<name>.blend.  usage: python3 hbuild.py NAME OUTDIR
import sys, os, bpy, addon_utils
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chars import C
name, outdir = sys.argv[1], sys.argv[2]
addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
bpy.ops.wm.read_factory_settings(use_empty=True)
addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
s = C[name]
hi = HumanService._create_default_human_info_dict()
hi["phenotype"] = s["phenotype"]
hi["name"] = name
hi["rig"] = s.get("rig", "game_engine")
hi["skin_mhmat"] = s["skin"]
hi["skin_material_type"] = s.get("skin_type", "ENHANCED_SSS")
hi["eyes"] = "high-poly/high-poly.mhclo"
hi["eyes_material_type"] = "PROCEDURAL_EYES"
hi["eyebrows"] = s["eyebrows"]
hi["eyelashes"] = "eyelashes02/eyelashes02.mhclo"
hi["teeth"] = "teeth_base/teeth_base.mhclo"
hi["tongue"] = "tongue01/tongue01.mhclo"
hi["hair"] = s["hair"]
hi["clothes"] = ["%s/%s.mhclo" % (c, c) for c in s["clothes"]]
st = HumanService.get_default_deserialization_settings()
st["subdiv_levels"] = 1
st["material_instances"] = "NEVER"
bm = HumanService.deserialize_from_dict(hi, st)
import hfinish
rig = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
bpy.context.view_layer.update()
n = hfinish.mask_under_clothes(bm, hfinish.cloth_objects(rig))
hfinish.tune_skin(bm)
hfinish.skin_detail(bm)
hfinish.mask_layers(rig)
hfinish.corrective_smooth(rig)
hfinish.warm_skin(bm)
hfinish.eye_color(rig, s.get("iris", (0.16, 0.09, 0.04)))
import hhair
bpy.context.view_layer.update()
card = [o for o in bpy.data.objects if o.parent == rig and s["hair"].split("/")[0] in o.name][0]
if s.get("hair_mode") == "short":
    hhair.make_short_hair(bm, card, rig, count=s.get("strands", 180000), melanin=s["melanin"], redness=s["redness"],
                          top_len=s.get("top_len", (0.008, 0.016)), hairline=s.get("hairline", (0.075, 0.03)), lift=s.get("lift", 0.0015), radius=s.get("hair_radius", (0.00005, 0.000015)))
else:
    hhair.darken_card(card, (0.03 + 0.2 * (1 - s["melanin"]) ** 2, 0.02 + 0.12 * (1 - s["melanin"]) ** 2, 0.012 + 0.05 * (1 - s["melanin"]) ** 2))
    hhair.make_clumped(card, hhair.HEAD(rig), rig, count=s.get("strands", 200000), length=s.get("hair_len", (0.05, 0.14)),
                       melanin=s["melanin"], redness=s["redness"])
for cname, rgb in s.get("recolor", {}).items():
    for o in bpy.data.objects:
        if o.name.endswith("." + cname) and o.active_material:
            nt = o.active_material.node_tree
            mx = nt.nodes.get("diffuseIntensity")
            if mx:
                mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0; mx.inputs[1].default_value = (*rgb, 1)
if s.get("stubble"):
    hhair.stubble(bm, rig)
from bl_ext.user_default.mpfb.services import FaceService
if FaceService.is_faceunits01_installed(force_recheck=True):
    FaceService.load_targets(bm, load_microsoft_visemes=False, load_meta_visemes=True, load_arkit_faceunits=True)
    FaceService.interpolate_targets(bm)
    print("FACE keys", len(bm.data.shape_keys.key_blocks))
print("BUILT", name, "hidden", n, [o.name for o in bpy.data.objects])
os.makedirs(outdir, exist_ok=True)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(outdir, name + ".blend"), compress=True)
