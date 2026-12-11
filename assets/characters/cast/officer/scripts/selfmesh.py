"""Mesh-level confirmation of mocap.check's capsule self-intersection flags: for the flagged frames, how deep do the
vertices of the limb (hand / forearm / shin ...) go INSIDE the rest of the skinned body+clothes surface?
depth <= 1 cm = touching (skin / cloth contact, e.g. a hand resting on the thigh) ; > 1 cm = real penetration."""
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import mocap

LIMB_OF = {"l_hand": ("LeftHand",), "r_hand": ("RightHand",), "l_forearm": ("LeftForeArm", "lowerarm02.L"),
           "r_forearm": ("RightForeArm", "lowerarm02.R"), "l_shin": ("LeftLeg", "lowerleg02.L", "LeftFoot"),
           "r_shin": ("RightLeg", "lowerleg02.R", "RightFoot"), "l_thigh": ("LeftUpLeg", "upperleg02.L"),
           "r_thigh": ("RightUpLeg", "upperleg02.R"), "l_upperarm": ("LeftArm", "upperarm02.L"),
           "r_upperarm": ("RightArm", "upperarm02.R")}
ARM = {"l": ("LeftHand", "LeftForeArm", "lowerarm02.L", "LeftArm", "upperarm02.L"),
       "r": ("RightHand", "RightForeArm", "lowerarm02.R", "RightArm", "upperarm02.R")}


def _mesh(objs, rig):
    dg = bpy.context.evaluated_depsgraph_get()
    bones = set(rig.data.bones.keys())
    V, F, L, off = [], [], [], 0
    for o in objs:
        g = {x.index: x.name for x in o.vertex_groups if x.name in bones}
        e = o.evaluated_get(dg); me = e.to_mesh()
        n = len(me.vertices)
        co = np.empty(n * 3); me.vertices.foreach_get("co", co)
        mw = np.array(e.matrix_world)
        V.append(co.reshape(n, 3) @ mw[:3, :3].T + mw[:3, 3])
        for v in me.vertices:
            gs = [q for q in v.groups if q.group in g]
            L.append(g[max(gs, key=lambda q: q.weight).group] if gs else "?")
        for p in me.polygons:
            vs = list(p.vertices)
            for k in range(1, len(vs) - 1):
                F.append((vs[0] + off, vs[k] + off, vs[k + 1] + off))
        off += n
        e.to_mesh_clear()
    return np.concatenate(V), np.array(F), np.array(L, dtype=object)


def _is_hand_bone(name, side):
    return name.startswith(side + "Hand") or name.startswith("metacarpal") and name.endswith("." + side[0])


def depth(rig, frame, pair):
    """max depth (m) of limb a inside the body surface without limb a's own arm/leg chain"""
    a, b = pair.split(" x ")
    sc = bpy.context.scene
    sc.frame_set(frame)
    V, F, L = _mesh(mocap.body_meshes(rig), rig)
    sd = a[0]
    side = "Left" if sd == "l" else "Right"
    if "hand" in a or "forearm" in a or "upperarm" in a:
        own = set(ARM[sd]) | {n for n in set(L) if _is_hand_bone(n, side)}
    else:
        own = {n for n in set(L) if (side in n and ("Leg" in n or "Foot" in n)) or n.endswith(("." + side[0])) and
               n.startswith(("upperleg", "lowerleg", "toe", "pelvis"))}
    limb = set(LIMB_OF.get(a, ())) | ({n for n in set(L) if _is_hand_bone(n, side)} if "hand" in a else set())
    keepF = ~np.isin(L[F].astype(str), list(own)).any(1)
    if b in LIMB_OF and "hand" not in a and "forearm" not in a:
        # leg vs leg: only the surface of the OTHER limb (whole faces of it)
        keepF = np.isin(L[F].astype(str), list(LIMB_OF[b])).all(1)
    tree = BVHTree.FromPolygons([tuple(v) for v in V], [tuple(f) for f in F[keepF]], all_triangles=True)
    idx = np.nonzero(np.isin(L.astype(str), list(limb)))[0]
    worst = 0.0
    for i in idx:
        p = Vector(V[i])
        loc, nrm, _, dist = tree.find_nearest(p)
        if loc is not None and (p - loc).dot(nrm) < 0:
            worst = max(worst, dist)
    return worst


