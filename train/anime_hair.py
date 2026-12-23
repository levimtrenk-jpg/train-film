"""Anime short haircut for him (the director Dec 22 22:32: 'research real haircuts for his age and build it').
Refs: men 25-30 textured crop / short side-swept crop: short tapered sides and back, 4-6 cm top pushed forward,
loose fringe on the brow. Anime construction (drawing tutorials): pick a crown point, draw BIG clumps flowing away
from it, split into smaller pointed locks, short hair lifts slightly, fringe locks fall over the forehead.
Build: ~N roots on his scalp (from the approved cut's roots), each a tapered lock that follows the scalp outward from
the crown, front locks bend forward/down into a fringe; plus a base cap; fuse with a small voxel remesh."""
import bpy, numpy as np, os

def _world_roots(o):
    c = o.data; n = len(c.points); p = np.zeros(n * 3, np.float32); c.points.foreach_get("position", p); p = p.reshape(-1, 3)
    off = np.zeros(len(c.curves) + 1, np.int64); c.curve_offset_data.foreach_get("value", off)
    roots = p[off[:-1]]; M = np.array(o.matrix_world)
    return roots @ M[:3, :3].T + M[:3, 3]

def _fit_sphere(P):
    A = np.c_[2 * P, np.ones(len(P))]; b = (P ** 2).sum(1)
    x = np.linalg.lstsq(A, b, rcond=None)[0]; C = x[:3]; R = np.sqrt(x[3] + C @ C); return C, R

