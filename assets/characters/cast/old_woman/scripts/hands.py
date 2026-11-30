"""Hand poses + AUTO-GRIP for the old woman (UPDATES 2026-11-29 "HOW TO MAKE HANDS ACTUALLY HOLD THINGS").
    import hands
    hands.pose(rig, "Right", "fist")                 # relaxed | fist | point
    hands.autogrip(rig, "Right", obj)                # curl every finger joint until it touches obj (<= 2 mm), thumb too
    hands.palm_frame(rig, "Right")                   # (palm centre on the skin, palm normal, finger dir, thumb-side axis)
MakeHuman fingers: +local X curls toward the palm. Palm normal = +X (left hand) / -X (right hand) of the hand bone."""
import math
import numpy as np
import bpy
from mathutils import Vector, Quaternion, Matrix
from mathutils.bvhtree import BVHTree

FINGERS = ("Index", "Middle", "Ring", "Pinky", "Thumb")
# measured on this rig: fingers curl to the palm with +local X; the thumb's first joint opposes (swings in front
# of the palm toward the pinky) about +local Z, its 2nd/3rd joints curl with +X like the fingers
THUMB_AX = {1: (0.0, 0.0, 1.0), 2: (1.0, 0.0, 0.0), 3: (1.0, 0.0, 0.0)}


def axis(F, k):
    return THUMB_AX[k] if F == "Thumb" else (1.0, 0.0, 0.0)
POSES = {
    "shake": {"Index": (int(__import__("os").environ.get("HS_CURL", "50")), 45, 20), "Middle": (int(__import__("os").environ.get("HS_CURL", "50")) + 2, 45, 20),
              "Ring": (int(__import__("os").environ.get("HS_CURL", "50")) + 5, 45, 20), "Pinky": (int(__import__("os").environ.get("HS_CURL", "50")) + 8, 45, 20), "Thumb": (5, 5, 5)},
    "flat": {"Index": (0, 0, 0), "Middle": (0, 0, 0), "Ring": (0, 0, 0), "Pinky": (0, 0, 0), "Thumb": (0, 0, 0)},
    "relaxed": {"Index": (8, 14, 10), "Middle": (11, 17, 12), "Ring": (14, 20, 14), "Pinky": (18, 24, 16), "Thumb": (10, 10, 8)},
    "fist": {"Index": (72, 80, 40), "Middle": (74, 80, 40), "Ring": (74, 80, 40), "Pinky": (74, 80, 40), "Thumb": (50, 30, 35)},
    "point": {"Index": (0, 3, 2), "Middle": (74, 80, 40), "Ring": (74, 80, 40), "Pinky": (74, 80, 40), "Thumb": (45, 25, 25)},
}


def pose(rig, side, name):
    for F, angs in POSES[name].items():
        for k, a in zip((1, 2, 3), angs):
            pb = rig.pose.bones.get(f"{side}Hand{F}{k}")
            if pb is None:
                continue
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = Quaternion(axis(F, k), math.radians(a))
    bpy.context.view_layer.update()


def palm_frame(rig, side, depth=0.04, grip=False):
    """(centre, palm normal, finger direction, lateral) from the real finger geometry: finger dir = Middle1 head ->
    Middle3 tail, palm normal = curl axis (Middle1 local +X) x finger dir (the way the fingers actually close).
    centre = mid-palm, or the finger crease (Middle1 head) when grip=True"""
    mw = rig.matrix_world
    hb = rig.pose.bones[side + "Hand"]
    m1 = rig.pose.bones[side + "HandMiddle1"]; m3 = rig.pose.bones[side + "HandMiddle3"]
    h0 = mw @ hb.head
    k = mw @ m1.head
    fdir = ((mw @ m3.tail) - k).normalized()
    ax = ((mw @ m1.matrix).to_3x3() @ Vector((1, 0, 0))).normalized()
    n = ax.cross(fdir).normalized()
    c = k if grip else (h0 + k) / 2
    # the centre sits inside the hand: move it to the palm skin side by ~1 cm
    c = c + n * 0.0
    lat = n.cross(fdir).normalized()
    return c, n, fdir, lat


def _finger_verts(body, rig, side):
    """vertex indices per finger bone (strongest weight) of the body mesh"""
    names = {f"{side}Hand{F}{k}" for F in FINGERS for k in (1, 2, 3)}
    gi = {g.index: g.name for g in body.vertex_groups if g.name in names}
    out = {}
    for v in body.data.vertices:
        gs = [g for g in v.groups if g.group in gi and g.weight > 0.4]
        if gs:
            out.setdefault(gi[max(gs, key=lambda g: g.weight).group], []).append(v.index)
    return out