def confirm(rig, rep_self, max_frames=12):
    """{pair: (frames flagged by capsules, max mesh depth cm over up to max_frames of them)}"""
    out = {}
    for pair, (n, cap_cm, frames) in rep_self.items():
        fr = frames if len(frames) <= max_frames else [frames[int(i)] for i in np.linspace(0, len(frames) - 1, max_frames)]
        d = max(depth(rig, f, pair) for f in fr)
        out[pair] = (n, round(cap_cm, 1), round(d * 100, 2))
    return out


def deepest(rig, frame, pair):
    """(depth m, push vector) of limb a inside the rest of the body at frame"""
    a, b = pair.split(" x ")
    bpy.context.scene.frame_set(frame)
    V, F, L = _mesh(mocap.body_meshes(rig), rig)
    sd = a[0]; side = "Left" if sd == "l" else "Right"
    own = set(ARM[sd]) | {n for n in set(L) if _is_hand_bone(n, side)}
    limb = set(LIMB_OF.get(a, ())) | ({n for n in set(L) if _is_hand_bone(n, side)} if "hand" in a else set())
    keepF = ~np.isin(L[F].astype(str), list(own)).any(1)
    tree = BVHTree.FromPolygons([tuple(v) for v in V], [tuple(f) for f in F[keepF]], all_triangles=True)
    best, push = 0.0, Vector((0, 0, 0))
    for i in np.nonzero(np.isin(L.astype(str), list(limb)))[0]:
        p = Vector(V[i])
        loc, nrm, _, dist = tree.find_nearest(p)
        if loc is not None and (p - loc).dot(nrm) < 0 and dist > best:
            best, push = dist, nrm.normalized() * dist
    return best, push


def fix_arm_contacts(rig, res, margin=0.004, max_iter=2):
    """hands / forearms that sink into the thighs or torso (capsule-flagged frames, confirmed on the mesh) are moved
    out along the surface normal by the depth (+margin) with arm IK - a hand RESTS ON the thigh, never inside it"""
    import mocap as mc
    from scipy.ndimage import gaussian_filter1d, maximum_filter1d
    T = res.T
    done = 0.0
    for it in range(max_iter):
        P = mc.target_fk(T, res.M, res.hips)
        rad = res.rad or mc.capsule_radii(T)
        pen = mc.self_collisions(T, P, rad)
        F = len(res.M)
        lift = {"l": np.zeros((F, 3)), "r": np.zeros((F, 3))}
        any_ = False
        for (a, b), v in pen.items():
            if not (a.startswith(("l_hand", "r_hand", "l_forearm", "r_forearm"))) or b.startswith(a[:2]) and "hand" in b:
                continue
            frames = np.nonzero(v > 0.01)[0]
            for k in frames[::2]:
                d, push = deepest(rig, res.frames[0] + int(k), f"{a} x {b}")
                if 0.002 < d < 0.08:      # deeper = the source pose itself is wrong for this body: leave it flagged
                    vec = np.array(push) * (1 + margin / max(d, 1e-4))
                    if np.linalg.norm(vec) > np.linalg.norm(lift[a[0]][k]):
                        lift[a[0]][k] = vec
                        any_ = True
        if not any_:
            break
        for sd, side in (("l", "Left"), ("r", "Right")):
            L = lift[sd]
            if not L.any():
                continue
            mag = np.linalg.norm(L, axis=1)
            # fill skipped frames + ease in/out
            for i in range(3):
                L[:, i] = np.maximum(gaussian_filter1d(maximum_filter1d(L[:, i], 5), 2.0), L[:, i]) if L[:, i].max() > 0 else \
                    np.minimum(gaussian_filter1d(-maximum_filter1d(-L[:, i], 5) * -1, 2.0), L[:, i])
            tgt = P[:, T.map[side + "Hand"]] + L
            res.M = mc.arm_ik(T, res.M, res.hips, side, tgt, P)
            P = mc.target_fk(T, res.M, res.hips)
            done = max(done, float(mag.max()))
        old = rig.animation_data.action
        res.action = mc.write_action(T, res.M, res.hips, res.frames[0], old.name)
        if old != res.action:
            bpy.data.actions.remove(old)
    return done