def _tubes(paths, radii, seg=6):
    V = []; F = []; base = 0
    for P, rad in zip(paths, radii):
        k = len(P); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
        a = np.array([0, 0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([1.0, 0, 0])
        N0 = np.cross(T[0], a); N0 /= np.linalg.norm(N0); Nn = [N0]
        for i in range(1, k):   # parallel transport
            n_ = Nn[-1] - (Nn[-1] @ T[i]) * T[i]; n_ /= np.linalg.norm(n_) + 1e-9; Nn.append(n_)
        Nn = np.array(Nn); B = np.cross(T, Nn)
        ang = np.linspace(0, 2 * np.pi, seg, endpoint=False)
        for i in range(k):
            ring = P[i] + rad[i] * (np.cos(ang)[:, None] * Nn[i] + np.sin(ang)[:, None] * B[i] * 0.55)   # flattened ribbon-ish lock
            V.extend(ring)
        for i in range(k - 1):
            for j in range(seg):
                a0 = base + i * seg + j; a1 = base + i * seg + (j + 1) % seg
                F.append((a0, a1, a1 + seg, a0 + seg))
        F.append(tuple(base + j for j in range(seg))[::-1]); F.append(tuple(base + (k - 1) * seg + j for j in range(seg)))
        base += k * seg
    return np.array(V), F

def build(o, rig, sc, n_locks=150, seed=3, who="him"):
    rng = np.random.default_rng(seed)
    R0 = _world_roots(o); C, Rs = _fit_sphere(R0[rng.choice(len(R0), min(4000, len(R0)), replace=False)])
    pb = rig.pose.bones["head"]; Mw = rig.matrix_world
    U = np.array((Mw @ pb.tail) - (Mw @ pb.head)); U /= np.linalg.norm(U)
    eyes = [np.array(ob.matrix_world.translation) for ob in bpy.data.objects if ob.name.startswith(who + "_eyeball")]
    E = np.mean([np.array(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world @ ob.data.vertices[0].co) for ob in bpy.data.objects if ob.name.startswith(who + "_eyeball")] or eyes, axis=0) if eyes else C + 0.1 * np.array((0, -1, 0))
    F = E - C; F -= (F @ U) * U; F /= np.linalg.norm(F)
    W = C + Rs * (0.85 * U - 0.5 * F); W = C + Rs * (W - C) / np.linalg.norm(W - C)   # crown whorl, top-back
    # pick well-spread roots (farthest-point sampling)
    cand = R0[rng.choice(len(R0), min(6000, len(R0)), replace=False)]
    sel = [cand[0]]; d = np.linalg.norm(cand - cand[0], axis=1)
    for _ in range(n_locks - 1):
        i = int(d.argmax()); sel.append(cand[i]); d = np.minimum(d, np.linalg.norm(cand - cand[i], axis=1))
    from mathutils.kdtree import KDTree
    _b = bpy.data.objects.get(who + ".body"); _dg = bpy.context.evaluated_depsgraph_get(); _be = _b.evaluated_get(_dg); _bm = _be.to_mesh()
    _M = np.array(_b.matrix_world); _n = len(_bm.vertices)
    HV = np.zeros(_n * 3, np.float32); _bm.vertices.foreach_get("co", HV); HV = HV.reshape(-1, 3) @ _M[:3, :3].T + _M[:3, 3]
    HN = np.zeros(_n * 3, np.float32); _bm.vertices.foreach_get("normal", HN); HN = HN.reshape(-1, 3) @ _M[:3, :3].T; HN /= np.linalg.norm(HN, axis=1, keepdims=True) + 1e-9
    _be.to_mesh_clear(); hsel = np.where(np.linalg.norm(HV - C, axis=1) < Rs * 1.7)[0]
    hkd = KDTree(len(hsel))
    for j, i in enumerate(hsel): hkd.insert(HV[i], j)
    hkd.balance()
    def onhead(q, lift):   # nearest scalp/forehead point + its normal * lift (follows the real head, not a sphere)
        co, j, d = hkd.find(q); i = hsel[j]; return HV[i] + HN[i] * lift, HN[i]
    paths = []; radii = []
    TOP = float(os.environ.get("AHTOP", "0.07")); SIDE = float(os.environ.get("AHSIDE", "0.022")); RL = float(os.environ.get("AHR", "0.013"))
    for p in sel:
        n = (p - C) / np.linalg.norm(p - C); up = n @ U; fw = n @ F
        if up < float(os.environ.get("AHUPMIN", "0.35")): continue   # short tapered sides/back = the smooth cap only (anime draws them as one mass)
        L = SIDE + (TOP - SIDE) * np.clip((up - 0.15) / 0.55, 0, 1)          # long on top, short sides/back
        if fw < -0.3 and up < 0.5: L = min(L, SIDE * 0.9)                   # nape tapered
        t = (p - W); t -= (t @ n) * n
        if np.linalg.norm(t) < 1e-4: t = F - (F @ n) * n
        t /= np.linalg.norm(t)
        if fw > -0.1: t = t + 0.9 * (F - (F @ n) * n); t /= np.linalg.norm(t)   # top/front combed forward into a fringe
        k = 9; P = [p.copy()]; q = p.copy(); step = L / (k - 1)
        for i in range(1, k):
            f = i / (k - 1)
            q = q + step * t
            nq = (q - C) / np.linalg.norm(q - C); front = nq @ F
            lift = float(os.environ.get('AHLIFT','0.004')) + 0.003 * np.sin(np.pi * f)   # lie close to the head, lift a little mid-lock
            if front > 0.5 and (nq @ U) < 0.6: lift = 0.005 + 0.004 * f   # fringe rests near the brow (more lift read as a cap visor from below, r2 05b)
            q, nq = onhead(q, lift)
            t = t - (t @ nq) * nq; t /= np.linalg.norm(t) + 1e-9
            if front > 0.45: t = t - 0.35 * U * f; t /= np.linalg.norm(t)   # fringe tips fall down
            t += rng.normal(0, 0.025, 3); t /= np.linalg.norm(t)
            P.append(q.copy())
        P = np.array(P); f = np.linspace(0, 1, k)
        rr = RL * (0.6 + 0.4 * np.clip(up, 0, 1)) * (0.35 + 0.65 * np.minimum(f / 0.3, 1)) * (np.clip(1 - f, 0, 1) ** 0.75 + 0.06)   # thin root (buried), full at 30 %, pointed tip
        paths.append(P); radii.append(rr)
    V, Fc = _tubes(paths, radii)
    # base cap: his own scalp skin (body faces near the cut's roots) pushed out along the normals, closed into a thin shell
    from mathutils.kdtree import KDTree
    body = bpy.data.objects.get(who + ".body"); dg = bpy.context.evaluated_depsgraph_get(); be = body.evaluated_get(dg); bm_ = be.to_mesh()
    Mb = np.array(body.matrix_world); nv = len(bm_.vertices)
    bv = np.zeros(nv * 3, np.float32); bm_.vertices.foreach_get("co", bv); bv = bv.reshape(-1, 3) @ Mb[:3, :3].T + Mb[:3, 3]
    bn = np.zeros(nv * 3, np.float32); bm_.vertices.foreach_get("normal", bn); bn = bn.reshape(-1, 3) @ Mb[:3, :3].T; bn /= np.linalg.norm(bn, axis=1, keepdims=True) + 1e-9
    near = np.linalg.norm(bv - C, axis=1) < Rs * 1.6
    sub = R0[rng.choice(len(R0), min(20000, len(R0)), replace=False)]; kd = KDTree(len(sub))
    for i, q in enumerate(sub): kd.insert(q, i)
    kd.balance(); keep = np.zeros(nv, bool); dmax = float(os.environ.get("AHCAPD", "0.006"))
    for i in np.where(near)[0]:
        if kd.find(bv[i])[2] < dmax: keep[i] = True
    idx = -np.ones(nv, int); idx[keep] = np.arange(keep.sum())
    capF = [tuple(len(V) + idx[i] for i in p_.vertices) for p_ in bm_.polygons if all(keep[i] for i in p_.vertices)]
    off = float(os.environ.get("AHCAPOFF", "0.0045"))
    outer = bv[keep] + bn[keep] * off; inner = bv[keep] + bn[keep] * (off * 0.2); nC = len(outer); be.to_mesh_clear()
    V = np.vstack([V, outer, inner]); Fc = list(Fc) + capF + [tuple(i + nC for i in f_)[::-1] for f_ in capF]
    print("ANIMEHAIR cap verts", nC, "faces", len(capF))
    me = bpy.data.meshes.new(who + "_anime_hair"); me.from_pydata(V.tolist(), [], Fc); me.update(calc_edges=True)
    ob = bpy.data.objects.new(who + "_anime_hair", me); sc.collection.objects.link(ob)
    vx = float(os.environ.get("AHVOX", "0.0022"))
    rm = ob.modifiers.new("fuse", "REMESH"); rm.mode = "VOXEL"; rm.voxel_size = vx
    sm = ob.modifiers.new("soft", "SMOOTH"); sm.factor = 0.7; sm.iterations = int(os.environ.get("AHSM", "10"))
    print("ANIMEHAIR F", np.round(F,2), "U", np.round(U,2), "locks", len(paths), "verts", len(V), "R", round(Rs, 3))
    return ob