def _eval_body(body):
    """evaluated world coordinates of the body, indexed like mesh.vertices (masks disabled for the lookup)"""
    masks = [m for m in body.modifiers if m.type == 'MASK' and m.show_viewport]
    for m in masks:
        m.show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get()
    e = body.evaluated_get(dg)
    me = e.to_mesh()
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    mw = np.array(e.matrix_world)
    co = co @ mw[:3, :3].T + mw[:3, 3]
    e.to_mesh_clear()
    for m in masks:
        m.show_viewport = True
    return co


def obj_bvh(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    V, P, off = [], [], 0
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh()
        mw = e.matrix_world
        V += [tuple(mw @ v.co) for v in me.vertices]
        P += [tuple(i + off for i in p.vertices) for p in me.polygons]
        off += len(me.vertices)
        e.to_mesh_clear()
    return BVHTree.FromPolygons(V, P, all_triangles=False)


def _signed_min(tree, pts):
    best = 9.0
    for p in pts:
        loc, nrm, _, d = tree.find_nearest(Vector(p))
        if loc is None:
            continue
        s = d if (Vector(p) - loc).dot(nrm) >= 0 else -d
        best = min(best, s)
    return best


def autogrip(rig, side, objs, touch=0.002, step=2.0, max_deg=(74, 82, 45), thumb_max=(50, 40, 40), start=None, body=None):
    """curl each finger joint (proximal -> distal) toward the palm a few degrees at a time and stop it the moment the
    skin of that finger segment (and its children) comes within `touch` of the object; never goes inside.
    Returns {bone: (deg, gap_mm)}"""
    body = body or bpy.data.objects["OldWoman"]
    objs = objs if isinstance(objs, (list, tuple)) else [objs]
    tree = obj_bvh(objs)
    fv = _finger_verts(body, rig, side)
    pose(rig, side, start or "relaxed")
    out = {}
    RATIO = (1.0, 1.15, 0.8)
    for F in FINGERS:
        lim = thumb_max if F == "Thumb" else max_deg
        bones = [f"{side}Hand{F}{k}" for k in (1, 2, 3)]
        pbs = [rig.pose.bones.get(b) for b in bones]
        if any(p is None for p in pbs):
            continue
        axs = [axis(F, k) for k in (1, 2, 3)]
        segs = [fv.get(b, []) for b in bones]
        angs = [math.degrees(2 * math.acos(max(-1, min(1, p.rotation_quaternion.w)))) for p in pbs]
        done = [False, False, False]

        def setp():
            for p, ax, an in zip(pbs, axs, angs):
                p.rotation_quaternion = Quaternion(ax, math.radians(an))
            bpy.context.view_layer.update()

        def gaps():
            co = _eval_body(body)
            return [_signed_min(tree, co[sg[::2]]) if sg else 9.0 for sg in segs]
        for _ in range(80):
            g = gaps()
            for k in range(3):
                # a joint stops when its own phalanx or anything beyond it touches
                if min(g[k:]) <= touch or angs[k] >= lim[k]:
                    done[k] = True
            if all(done):
                break
            for k in range(3):
                if not done[k]:
                    angs[k] = min(lim[k], angs[k] + step * RATIO[k])
            setp()
        # never inside: back off distal-first
        for k in (2, 1, 0):
            while angs[k] > 0 and min(gaps()[k:]) < 0.0:
                angs[k] -= 1.0; setp()
        g = gaps()
        for k in range(3):
            out[bones[k]] = [round(angs[k], 1), round(g[k] * 1000, 1)]
    return out


def hand_gap(rig, side, objs, body=None):
    """min signed distance (mm) of the whole hand skin to the objects (<0 = inside)"""
    body = body or bpy.data.objects["OldWoman"]
    tree = obj_bvh(objs if isinstance(objs, (list, tuple)) else [objs])
    names = {side + "Hand"} | {f"{side}Hand{F}{k}" for F in FINGERS for k in (1, 2, 3)}
    gi = {g.index for g in body.vertex_groups if g.name in names or g.name.startswith("metacarpal") and g.name.endswith(side[0])}
    idx = [v.index for v in body.data.vertices if any(g.group in gi and g.weight > 0.4 for g in v.groups)]
    co = _eval_body(body)
    return _signed_min(tree, co[idx]) * 1000
