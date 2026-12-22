"""Geometry-nodes clumping for strand hair: each strand bends toward a nearby guide strand, more toward the tip,
plus a little frizz, so the hair forms locks instead of one even mass."""
import bpy
def clump_group(clump=0.65, frac=0.015, frizz=0.0025, radius=0.00016, fly=0.04, flyamp=0.025, maxoff=0.0):
    ng = bpy.data.node_groups.new("HairClump", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes; Lk = ng.links.new
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    rnd = N.new("FunctionNodeRandomValue"); rnd.data_type = "BOOLEAN"; rnd.inputs["Probability"].default_value = 1.0 - frac
    dl = N.new("GeometryNodeDeleteGeometry"); dl.domain = "CURVE"
    Lk(gi.outputs[0], dl.inputs["Geometry"]); Lk(rnd.outputs[0], dl.inputs["Selection"])
    # guide points (all points of guide curves); nearest guide point to each hair point
    c2p = N.new("GeometryNodeCurveToPoints"); c2p.mode = "EVALUATED"; Lk(dl.outputs[0], c2p.inputs[0])
    pos = N.new("GeometryNodeInputPosition")
    near = N.new("GeometryNodeSampleNearest"); near.domain = "POINT"
    Lk(c2p.outputs["Points"], near.inputs[0]); Lk(pos.outputs[0], near.inputs["Sample Position"])
    si = N.new("GeometryNodeSampleIndex"); si.data_type = "FLOAT_VECTOR"; si.domain = "POINT"
    Lk(c2p.outputs["Points"], si.inputs[0]); Lk(pos.outputs[0], si.inputs["Value"]); Lk(near.outputs[0], si.inputs["Index"])
    sub = N.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"; Lk(si.outputs[0], sub.inputs[0]); Lk(pos.outputs[0], sub.inputs[1])
    par = N.new("GeometryNodeSplineParameter")
    pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 1.4; Lk(par.outputs[0], pw.inputs[0])
    mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = clump; Lk(pw.outputs[0], mul.inputs[0])
    if maxoff > 0:   # never pull a strand toward a guide farther than maxoff (stops stray bundles across the face)
        ln_ = N.new("ShaderNodeVectorMath"); ln_.operation = "LENGTH"; Lk(sub.outputs[0], ln_.inputs[0])
        lim_ = N.new("ShaderNodeMath"); lim_.operation = "LESS_THAN"; lim_.inputs[1].default_value = maxoff; Lk(ln_.outputs[1], lim_.inputs[0])
        mul2 = N.new("ShaderNodeMath"); mul2.operation = "MULTIPLY"; Lk(mul.outputs[0], mul2.inputs[0]); Lk(lim_.outputs[0], mul2.inputs[1])
        mul = mul2
    sc = N.new("ShaderNodeVectorMath"); sc.operation = "SCALE"; Lk(sub.outputs[0], sc.inputs[0]); Lk(mul.outputs[0], sc.inputs["Scale"])
    nz = N.new("ShaderNodeTexNoise"); nz.noise_dimensions = "3D"; nz.inputs["Scale"].default_value = 180
    Lk(pos.outputs[0], nz.inputs["Vector"])
    cen = N.new("ShaderNodeVectorMath"); cen.operation = "SUBTRACT"; cen.inputs[1].default_value = (0.5, 0.5, 0.5)
    Lk(nz.outputs["Color"], cen.inputs[0])
    fz = N.new("ShaderNodeMath"); fz.operation = "MULTIPLY"; fz.inputs[1].default_value = frizz * 2; Lk(par.outputs[0], fz.inputs[0])
    fs = N.new("ShaderNodeVectorMath"); fs.operation = "SCALE"; Lk(cen.outputs[0], fs.inputs[0]); Lk(fz.outputs[0], fs.inputs["Scale"])
    add = N.new("ShaderNodeVectorMath"); add.operation = "ADD"; Lk(sc.outputs[0], add.inputs[0]); Lk(fs.outputs[0], add.inputs[1])
    # flyaways: a few whole strands (random per curve) wander off the lock toward their tips
    rf = N.new("FunctionNodeRandomValue"); rf.data_type = "FLOAT"; rf.inputs["Seed"].default_value = 7
    fod = N.new("GeometryNodeFieldOnDomain"); fod.domain = "CURVE"; fod.data_type = "FLOAT"; Lk(rf.outputs[0], fod.inputs[0])
    gt = N.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 1.0 - fly; Lk(fod.outputs[0], gt.inputs[0])
    nz2 = N.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 25; Lk(pos.outputs[0], nz2.inputs["Vector"])
    c2 = N.new("ShaderNodeVectorMath"); c2.operation = "SUBTRACT"; c2.inputs[1].default_value = (0.5, 0.5, 0.5); Lk(nz2.outputs["Color"], c2.inputs[0])
    fa = N.new("ShaderNodeMath"); fa.operation = "MULTIPLY"; Lk(gt.outputs[0], fa.inputs[0]); Lk(pw.outputs[0], fa.inputs[1])
    fa2 = N.new("ShaderNodeMath"); fa2.operation = "MULTIPLY"; fa2.inputs[1].default_value = flyamp * 2; Lk(fa.outputs[0], fa2.inputs[0])
    fv = N.new("ShaderNodeVectorMath"); fv.operation = "SCALE"; Lk(c2.outputs[0], fv.inputs[0]); Lk(fa2.outputs[0], fv.inputs["Scale"])
    add2 = N.new("ShaderNodeVectorMath"); add2.operation = "ADD"; Lk(add.outputs[0], add2.inputs[0]); Lk(fv.outputs[0], add2.inputs[1])
    sp = N.new("GeometryNodeSetPosition"); Lk(gi.outputs[0], sp.inputs["Geometry"]); Lk(add2.outputs[0], sp.inputs["Offset"])
    # thicker strands so they read on screen, tapering toward the tip
    tap = N.new("ShaderNodeMath"); tap.operation = "MULTIPLY_ADD"; tap.inputs[1].default_value = -0.65 * radius; tap.inputs[2].default_value = radius
    Lk(par.outputs[0], tap.inputs[0])
    sr = N.new("GeometryNodeSetCurveRadius"); Lk(sp.outputs[0], sr.inputs["Curve"]); Lk(tap.outputs[0], sr.inputs["Radius"])
    Lk(sr.outputs[0], go.inputs[0])
    return ng
def apply(obj, **kw):
    ng = clump_group(**kw)
    md = obj.modifiers.new("clump", "NODES"); md.node_group = ng
    return md

def shade(obj, melanin=0.75, redness=0.35, grey=False):
    """Root darker than tip, sharper highlights, per-strand variation."""
    for m in obj.data.materials:
        nt = m.node_tree; hb = [n for n in nt.nodes if n.type == "BSDF_HAIR_PRINCIPLED"][0]
        ci = nt.nodes.new("ShaderNodeHairInfo")
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[3].default_value = (melanin + 0.12) if not grey else 0.15; mr.inputs[4].default_value = (melanin - 0.12) if not grey else 0.02
        nt.links.new(ci.outputs["Intercept"], mr.inputs[0])
        if not grey:
            nt.links.new(mr.outputs[0], hb.inputs["Melanin"]); hb.inputs["Melanin Redness"].default_value = redness
        hb.inputs["Roughness"].default_value = 0.22; hb.inputs["Radial Roughness"].default_value = 0.25
        if "Random Color" in hb.inputs: hb.inputs["Random Color"].default_value = 0.5
        if "Random Roughness" in hb.inputs: hb.inputs["Random Roughness"].default_value = 0.4
