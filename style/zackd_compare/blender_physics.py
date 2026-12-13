"""Physical checks for the Zack D comparison scan, measured inside the .blend (Blender 4.2+).

  blender -b croc_short/scene.blend --python style/zackd_compare/blender_physics.py -- \
      --out croc_short/zackd_compare/physics.json --tags croc_short/zackd_tags.json [--step 1] [--slowmo 1.0]

Writes physics.json with pass/fail per category and frame ranges, which scan.py report merges:
  stance_balance     centre of mass over the support (feet, or whatever the body rests on) when standing still
  pressure_contact   feet planted (no floating, sinking or sliding); hands resting on things touch (no 1-3 cm hover)
  hands_holding      held objects (Child Of / bone parent): skin 0-3 mm from the object, at least 2 fingers
                     (or palm + finger) touching, thumb opposing or palm underneath carrying it
  physics_motion     things in the air fall with gravity (9.81 m/s^2 x slowmo^2), nothing floats at rest,
                     centre of mass doesn't snap
  no_intersections   fingers inside held objects, feet in the floor, hands inside surfaces
  no_motion_blur     render motion blur switched on
  faces_expression   EXPRESSIONS ON HIGH: on every emotional beat in tags.json ("emotion": "fear" etc.)
                     the main face shape keys reach --expr-min (default 0.8)
  physical_plausibility  anything that would look weird, random or wrong to a viewer:
                     - a fist or gripping hand held out (or punching) at nothing: no target within --reach-cm
                     - an open hand reaching / pointing at nothing in the scene
                     - a body or object hanging in mid-air touching nothing and not falling
                     - a body carried by someone (hands, jaws, back) that only touches one side (nothing clamps
                       or carries it) or stays stiff and level instead of hanging/sagging with gravity
                     - one character passing into another (teeth through a body, a hand through a torso)
                     - knees bending backwards
  subject_clarity    writes a silhouette mask of every character every --mask-every frames (subjects/), so
                     scan.py report can measure whether the lighting separates the main subjects from the background

Frame numbers in tags.json are the numbers on the scan sheets. If you scanned an .mp4 (frames start at 1)
pass --tag-offset <scene start frame - 1>.
"""
import bpy, json, math, os, re, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

# ---------------------------------------------------------------- args
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
import argparse
ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--blend", help="open this file first (when run as a bpy module instead of inside Blender)")
ap.add_argument("--tags")
ap.add_argument("--tag-offset", type=int, default=0)
ap.add_argument("--start", type=int)
ap.add_argument("--end", type=int)
ap.add_argument("--step", type=int, default=1)
ap.add_argument("--slowmo", type=float, default=1.0, help="playback speed of the action (0.5 = half speed)")
ap.add_argument("--chars", help="comma list of armature names (default: every armature that deforms a mesh)")
ap.add_argument("--ground-z", type=float, default=None, help="use a flat floor at this height instead of ray casts")
ap.add_argument("--contact-mm", type=float, default=3.0)
ap.add_argument("--feet-cm", type=float, default=1.0)
ap.add_argument("--support-margin", type=float, default=0.05)
ap.add_argument("--expr-min", type=float, default=0.8)
ap.add_argument("--reach-cm", type=float, default=8.0, help="a fist/grip held out must have a target this close")
ap.add_argument("--mask-every", type=int, default=6, help="write subject masks every N frames (0 = never)")
A = ap.parse_args(argv)
if A.blend:
    bpy.ops.wm.open_mainfile(filepath=A.blend)

scene = bpy.context.scene
fps = scene.render.fps / (scene.render.fps_base or 1)
dt = A.step / fps
F0 = A.start if A.start is not None else scene.frame_start
F1 = A.end if A.end is not None else scene.frame_end
if F1 <= F0 and A.start is None and A.end is None:
    # a file saved with no frame range: use the characters' animation
    rng = [ob.animation_data.action.frame_range for ob in scene.objects
           if ob.type == "ARMATURE" and ob.animation_data and ob.animation_data.action]
    if rng:
        F0, F1 = int(min(r[0] for r in rng)), int(max(r[1] for r in rng))
        print(f"scene frame range is empty - using the animation's frames {F0}-{F1}")
FRAMES = list(range(F0, F1 + 1, A.step))
CONTACT = A.contact_mm / 1000.0
FEET = A.feet_cm / 100.0
G = 9.81 * A.slowmo ** 2

RESULT = {c: {"frames_checked": 0, "failures": [], "warnings": []} for c in
          ["stance_balance", "pressure_contact", "hands_holding", "physics_motion", "no_intersections",
           "no_motion_blur", "faces_expression", "physical_plausibility"]}
ISSUES = {}   # (cat, level, key) -> {"frames": [], "problem": str, "worst": float}


def issue(cat, level, key, frame, problem, worst=0.0):
    k = (cat, level, key)
    d = ISSUES.setdefault(k, {"frames": [], "problem": problem, "worst": worst})
    d["frames"].append(frame)
    if abs(worst) >= abs(d["worst"]):
        d["worst"], d["problem"] = worst, problem


# ---------------------------------------------------------------- name parsing
FINGERS = ["thumb", "index", "middle", "ring", "pinky"]


def side_of(name):
    n = name.lower()
    t = re.split(r"[^a-z0-9]+", n)
    if "right" in n or "r" in t or n.endswith(("_r", ".r")):
        return "R"
    if "left" in n or "l" in t or n.endswith(("_l", ".l")):
        return "L"
    return None


def classify(name):
    """-> (part, side, finger) part in palm/finger/foot/pelvis/None"""
    n = name.lower()
    s = side_of(name)
    for i, f in enumerate(FINGERS):
        if f in n or (f == "pinky" and ("little" in n or "pinkie" in n)):
            return "finger", s, f
    m = re.search(r"finger\s*(\d)", n)          # Rocketbox / Biped: Finger0x = thumb ... Finger4x = pinky
    if m and int(m.group(1)) < 5:
        return "finger", s, FINGERS[int(m.group(1))]
    if "hand" in n or "palm" in n or "wrist" in n:
        return "palm", s, None
    if "foot" in n or "toe" in n or "ball" in n or "heel" in n:
        return "foot", s, None
    if "pelvis" in n or "hip" in n or "thigh" in n or "butt" in n or "glute" in n:
        return "pelvis", s, None
    return None, s, None


# ---------------------------------------------------------------- scene discovery
def deforming_meshes(arm):
    out = []
    for o in scene.objects:
        if o.type != "MESH":
            continue
        for m in o.modifiers:
            if m.type == "ARMATURE" and m.object == arm:
                out.append(o)
                break
    return out


chars = []
names = set(A.chars.split(",")) if A.chars else None
for o in scene.objects:
    if o.type == "ARMATURE" and (names is None or o.name in names):
        meshes = deforming_meshes(o)
        if not meshes:
            continue
        def mesh_parts(m):
            groups = {}
            for vg in m.vertex_groups:
                part, s, f = classify(vg.name)
                if part:
                    groups[vg.index] = (part, s, f)
            idx, w = {}, {}
            for v in m.data.vertices:
                for g in v.groups:
                    if g.group in groups and g.weight > 0.5 and g.weight > w.get(v.index, 0):
                        w[v.index] = g.weight
                        idx[v.index] = groups[g.group]
            sel = {}
            for vi, key in idx.items():
                sel.setdefault(key, []).append(vi)
            return sel
        mparts = {m.name: mesh_parts(m) for m in meshes}
        # the skin: the mesh that covers the most body parts (clothes or shoes can have more vertices)
        body = max(meshes, key=lambda m: (len({k[0] for k in mparts[m.name]}), len(m.data.vertices)))
        # every visible mesh counts for touching things: shoes are what reach the floor, gloves what hold
        vis = [m for m in meshes if not m.hide_render]
        if body not in vis:
            vis.insert(0, body)
        vis.remove(body)
        vis.insert(0, body)
        sel, off = {}, 0
        for m in vis:
            for k, v in mparts[m.name].items():
                sel.setdefault(k, []).extend(i + off for i in v)
            off += len(m.data.vertices)
        faces = [m for m in meshes if m.data.shape_keys]
        chars.append({"arm": o, "body": body, "meshes": meshes, "vis": vis, "nbody": len(body.data.vertices),
                      "parts": {k: np.array(v) for k, v in sel.items()}, "faces": faces, "name": o.name})
char_objs = {m.name for c in chars for m in c["meshes"]} | {c["arm"].name for c in chars}


# ---------------------------------------------------------------- bones (for poses: fists, reaches, knees)
def _depth(b):
    n = 0
    while b.parent is not None:
        b, n = b.parent, n + 1
    return n


def _chain_up(bone, keys, avoid=()):
    """topmost of the unbroken run of ancestors (starting at the parent) whose names contain one of keys"""
    b, top = bone.parent, None
    while b is not None:
        n = b.name.lower()
        if any(k in n for k in keys) and not any(a in n for a in avoid):
            top, b = b, b.parent
        else:
            break
    return top


def bone_info(arm):
    bones = [b for b in arm.data.bones if b.use_deform] or list(arm.data.bones)
    info = {"hand": {}, "fingers": {"L": {}, "R": {}}, "elbow": {}, "shoulder": {}, "foot": {}, "knee": {}, "hip": {}, "toe": {}}
    for b in sorted(bones, key=_depth):
        part, s, f = classify(b.name)
        n = b.name.lower()
        if s is None:
            continue
        if part == "finger" and f != "thumb":
            info["fingers"][s].setdefault(f, []).append(b.name)
        elif part == "palm" and "hand" in n and s not in info["hand"]:
            info["hand"][s] = b.name
        elif part == "foot" and "foot" in n and s not in info["foot"]:
            info["foot"][s] = b.name
    for s, hn in info["hand"].items():
        hb = arm.data.bones[hn]
        fore = _chain_up(hb, ["fore", "lower", "elbow"]) or hb.parent
        if fore is None:
            continue
        upper = _chain_up(fore, ["upper", "arm"], ("fore", "lower", "shoulder", "clav")) or fore.parent
        if upper is None:
            continue
        info["elbow"][s], info["shoulder"][s] = fore.name, upper.name
    for s, fn in info["foot"].items():
        fb = arm.data.bones[fn]
        shin = _chain_up(fb, ["shin", "calf", "knee", "leg", "lower"], ("up", "thigh")) or fb.parent
        if shin is None:
            continue
        thigh = _chain_up(shin, ["thigh", "upleg", "up_leg", "upperleg", "upper_leg"]) or shin.parent
        if thigh is None:
            continue
        info["knee"][s], info["hip"][s] = shin.name, thigh.name
        toes = [ch for ch in fb.children if ch.use_deform and any(k in ch.name.lower() for k in ("toe", "ball"))]
        if toes:
            info["toe"][s] = toes[0].name
    for s in ("L", "R"):
        for f in list(info["fingers"][s]):
            if len(info["fingers"][s][f]) < 2:
                del info["fingers"][s][f]
    return info


for c in chars:
    c["bones"] = bone_info(c["arm"])
    c["pose_bones"] = [b.name for b in c["arm"].data.bones if b.use_deform and b.parent is not None]


def bhead(c, n):
    return np.array(c["arm"].matrix_world @ c["arm"].pose.bones[n].head)


def btail(c, n):
    return np.array(c["arm"].matrix_world @ c["arm"].pose.bones[n].tail)


def rest_vec(c, n, tail=False):
    """a bone's rest direction (head->tail) in world space, armature as placed"""
    b = c["arm"].data.bones[n]
    M = c["arm"].matrix_world.to_3x3()
    return np.array(M @ (b.tail_local - b.head_local))


def pitch(v):
    """angle of a vector above the horizontal, degrees"""
    v = np.asarray(v, float)
    return float(np.degrees(np.arctan2(v[2], np.linalg.norm(v[:2]) + 1e-9)))


def foot_pose(c, s):
    """(heel raise deg, toe bend up deg, sideways roll deg) compared with the rest pose; None if no foot bone"""
    b_ = c["bones"]
    if s not in b_["foot"]:
        return None
    fn = b_["foot"][s]
    pb = c["arm"].pose.bones[fn]
    M = c["arm"].matrix_world
    fv = np.array(M.to_3x3() @ (pb.tail - pb.head))
    heel = pitch(rest_vec(c, fn)) - pitch(fv)            # + = heel up, toes pointing down
    side = np.array((M.to_3x3() @ pb.matrix.to_3x3()).col[0])
    rside = np.array(M.to_3x3() @ c["arm"].data.bones[fn].matrix_local.to_3x3().col[0])
    roll = abs(pitch(side)) - abs(pitch(rside))         # foot tipped onto its edge
    toe = 0.0
    if s in b_["toe"]:
        tn = b_["toe"][s]
        tpb = c["arm"].pose.bones[tn]
        tv = np.array(M.to_3x3() @ (tpb.tail - tpb.head))
        # how much more the toes point up from the foot than in the rest pose
        toe = (pitch(tv) - pitch(fv)) - (pitch(rest_vec(c, tn)) - pitch(rest_vec(c, fn)))
    return heel, toe, roll


def ang(u, v):
    nu, nv = np.linalg.norm(u), np.linalg.norm(v)
    if nu < 1e-6 or nv < 1e-6:
        return 0.0
    return math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(u, v) / (nu * nv))))))


def finger_curl(c, s):
    """median bend (degrees) of the four fingers from the hand line: ~40 relaxed, ~150+ gripping, ~250 fist"""
    hb = c["bones"]["hand"].get(s)
    fing = c["bones"]["fingers"][s]
    if hb is None or not fing:
        return None
    hd = btail(c, hb) - bhead(c, hb)
    tot = []
    for f, names in fing.items():
        prev, t = hd, 0.0
        for n in names:
            d = btail(c, n) - bhead(c, n)
            t += ang(prev, d)
            prev = d
        tot.append(t)
    return float(np.median(tot))


def arm_pose(c, s):
    """-> (extension 0..1, wrist, shoulder, direction) ; extension 1 = arm dead straight"""
    b = c["bones"]
    if s not in b["shoulder"] or s not in b["hand"]:
        return None
    sh, el, wr = bhead(c, b["shoulder"][s]), bhead(c, b["elbow"][s]), bhead(c, b["hand"][s])
    L = np.linalg.norm(el - sh) + np.linalg.norm(wr - el)
    if L < 1e-4:
        return None
    return float(np.linalg.norm(wr - sh) / L), wr, sh, (wr - sh) / (np.linalg.norm(wr - sh) + 1e-9)


def local_rots(c):
    pb = c["arm"].pose.bones
    out = []
    for n in c["pose_bones"]:
        p = pb[n]
        out.append(np.array((p.parent.matrix.inverted() @ p.matrix).to_quaternion()))
    return np.array(out) if out else np.zeros((0, 4))


def held_by(o):
    """-> list of (armature, bone_name) currently holding o"""
    out = []
    for c in o.constraints:
        if c.type == "CHILD_OF" and not c.mute and c.influence > 0.5 and c.target is not None \
                and c.target.type == "ARMATURE" and c.subtarget:
            out.append((c.target, c.subtarget))
    if o.parent is not None and o.parent_type == "BONE" and o.parent_bone:
        out.append((o.parent, o.parent_bone))
    return out


props = [o for o in scene.objects if o.type == "MESH" and o.name not in char_objs and not o.hide_render]


# ---------------------------------------------------------------- geometry helpers
def char_verts(c, dg):
    """all visible meshes of a character, skin first; tris are the skin's (for the centre of mass)"""
    cos, tris = [], None
    for i, m in enumerate(c["vis"]):
        co, t = world_verts(m, dg)
        cos.append(co)
        if i == 0:
            tris = t
    return np.concatenate(cos), tris


def world_verts(o, dg):
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    M = np.array(ev.matrix_world)
    co = co @ M[:3, :3].T + M[:3, 3]
    me.calc_loop_triangles()
    tris = [tuple(t.vertices) for t in me.loop_triangles]
    ev.to_mesh_clear()
    return co, tris


_bvh_cache = {}


def bvh_of(o, dg):
    ev = o.evaluated_get(dg)
    key = (o.name, tuple(round(x, 5) for row in ev.matrix_world for x in row))
    static = not (o.data.shape_keys or any(m.type in {"ARMATURE", "CLOTH", "SOFT_BODY", "OCEAN", "FLUID", "DYNAMIC_PAINT", "WAVE"} for m in o.modifiers))
    if static and key in _bvh_cache:
        return _bvh_cache[key]
    co, tris = world_verts(o, dg)
    if not tris:
        return None
    b = (BVHTree.FromPolygons([Vector(v) for v in co], tris), co.min(0), co.max(0))
    if static:
        _bvh_cache[key] = b
    return b


def centre_of_mass(co, tris):
    """volume-weighted centre (signed tetrahedra); area-weighted if the mesh isn't closed enough.
    A plain vertex mean would be pulled toward the dense face and hands."""
    if not tris:
        return co.mean(0)
    t = np.array(tris)
    a, b, c = co[t[:, 0]], co[t[:, 1]], co[t[:, 2]]
    o = co.mean(0)
    vol = np.einsum("ij,ij->i", a - o, np.cross(b - o, c - o)) / 6.0
    V = vol.sum()
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    if abs(V) > 1e-4 and abs(V) > 0.2 * np.abs(vol).sum():
        return ((a + b + c + o) / 4 * vol[:, None]).sum(0) / V
    return ((a + b + c) / 3 * area[:, None]).sum(0) / (area.sum() + 1e-12)


def bbox_world(o):
    M = o.matrix_world
    pts = np.array([list(M @ Vector(c)) for c in o.bound_box])
    return pts.min(0), pts.max(0)


_DIRS = [Vector((0.0, 0.0, 1.0)), Vector((0.6, 0.48, -0.64)), Vector((-0.71, 0.55, 0.44))]


def inside(bvh, p):
    """majority vote of 3 rays: a ray from inside a closed mesh first hits a back face"""
    votes = 0
    for d in _DIRS:
        loc, nor, _, _ = bvh.ray_cast(p, d, 10.0)
        if loc is not None and nor.dot(d) > 0:
            votes += 1
    return votes >= 2


def signed_dists(points, bvh):
    """distance to the surface, negative inside (face-normal sign is unreliable at edges and corners)"""
    out = np.full(len(points), np.inf)
    for i, p in enumerate(points):
        v = Vector(p)
        loc, nor, _, d = bvh.find_nearest(v, 0.5)
        if loc is not None:
            out[i] = -d if (d < 0.05 and d > 1e-5 and inside(bvh, v)) else d
    return out


def nearest_surface(points, dg, exclude, reach=0.05):
    """min signed distance from points to any prop surface within reach, and which prop"""
    if len(points) == 0:
        return np.inf, None
    lo, hi = points.min(0) - reach, points.max(0) + reach
    best, who = np.inf, None
    for o in props:
        if o.name in exclude:
            continue
        a, b = bbox_world(o)
        if (a > hi).any() or (b < lo).any():
            continue
        bv = bvh_of(o, dg)
        if bv is None:
            continue
        sd = signed_dists(points, bv[0])
        m = sd[np.argmin(np.abs(sd))]
        if abs(m) < abs(best):
            best, who = m, o.name
    return best, who


def ground_below(p, dg, skip):
    if A.ground_z is not None:
        return A.ground_z
    origin = Vector((p[0], p[1], p[2] + 0.5))
    for _ in range(8):
        hit, loc, nor, _, obj, _ = scene.ray_cast(dg, origin, Vector((0, 0, -1)), distance=50)
        if not hit:
            return None
        if obj.name not in skip:
            return loc.z
        origin = loc + Vector((0, 0, -0.0005))
    return None


def hull(pts):
    pts = sorted(set(map(tuple, np.round(pts, 4))))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def dist_outside(poly, p):
    """0 if p inside the convex polygon, else distance to it"""
    if not poly:
        return np.inf
    if len(poly) == 1:
        return math.dist(poly[0], p)
    if len(poly) == 2:
        a, b = np.array(poly[0]), np.array(poly[1])
        t = np.clip(np.dot(p - a, b - a) / (np.dot(b - a, b - a) + 1e-9), 0, 1)
        return float(np.linalg.norm(p - (a + t * (b - a))))
    inside = all(((poly[(i + 1) % len(poly)][0] - poly[i][0]) * (p[1] - poly[i][1]) -
                  (poly[(i + 1) % len(poly)][1] - poly[i][1]) * (p[0] - poly[i][0])) >= 0 for i in range(len(poly)))
    if inside:
        return 0.0
    best = np.inf
    for i in range(len(poly)):
        a, b = np.array(poly[i]), np.array(poly[(i + 1) % len(poly)])
        t = np.clip(np.dot(p - a, b - a) / (np.dot(b - a, b - a) + 1e-9), 0, 1)
        best = min(best, float(np.linalg.norm(p - (a + t * (b - a)))))
    return best


# ---------------------------------------------------------------- expression keys (ARKit names)
EMOTIONS = {
    "fear": ["browinnerup", "eyewide", "jawopen", "mouthstretch"],
    "scared": ["browinnerup", "eyewide", "jawopen", "mouthstretch"],
    "shock": ["browinnerup", "browouterup", "eyewide", "jawopen"],
    "surprise": ["browinnerup", "browouterup", "eyewide", "jawopen"],
    "joy": ["mouthsmile", "cheeksquint", "eyesquint"],
    "happy": ["mouthsmile", "cheeksquint", "eyesquint"],
    "smile": ["mouthsmile", "cheeksquint"],
    "sad": ["browinnerup", "mouthfrown", "mouthlowerdown"],
    "anger": ["browdown", "nosesneer", "eyesquint", "jawforward"],
    "angry": ["browdown", "nosesneer", "eyesquint", "jawforward"],
    "disgust": ["nosesneer", "mouthupperup", "browdown"],
    "pain": ["browdown", "eyesquint", "mouthstretch", "nosesneer"],
}
EXPRESSIVE = sorted({k for v in EMOTIONS.values() for k in v})


def key_values(face_meshes):
    vals = {}
    for m in face_meshes:
        for kb in m.data.shape_keys.key_blocks[1:]:
            n = re.sub(r"[^a-z]", "", kb.name.lower())
            for base in EXPRESSIVE:
                if n.startswith(base) or n.endswith(base):
                    vals[base] = max(vals.get(base, 0.0), float(kb.value) if not kb.mute else 0.0)
    return vals


emo_segments = []
if A.tags and os.path.exists(A.tags):
    t = json.load(open(A.tags))
    for s in t.get("segments", t if isinstance(t, list) else []):
        if s.get("emotion"):
            a, b = (str(s["frames"]).split("-") + [None])[:2]
            a = int(a) + A.tag_offset
            b = (int(b) if b else int(a - A.tag_offset)) + A.tag_offset
            emo_segments.append({"frames": (a, b), "emotion": s["emotion"].lower(), "character": s.get("character"),
                                 "best": {}, "best_frame": {}})

# ---------------------------------------------------------------- other characters as targets / holders
char_mesh_names = {m.name for c in chars for m in c["meshes"]}


def char_geom(c, dg, cache):
    """BVH of all of a character's meshes this frame (teeth, eyes, clothes included)"""
    if c["name"] in cache:
        return cache[c["name"]]
    cos, tris, off = [], [], 0
    for m in c["meshes"]:
        if m.hide_render:
            continue
        co, tr = world_verts(m, dg)
        cos.append(co)
        tris += [(a + off, b + off, d + off) for a, b, d in tr]
        off += len(co)
    if not tris:
        cache[c["name"]] = None
        return None
    co = np.concatenate(cos)
    g = (BVHTree.FromPolygons(co.tolist(), tris), co.min(0), co.max(0))
    cache[c["name"]] = g
    return g


def targets(dg, cache, me, lo, hi):
    """(name, bvh, is_character) for every prop and other character whose box comes near lo..hi"""
    out = []
    for o in props:
        a, b = bbox_world(o)
        if (a > hi).any() or (b < lo).any():
            continue
        bv = bvh_of(o, dg)
        if bv is not None:
            out.append((o.name, bv[0], False))
    for c2 in chars:
        if c2 is me:
            continue
        g = char_geom(c2, dg, cache)
        if g is None or (g[1] > hi).any() or (g[2] < lo).any():
            continue
        out.append((c2["name"], g[0], True))
    return out


def nearest_target(points, dg, cache, me, reach):
    if len(points) == 0:
        return np.inf, None
    best, who = np.inf, None
    for name, bv, _ in targets(dg, cache, me, points.min(0) - reach, points.max(0) + reach):
        for p in points:
            loc, nor, _, d = bv.find_nearest(Vector(p), reach)
            if loc is not None and d < best:
                best, who = d, name
    return best, who


def aim_target(origin, direction, dg, skip, dist):
    """what an arm points at: (distance, name) of the first thing hit along it, or None"""
    o = Vector(origin) + Vector(direction) * 0.02
    d = Vector(direction)
    travelled = 0.0
    for _ in range(12):
        hit, loc, nor, _, obj, _ = scene.ray_cast(dg, o, d, distance=dist - travelled)
        if not hit:
            return None
        travelled += (loc - o).length
        if obj.name not in skip:
            return travelled, obj.name
        o = loc + d * 0.001
    return None


def contacts_with(points, dg, cache, me, tol=0.015, deep=0.02):
    """contact points of a body with props / other characters: [(point, holder surface normal, holder, is_char)],
    plus the deepest pass-through into another character {name: depth_m}"""
    lo, hi = points.min(0) - 0.05, points.max(0) + 0.05
    out, pen = [], {}
    for name, bv, is_char in targets(dg, cache, me, lo, hi):
        for p in points:
            v = Vector(p)
            loc, nor, _, d = bv.find_nearest(v, 0.3)
            if loc is None:
                continue
            if d <= tol:
                out.append((p, np.array(nor), name, is_char))
            if is_char and d > tol and inside(bv, v):
                pen[name] = max(pen.get(name, 0.0), d)
    return out, pen


def project_mask(c, dg, cache, cam, size):
    """silhouette of a character in the camera image (PIL 'L' image) and its mean depth"""
    from PIL import Image, ImageDraw
    w, h = size
    rx, ry = scene.render.resolution_x, scene.render.resolution_y
    P = np.array(cam.calc_matrix_camera(dg, x=rx, y=ry, scale_x=scene.render.pixel_aspect_x, scale_y=scene.render.pixel_aspect_y))
    V = np.array(cam.matrix_world.inverted())
    img = Image.new("L", (w, h), 0)
    dr = ImageDraw.Draw(img)
    depths = []
    for m in c["meshes"]:
        if m.hide_render:
            continue
        co, tris = world_verts(m, dg)
        hom = np.c_[co, np.ones(len(co))]
        vc = hom @ V.T
        cl = vc @ P.T
        z = -vc[:, 2]
        ok = z > 0.01
        x = (cl[:, 0] / np.where(ok, cl[:, 3], 1) + 1) / 2 * w
        y = (1 - (cl[:, 1] / np.where(ok, cl[:, 3], 1) + 1) / 2) * h
        depths.append(z[ok])
        for t in tris:
            if ok[t[0]] and ok[t[1]] and ok[t[2]]:
                xs = x[list(t)]
                ys = y[list(t)]
                if xs.max() < 0 or xs.min() > w or ys.max() < 0 or ys.min() > h:
                    continue
                dr.polygon([(xs[0], ys[0]), (xs[1], ys[1]), (xs[2], ys[2])], fill=255)
    dep = np.concatenate(depths) if depths else np.array([])
    return img, (float(np.median(dep)) if len(dep) else None)


big_scenery = set()
for o in props:
    a_, b_ = bbox_world(o)
    if np.linalg.norm(np.asarray(b_) - np.asarray(a_)) > 3.0:
        big_scenery.add(o.name)

SUBJECTS = {}
mask_dir = os.path.join(os.path.dirname(os.path.abspath(A.out)), "subjects")

# ---------------------------------------------------------------- per-frame pass
if scene.render.use_motion_blur:
    issue("no_motion_blur", "fail", "render", F0, "Render motion blur is switched ON (Render Properties > Motion Blur) - the owner's rule is no motion blur")
RESULT["no_motion_blur"]["frames_checked"] = 1

track = {c["name"]: {"com": [], "foot": {"L": [], "R": []}, "supported": [], "imbal": [], "hover": [], "pl": []} for c in chars}
prop_track = {o.name: [] for o in props}
prop_touch = {}
for fi, f in enumerate(FRAMES):
    scene.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    gcache = {}
    for c in chars:
        T = track[c["name"]]
        co, tris = char_verts(c, dg)
        com = centre_of_mass(co[:c["nbody"]], tris)
        T["com"].append(com)
        skip = char_mesh_names        # the floor is never another character: being held is checked separately
        support_pts, feet_contact = [], False
        for s in ("L", "R"):
            fv = c["parts"].get(("foot", s, None))
            if fv is None or len(fv) == 0:
                T["foot"][s].append(None)
                continue
            pts = co[fv]
            low = pts[pts[:, 2] <= pts[:, 2].min() + 0.01]
            cen = low.mean(0)
            gz = ground_below(cen, dg, skip)
            if gz is None:
                T["foot"][s].append(None)
                continue
            h = float(pts[:, 2].min() - gz)
            T["foot"][s].append((cen.copy(), h))
            if -FEET <= h <= FEET:
                feet_contact = True
                support_pts += list(pts[pts[:, 2] <= gz + 0.02][:, :2])
            if h < -FEET:
                issue("pressure_contact", "fail", f"sink-{c['name']}-{s}", f, f"{c['name']} {s} foot sinks {-h * 100:.1f} cm into the ground", h)
                issue("no_intersections", "fail", f"sink-{c['name']}-{s}", f, f"{c['name']} {s} foot passes {-h * 100:.1f} cm into the ground", h)
        # other body parts resting on the ground (kneeling, sitting, lying)
        gz_c = ground_below(com, dg, skip)
        rest = co[:0]
        if gz_c is not None:
            rest = co[co[:, 2] <= gz_c + 0.02]
            if len(rest) >= min(20, max(3, 0.005 * len(co))):
                support_pts += list(rest[:, :2])
        # seated / hanging / leaning on props: pelvis or hands touching something
        pel = np.concatenate([v for k, v in c["parts"].items() if k[0] == "pelvis"] or [np.array([], int)])
        hands = {s: np.concatenate([v for k, v in c["parts"].items() if k[0] in ("palm", "finger") and k[1] == s] or [np.array([], int)]) for s in ("L", "R")}
        held_names = {o.name for o in props if any(arm == c["arm"] for arm, _ in held_by(o))}
        supported = False
        if len(pel):
            d, who = nearest_surface(co[pel[::4]], dg, held_names, 0.03)
            if abs(d) <= 0.01:
                supported = True
        hand_touch = {}
        for s in ("L", "R"):
            if len(hands[s]) == 0:
                continue
            d, who = nearest_surface(co[hands[s][::2]], dg, held_names, 0.04)
            hand_touch[s] = (d, who)
            if d <= 0.01 and not feet_contact:
                supported = True
            if d < -CONTACT:
                issue("no_intersections", "fail", f"handin-{c['name']}-{s}-{who}", f, f"{c['name']} {s} hand passes {-d * 1000:.0f} mm into {who}", d)
        T["hover"].append(hand_touch)
        T["supported"].append(supported)
        # stance: centre of mass over the support polygon
        if (feet_contact or support_pts) and not supported:
            poly = hull(np.array(support_pts)) if support_pts else []
            out = dist_outside(poly, com[:2]) - A.support_margin
            T["imbal"].append(out)
        else:
            T["imbal"].append(None)
        RESULT["stance_balance"]["frames_checked"] += 1
        RESULT["pressure_contact"]["frames_checked"] += 1
        # ---- physical plausibility: arms, support, pass-through, knees
        RESULT["physical_plausibility"]["frames_checked"] += 1
        on_ground = bool(feet_contact or len(rest) >= min(20, max(3, 0.005 * len(co))))
        rec = {"f": f, "com": com, "on_ground": on_ground, "supported_prop": supported, "arms": {}}
        for s in ("L", "R"):
            apose = arm_pose(c, s)
            if apose is None:
                continue
            ext, wr, sh, dirv = apose
            hv = hands[s]
            pts = co[hv[::3]] if len(hv) else wr[None]
            near, who = nearest_target(pts, dg, gcache, c, A.reach_cm / 100.0)
            a_ = {"ext": ext, "raised": bool(dirv[2] > -0.5), "curl": finger_curl(c, s), "wrist": wr, "near": near, "who": who}
            if ext >= 0.88 and a_["raised"]:
                a_["aim"] = aim_target(wr, dirv, dg, skip | {o.name for o in c["meshes"]}, 1.5)
            rec["arms"][s] = a_
        samp = co[::max(1, len(co) // 1500)]
        cts, pen = contacts_with(samp, dg, gcache, c)
        for other, depth in pen.items():
            if depth > 0.02:
                issue("physical_plausibility", "fail", f"pen-{c['name']}-{other}", f, f"{c['name']}'s body passes {depth * 100:.0f} cm into {other} (one goes through the other)", -depth)
                issue("no_intersections", "fail", f"pen-{c['name']}-{other}", f, f"{c['name']} passes {depth * 100:.0f} cm into {other}", -depth)
        # touching the ground itself or big scenery (a slope, a boulder) with any part counts as standing on it
        if not rec["on_ground"] and any(not ic and h in big_scenery for _, _, h, ic in cts):
            rec["on_ground"] = on_ground = True
        cts = [x for x in cts if x[3] or x[2] not in big_scenery]
        rec["contacts"] = [(p, n, h, ic) for p, n, h, ic in cts]
        if not on_ground:
            rec["rots"] = local_rots(c)
            # parts sticking out level from where the body is held, with nothing under them
            if cts:
                C = np.array([x[0] for x in cts])
                dd = np.linalg.norm(samp[:, None, :] - C[None, :, :], axis=2)
                j = dd.argmin(1)
                far = dd.min(1) > 0.25
                dz = samp[:, 2] - C[j, 2]
                dh = np.linalg.norm(samp[:, :2] - C[j, :2], axis=1)
                cant = far & (np.abs(dz) < dh)
                rec["cant_frac"] = float(cant.mean())
                rec["cant_slope"] = float(np.mean(dz[cant] / (dh[cant] + 1e-6))) if cant.any() else 0.0
        # knees: the knee must stay in front of the hip-ankle line (toward the toes)
        for s in ("L", "R"):
            b_ = c["bones"]
            if s not in b_["knee"] or s not in b_["foot"]:
                continue
            hp, kn, an, toe = bhead(c, b_["hip"][s]), bhead(c, b_["knee"][s]), bhead(c, b_["foot"][s]), btail(c, b_["foot"][s])
            ax = an - hp
            L2 = float(np.dot(ax, ax))
            if L2 < 1e-4:
                continue
            off = kn - (hp + np.clip(np.dot(kn - hp, ax) / L2, 0, 1) * ax)
            fwd = (toe - an) - np.dot(toe - an, ax) / L2 * ax
            if np.linalg.norm(fwd) < 0.3 * np.linalg.norm(toe - an):
                continue
            back = -float(np.dot(off, fwd / np.linalg.norm(fwd)))
            if back > 0.02:
                issue("physical_plausibility", "fail", f"knee-{c['name']}-{s}", f, f"{c['name']}'s {s} knee bends backwards ({back * 100:.0f} cm behind the hip-ankle line)", back)
        # feet: heel raise, toes bent up, foot rolled on its edge
        rec["feet"] = {}
        for s in ("L", "R"):
            fp = foot_pose(c, s)
            fs = T["foot"][s][-1] if T["foot"][s] else None
            if fp is not None:
                rec["feet"][s] = {"heel": fp[0], "toe": fp[1], "roll": fp[2], "down": bool(fs is not None and abs(fs[1]) <= max(FEET, 0.02))}
        # body line: ankles -> hips -> shoulders; a stiff straight body tipped over like a plank
        b_ = c["bones"]
        if all(s in b_["foot"] and s in b_["hip"] and s in b_["shoulder"] for s in ("L", "R")):
            an = (bhead(c, b_["foot"]["L"]) + bhead(c, b_["foot"]["R"])) / 2
            hp = (bhead(c, b_["hip"]["L"]) + bhead(c, b_["hip"]["R"])) / 2
            sh = (bhead(c, b_["shoulder"]["L"]) + bhead(c, b_["shoulder"]["R"])) / 2
            ln = sh - an
            L = float(np.linalg.norm(ln))
            if L > 0.3:
                u = ln / L
                hoff = hp - an - np.dot(hp - an, u) * u
                koff = 0.0
                for s in ("L", "R"):
                    if s in b_["knee"]:
                        kn = bhead(c, b_["knee"][s])
                        koff = max(koff, float(np.linalg.norm(kn - an - np.dot(kn - an, u) * u)))
                rec["line"] = {"tilt": float(np.degrees(np.arccos(np.clip(u[2], -1, 1)))), "hip_off": float(np.linalg.norm(hoff)),
                               "knee_off": koff, "dir": u[:2].tolist(), "hip_z": float(hp[2]), "low": float(np.mean([bhead(c, b_["knee"][s])[2] for s in ("L", "R") if s in b_["knee"]] or [hp[2]]))}
        T["pl"].append(rec)
        # expressions
        for seg in emo_segments:
            a, b = seg["frames"]
            if a <= f <= b and (not seg["character"] or seg["character"].lower() in c["name"].lower()) and c["faces"]:
                vals = key_values(c["faces"])
                keys = EMOTIONS.get(seg["emotion"], EXPRESSIVE)
                got = sorted((vals.get(k, 0.0) for k in keys if k in vals), reverse=True)
                if not vals:
                    seg["best"].setdefault(c["name"], None)
                    continue
                score = float(np.mean(got[:2])) if len(got) >= 2 else (got[0] if got else 0.0)
                prev = seg["best"].get(c["name"])
                if prev is None or score >= prev:
                    seg["best"][c["name"]] = score
                    seg["best_frame"][c["name"]] = (f, {k: round(vals.get(k, 0.0), 2) for k in keys if k in vals})
    # silhouettes of the characters for the lighting / subject clarity measure
    if A.mask_every and scene.camera and (f - F0) % A.mask_every == 0 and chars:
        rx, ry = scene.render.resolution_x, scene.render.resolution_y
        k = 480 / max(rx, ry)
        size = (max(1, round(rx * k)), max(1, round(ry * k)))
        ms = []
        for c in chars:
            img, dep = project_mask(c, dg, gcache, scene.camera, size)
            if dep is not None and np.asarray(img).mean() > 255 * 0.003:
                ms.append([c["name"], img, dep])
        ms.sort(key=lambda x: x[2])
        from PIL import ImageChops
        cover = None
        os.makedirs(mask_dir, exist_ok=True)
        lst = []
        for name, img, dep in ms:
            vis = img if cover is None else ImageChops.subtract(img, cover)
            cover = img if cover is None else ImageChops.lighter(cover, img)
            fn = f"f{f:05d}_{re.sub(r'[^A-Za-z0-9]+', '_', name)}.png"
            vis.save(os.path.join(mask_dir, fn))
            lst.append({"name": name, "file": "subjects/" + fn, "depth": round(dep, 3),
                        "area": round(float(np.asarray(vis).mean() / 255), 4)})
        SUBJECTS[str(f)] = lst
    # props moving through the air must be touching something (a hand, a holder) or falling
    for o in props:
        if held_by(o):
            continue
        a, b = bbox_world(o)
        if np.linalg.norm(b - a) > 2.0:
            continue
        bv = bvh_of(o, dg)
        touch = False
        if bv is not None:
            pco, _ = world_verts(o, dg)
            ps = pco[::max(1, len(pco) // 300)]
            for name, tb, _ in targets(dg, gcache, None, a - 0.02, b + 0.02):
                if name == o.name:
                    continue
                for p in ps:
                    loc, _, _, d = tb.find_nearest(Vector(p), 0.012)
                    if loc is not None:
                        touch = True
                        break
                if touch:
                    break
        prop_touch.setdefault(o.name, []).append(touch)
    # held objects
    for o in props:
        hb = held_by(o)
        ev = o.evaluated_get(dg)
        a, b = bbox_world(o)
        prop_track[o.name].append({"pos": np.array(ev.matrix_world.translation), "bottom": float(a[2]),
                                   "center": (a + b) / 2, "held": bool(hb)})
        for arm, bone in hb:
            c = next((x for x in chars if x["arm"] == arm), None)
            if c is None:
                continue
            RESULT["hands_holding"]["frames_checked"] += 1
            s = side_of(bone)
            bv = bvh_of(o, dg)
            if bv is None:
                continue
            co, _ = char_verts(c, dg)
            parts = {k: v for k, v in c["parts"].items() if k[0] in ("palm", "finger") and (s is None or k[1] == s)}
            if not parts:
                issue("hands_holding", "warn", f"nogroups-{c['name']}", f, f"{c['name']}: no hand/finger vertex groups found, can't measure the grip on {o.name}")
                continue
            touch, deepest, nearest, normals = {}, 0.0, np.inf, {}
            for k, vi in parts.items():
                sd = signed_dists(co[vi], bv[0])
                nearest = min(nearest, float(np.min(np.abs(sd))))
                deepest = min(deepest, float(sd.min()))
                hit = vi[np.abs(sd) <= CONTACT]
                if len(hit):
                    name = k[2] or "palm"
                    touch[name] = touch.get(name, 0) + len(hit)
                    nrm = []
                    for p in co[hit][:20]:
                        loc, nor, _, _ = bv[0].find_nearest(Vector(p), 0.1)
                        if nor is not None:
                            nrm.append(np.array(nor))
                    if nrm:
                        normals[name] = np.mean(nrm, 0)
            who = f"{c['name']} {s or ''} hand on {o.name}".replace("  ", " ")
            if nearest > CONTACT:
                issue("hands_holding", "fail", f"float-{who}", f, f"{who}: object floats - nearest skin {'over 500' if not np.isfinite(nearest) else f'{nearest * 1000:.0f}'} mm away (needs 0-{A.contact_mm:.0f} mm)", min(nearest, 9.9))
            if deepest < -CONTACT:
                issue("hands_holding", "fail", f"pen-{who}", f, f"{who}: fingers pass {-deepest * 1000:.0f} mm into the object", deepest)
                issue("no_intersections", "fail", f"pen-{who}", f, f"{who}: fingers pass {-deepest * 1000:.0f} mm into the object", deepest)
            fingers = [k for k in touch if k != "palm"]
            if nearest <= CONTACT and len(fingers) + (1 if "palm" in touch else 0) < 2:
                issue("hands_holding", "fail", f"weak-{who}", f, f"{who}: only {', '.join(touch) or 'nothing'} touches - a real grip has at least two fingers, or palm plus fingers, on it")
            if nearest <= CONTACT and fingers:
                opposed = False
                if "thumb" in normals:
                    others = [normals[k] for k in normals if k not in ("thumb",)]
                    for n2 in others:
                        cosang = float(np.dot(normals["thumb"], n2) / (np.linalg.norm(normals["thumb"]) * np.linalg.norm(n2) + 1e-9))
                        if cosang < -0.17:      # > ~100 degrees apart: pressing from opposite sides
                            opposed = True
                palm_under = "palm" in normals and normals["palm"][2] < -0.5   # object surface faces down onto the palm
                if not opposed and not palm_under:
                    issue("hands_holding", "fail", f"slip-{who}", f, f"{who}: nothing presses against the fingers from the other side (no thumb opposite, no palm underneath) - it would slip")

# ---------------------------------------------------------------- after the pass: motion-based checks
step_ok = max(1, round(8 * fps / 24 / A.step))
for c in chars:
    T = track[c["name"]]
    com = np.array(T["com"])
    # static imbalance
    run = []
    for i, f in enumerate(FRAMES):
        out = T["imbal"][i]
        speed = np.linalg.norm(com[i, :2] - com[i - 1, :2]) / dt if i else 0
        if out is not None and out > 0 and speed < 0.5:
            run.append((f, out))
        else:
            if len(run) >= step_ok:
                w = max(x[1] for x in run)
                for fr, _ in run:
                    issue("stance_balance", "fail", f"imbal-{c['name']}", fr,
                          f"{c['name']} leans with the centre of mass {w * 100:.0f} cm outside the feet while standing still - would fall over", w)
            run = []
    if len(run) >= step_ok:
        w = max(x[1] for x in run)
        for fr, _ in run:
            issue("stance_balance", "fail", f"imbal-{c['name']}", fr, f"{c['name']} leans with the centre of mass {w * 100:.0f} cm outside the feet while standing still - would fall over", w)
    # feet: floating while still, sliding while planted
    for s in ("L", "R"):
        seq = T["foot"][s]
        for i in range(1, len(seq)):
            if seq[i] is None or seq[i - 1] is None:
                continue
            (p0, h0), (p1, h1) = seq[i - 1], seq[i]
            v = np.linalg.norm(p1[:2] - p0[:2]) / dt
            vz = abs(p1[2] - p0[2]) / dt
            if FEET < h1 <= 0.04 and vz < 0.02 and v < 0.05:
                issue("pressure_contact", "fail", f"hover-{c['name']}-{s}", FRAMES[i], f"{c['name']} {s} foot hovers {h1 * 100:.1f} cm above the ground while standing (should be planted)", h1)
            if -FEET <= h1 <= FEET and -FEET <= h0 <= FEET and v > 0.30:
                issue("pressure_contact", "fail", f"slide-{c['name']}-{s}", FRAMES[i], f"{c['name']} {s} foot slides {v:.2f} m/s while planted on the ground", v)
    # hands hovering just above a surface for a while (should press or move away)
    for s in ("L", "R"):
        run = []
        for i, ht in enumerate(T["hover"]):
            d = ht.get(s, (np.inf, None))[0]
            if 0.005 < d < 0.03:
                run.append((FRAMES[i], d, ht[s][1]))
            else:
                if len(run) >= step_ok:
                    for fr, d2, who in run:
                        issue("pressure_contact", "warn", f"handhover-{c['name']}-{s}", fr, f"{c['name']} {s} hand hovers {d2 * 100:.1f} cm above {who} - if it rests there it should touch and press", d2)
                run = []
    # flight: centre of mass must fall with gravity
    free = [i for i in range(len(FRAMES)) if not T["supported"][i] and all(x[i] is None or x[i][1] > 0.03 for x in T["foot"].values())
            and T["imbal"][i] is None and not T["pl"][i]["contacts"] and not T["pl"][i]["on_ground"]]     # held/carried by someone is not flight
    segs, cur = [], []
    for i in free:
        if cur and i != cur[-1] + 1:
            segs.append(cur)
            cur = []
        cur.append(i)
    if cur:
        segs.append(cur)
    for sg in segs:
        if len(sg) < 5:
            continue
        t = np.array(sg) * dt
        z = com[sg, 2]
        acc = 2 * np.polyfit(t, z, 2)[0]
        if not (-1.35 * G <= acc <= -0.65 * G):
            issue("physics_motion", "fail", f"flight-{c['name']}-{sg[0]}", FRAMES[sg[0]],
                  f"{c['name']} is in the air but falls at {acc:.1f} m/s^2 instead of about {-G:.1f} (gravity{' x slowmo' if A.slowmo != 1 else ''})", acc)
            for i in sg[1:]:
                issue("physics_motion", "fail", f"flight-{c['name']}-{sg[0]}", FRAMES[i], f"{c['name']} is in the air but falls at {acc:.1f} m/s^2 instead of about {-G:.1f}", acc)
    # snaps
    if len(com) >= 3:
        a = np.linalg.norm(np.diff(com, 2, axis=0), axis=1) / dt ** 2
        for i, v in enumerate(a):
            if v > 25:
                issue("physics_motion", "warn", f"snap-{c['name']}", FRAMES[i + 1], f"{c['name']}'s whole body jerks ({v:.0f} m/s^2) - a pop or a hard cut in the animation?", v)
RESULT["physics_motion"]["frames_checked"] = len(FRAMES)
RESULT["no_intersections"]["frames_checked"] = len(FRAMES)


# ---------------------------------------------------------------- physical plausibility (after the pass)
CLOSED = 140.0          # median finger bend in degrees: above this the hand is a fist or a grip


def runs(flags):
    """consecutive True stretches -> list of index lists"""
    out, cur = [], []
    for i, x in enumerate(flags):
        if x:
            cur.append(i)
        elif cur:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


def aim_text(a):
    t = a.get("aim")
    return f"it points at {t[1]} {t[0]:.1f} m away" if t else "it points at nothing within 1.5 m"


def close_gaps(b, gap=2):
    """fill short False gaps inside True runs (a foot flickering on and off the floor)"""
    b = list(b)
    idx = [i for i, x in enumerate(b) if x]
    for a, c in zip(idx, idx[1:]):
        if 1 < c - a <= gap + 1:
            for j in range(a + 1, c):
                b[j] = True
    return b


if os.environ.get("ZDUMP"):
    with open(os.environ["ZDUMP"], "w") as fh:
        json.dump({c["name"]: [{k: v for k, v in r.items() if k in ("f", "on_ground", "supported_prop", "feet", "line")} | {"nct": len(r["contacts"]), "com": [float(x) for x in r["com"]]}
                               for r in track[c["name"]]["pl"]] for c in chars}, fh, default=float)
for c in chars:
    PL = track[c["name"]]["pl"]
    nm = c["name"]
    if not PL:
        continue
    # 1) fists / grips held out or punching at nothing; open hands reaching at nothing
    for s in ("L", "R"):
        seq = [r["arms"].get(s) for r in PL]
        side = "right" if s == "R" else "left"
        air_fist = [bool(a and a["curl"] is not None and a["curl"] >= CLOSED and a["ext"] >= 0.9 and a["raised"]
                         and not np.isfinite(a["near"])) for a in seq]
        for rn in runs(air_fist):
            a = seq[rn[len(rn) // 2]]
            fr = [PL[i]["f"] for i in rn]
            if len(rn) >= step_ok:
                for x in fr:
                    issue("physical_plausibility", "fail", f"airfist-{nm}-{s}-{fr[0]}", x,
                          f"{nm}'s {side} arm is held straight out with a closed fist/grip touching nothing (nearest thing over {A.reach_cm:.0f} cm away, {aim_text(a)}) - a fist or grip has to hit, push or hold something", 1)
            else:
                # short: a punch / grab at full stretch that connects with nothing
                peak = max(rn, key=lambda i: seq[i]["ext"])
                if peak > 0 and seq[peak - 1] is not None:
                    v = np.linalg.norm(seq[peak]["wrist"] - seq[peak - 1]["wrist"]) / dt
                else:
                    v = 0.0
                if v > 1.5 * max(A.slowmo, 0.2) or len(rn) >= max(2, step_ok // 2):
                    for x in fr:
                        issue("physical_plausibility", "fail", f"airpunch-{nm}-{s}-{fr[0]}", x,
                              f"{nm}'s {side} fist/grab reaches full stretch at frame {PL[peak]['f']} and connects with nothing ({aim_text(seq[peak])}) - a strike or grab must land on its target", 1)
        reach = [bool(a and (a["curl"] is None or a["curl"] < CLOSED) and a["ext"] >= 0.93 and a["raised"]
                      and not np.isfinite(a["near"]) and not a.get("aim")) for a in seq]
        for rn in runs(reach):
            if len(rn) >= 2 * step_ok:
                for i in rn:
                    issue("physical_plausibility", "warn", f"reach-{nm}-{s}-{PL[rn[0]]['f']}", PL[i]["f"],
                          f"{nm}'s {side} arm is stretched out toward nothing (no object or character along it within 1.5 m) - make sure the pose matches an action (reaching for something, balancing, pointing at something on screen)")
    # 2) off the ground: touching nothing and not falling
    com = np.array([r["com"] for r in PL])
    vz = np.r_[0, np.diff(com[:, 2]) / dt]
    free = [bool(not r["on_ground"] and not r["supported_prop"] and not r["contacts"] and abs(vz[i]) < 0.5) for i, r in enumerate(PL)]
    FT = track[nm]["foot"]
    for rn in runs(free):
        if len(rn) >= step_ok:
            gaps = [h for i in rn for s in ("L", "R") if i < len(FT[s]) and FT[s][i] is not None for h in [FT[s][i][1]]]
            gap = f", feet {min(gaps) * 100:.0f}-{max(gaps) * 100:.0f} cm above the ground" if gaps else ""
            seated = sum(1 for i in rn if PL[i].get("line") and PL[i]["line"]["hip_z"] - PL[i]["line"]["low"] < 0.15) > len(rn) / 2
            what = "crouches or sits on thin air" if seated else "hangs in mid-air"
            for i in rn:
                issue("physical_plausibility", "fail", f"floatchar-{nm}-{PL[rn[0]]['f']}", PL[i]["f"],
                      f"{nm} {what} touching nothing{gap} (no ground, no hands, no holder under or around it) and doesn't fall - feet or body must rest on the ground or something solid, or it must be held or falling", 1)
    # 2b) standing: stiff plank lean, tiptoe, toes bent up, feet rolled onto their edges
    vh = np.r_[0, np.linalg.norm(np.diff(com[:, :2], axis=0), axis=1) / dt]
    stand = [bool(r["on_ground"] and not r["supported_prop"] and not r["contacts"]) for r in PL]
    plank = [bool(stand[i] and r.get("line") and r["line"]["tilt"] >= 10 and r["line"]["hip_off"] < 0.05
                  and r["line"]["knee_off"] < 0.04 and vh[i] < 0.6) for i, r in enumerate(PL)]
    for rn in runs(plank):
        if len(rn) >= step_ok:
            t = max(PL[i]["line"]["tilt"] for i in rn)
            for i in rn:
                issue("physical_plausibility", "fail", f"plank-{nm}-{PL[rn[0]]['f']}", PL[i]["f"],
                      f"{nm} stands tipped over {t:.0f} degrees as one stiff straight line from ankles to shoulders, like a plank - a real person bends at the hips and knees and keeps their weight over their feet", 1)
    for s in ("L", "R"):
        side = "right" if s == "R" else "left"
        fe = [r["feet"].get(s) if r.get("feet") else None for r in PL]
        tip = close_gaps([bool(not PL[i]["contacts"] and f and f["down"] and f["heel"] >= 25 and vh[i] < 0.4) for i, f in enumerate(fe)])
        for rn in runs(tip):
            if len(rn) >= int(1.5 * step_ok):
                for i in rn:
                    issue("physical_plausibility", "fail", f"tiptoe-{nm}-{s}-{PL[rn[0]]['f']}", PL[i]["f"],
                          f"{nm} stands still on the toes of the {side} foot (heel raised {max(fe[j]['heel'] for j in rn):.0f} degrees) - standing feet are flat with the heel down", 1)
        heels = close_gaps([bool(PL[i]["on_ground"] and not PL[i]["contacts"] and f and f["heel"] <= -30 and vh[i] < 0.8) for i, f in enumerate(fe)])
        for rn in runs(heels):
            if len(rn) >= step_ok:
                for i in rn:
                    issue("physical_plausibility", "fail", f"heels-{nm}-{s}-{PL[rn[0]]['f']}", PL[i]["f"],
                          f"{nm}'s {side} foot is bent at an odd angle: it stands on the heel with the front of the foot tipped up {-min(fe[j]['heel'] for j in rn):.0f} degrees off the ground - a standing foot is flat", 1)
        toe = close_gaps([bool(f and f["down"] and f["toe"] >= 35) for f in fe])
        for rn in runs(toe):
            if len(rn) >= step_ok:
                for i in rn:
                    issue("physical_plausibility", "fail", f"toe-{nm}-{s}-{PL[rn[0]]['f']}", PL[i]["f"],
                          f"{nm}'s {side} foot is bent at an odd angle: the toes bend up {max(fe[j]['toe'] for j in rn):.0f} degrees while the foot is on the ground - a foot on the floor lies flat", 1)
        roll = close_gaps([bool(f and f["down"] and f["roll"] >= 25) for f in fe])
        for rn in runs(roll):
            if len(rn) >= step_ok:
                for i in rn:
                    issue("physical_plausibility", "fail", f"roll-{nm}-{s}-{PL[rn[0]]['f']}", PL[i]["f"],
                          f"{nm}'s {side} foot is rolled onto its edge ({max(fe[j]['roll'] for j in rn):.0f} degrees) while on the ground - the sole should sit flat on the floor", 1)
    # 3) carried / held by another character or object
    carried = [bool(not r["on_ground"] and r["contacts"]) for r in PL]
    for rn in runs(carried):
        one_side, level = [], []
        for i in rn:
            r = PL[i]
            N = np.array([x[1] for x in r["contacts"]])
            P_ = np.array([x[0] for x in r["contacts"]])
            holders = sorted({x[2] for x in r["contacts"]})
            by_char = any(x[3] for x in r["contacts"])
            Nn = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9)
            clamped = len(Nn) > 1 and float((Nn @ Nn.T).min()) < -0.17
            under = P_[(Nn[:, 2] > 0.5) & (P_[:, 2] < r["com"][2])]
            resting = len(under) >= 3 and dist_outside(hull(under[:, :2]), r["com"][:2]) <= A.support_margin
            if not clamped and not resting and not r["supported_prop"]:
                one_side.append((i, ", ".join(holders)))
            if (by_char or not resting) and r.get("cant_frac", 0) >= 0.15 and r.get("cant_slope", -1) > -0.15:
                level.append((i, ", ".join(holders), r["cant_frac"], r["cant_slope"]))
        for grp in runs([i in {x[0] for x in one_side} for i in range(len(PL))]):
            if len(grp) >= 3:
                h = dict(one_side)[grp[0]]
                for i in grp:
                    issue("physical_plausibility", "fail", f"oneside-{nm}-{PL[grp[0]]['f']}", PL[i]["f"],
                          f"{nm} is off the ground and only touches {h} on one side - nothing clamps it from both sides or carries it from below, so it would fall (close the jaws/hands on it, or put the support under its centre)", 1)
        for grp in runs([i in {x[0] for x in level} for i in range(len(PL))]):
            if len(grp) >= max(2, step_ok // 2):
                _, h, fr_, sl = next(x for x in level if x[0] == grp[0])
                for i in grp:
                    issue("physical_plausibility", "fail", f"rigid-{nm}-{PL[grp[0]]['f']}", PL[i]["f"],
                          f"{nm} is held by {h} but {fr_ * 100:.0f}% of the body sticks out level from the grip (droop {sl:+.2f}) with nothing under it - a held body hangs: head, arms and legs droop and swing with gravity", 1)
        # stiff as a board while the holder moves
        if len(rn) >= step_ok:
            holder = PL[rn[0]]["contacts"][0][2]
            hc = next((x for x in chars if x["name"] == holder), None)
            moved = 0.0
            if hc is not None:
                hcom = np.array([track[holder]["com"][i] for i in rn])
                moved = float(np.linalg.norm(hcom.max(0) - hcom.min(0)))
            R0 = PL[rn[0]].get("rots")
            if R0 is not None and len(R0):
                change = 0.0
                for i in rn[1:]:
                    Ri = PL[i].get("rots")
                    if Ri is None or len(Ri) != len(R0):
                        continue
                    dots = np.clip(np.abs(np.sum(R0 * Ri, axis=1)), 0, 1)
                    change = max(change, float(np.degrees(2 * np.arccos(dots)).max()))
                if (moved > 0.3 or hc is None) and change < 3.0:
                    for i in rn:
                        issue("physical_plausibility", "fail" if moved > 0.3 else "warn", f"stiff-{nm}-{PL[rn[0]]['f']}", PL[i]["f"],
                              f"{nm} stays frozen stiff (no joint moves more than {change:.1f} degrees) while being held{' and moved ' + f'{moved:.1f} m' if moved > 0.3 else ''} - a carried body's limbs and head swing and settle", 1)

# props moving through the air must touch something or fall with gravity
for o in props:
    t = prop_touch.get(o.name)
    tr = prop_track[o.name]
    if not t or len(t) != len(tr):
        continue
    pos = np.array([x["pos"] for x in tr])
    if np.ptp(pos, axis=0).max() < 0.05:
        continue
    loose = [not t[i] and not tr[i]["held"] for i in range(len(tr))]
    for rn in runs(loose):
        if len(rn) < step_ok:
            continue
        acc = 2 * np.polyfit(np.array(rn) * dt, pos[rn, 2], 2)[0]
        travel = float(np.linalg.norm(pos[rn[-1]] - pos[rn[0]]))
        if travel > 0.05 and not (-1.35 * G <= acc <= -0.65 * G):
            for i in rn:
                issue("physical_plausibility", "fail", f"loose-{o.name}-{FRAMES[rn[0]]}", FRAMES[i],
                      f"{o.name} moves {travel:.2f} m through the air touching nothing and not falling with gravity ({acc:.1f} m/s^2) - something must hold or carry it", 1)

# props: falling and floating
scene.frame_set(F0)
for o in props:
    tr = prop_track[o.name]
    pos = np.array([x["pos"] for x in tr])
    moving = len(pos) > 1 and np.ptp(pos, axis=0).max() > 0.01
    a, b = bbox_world(o)
    if np.linalg.norm(b - a) > 2.0:
        continue
    gaps = []
    for i, x in enumerate(tr):
        if x["held"]:
            gaps.append(None)
            continue
        if not moving and i > 0:
            gaps.append(gaps[0])
            continue
        scene.frame_set(FRAMES[i])
        dg = bpy.context.evaluated_depsgraph_get()
        org = Vector((x["center"][0], x["center"][1], x["bottom"] - 0.0005))
        hit, loc, *_ = scene.ray_cast(dg, org, Vector((0, 0, -1)), distance=50)
        gaps.append(x["bottom"] - loc.z if hit else None)
    # floating at rest
    run = []
    for i in range(len(tr)):
        g = gaps[i]
        v = np.linalg.norm(pos[i] - pos[i - 1]) / dt if i else 0
        if g is not None and 0.01 < g < 1.0 and v < 0.012:
            run.append(FRAMES[i])
        else:
            if len(run) >= step_ok and moving:
                for fr in run:
                    issue("physics_motion", "fail", f"float-{o.name}", fr, f"{o.name} stops in mid-air {g if g else 0:.2f} m above the surface below it", 0)
            run = []
    if len(run) >= step_ok:
        lvl = "fail" if moving else "warn"
        for fr in run:
            issue("physics_motion", lvl, f"float-{o.name}", fr, f"{o.name} rests {gaps[FRAMES.index(fr)] * 100:.0f} cm above the surface below it (floating?)")
    # falling
    if moving:
        idx = [i for i in range(1, len(tr)) if gaps[i] is not None and gaps[i] > 0.02 and pos[i, 2] < pos[i - 1, 2]]
        segs, cur = [], []
        for i in idx:
            if cur and i != cur[-1] + 1:
                segs.append(cur)
                cur = []
            cur.append(i)
        if cur:
            segs.append(cur)
        for sg in segs:
            if len(sg) < 5:
                continue
            acc = 2 * np.polyfit(np.array(sg) * dt, pos[sg, 2], 2)[0]
            if not (-1.35 * G <= acc <= -0.65 * G):
                for i in sg:
                    issue("physics_motion", "fail", f"fall-{o.name}-{sg[0]}", FRAMES[i],
                          f"{o.name} falls at {acc:.1f} m/s^2 instead of about {-G:.1f} (gravity) - looks floaty or forced", acc)

# expressions on high
for seg in emo_segments:
    a, b = seg["frames"]
    RESULT["faces_expression"]["frames_checked"] += b - a + 1
    if not seg["best"]:
        issue("faces_expression", "warn", f"noface-{a}", a, f"frames {a}-{b} ({seg['emotion']}): no character with face shape keys found here - check the expression strength by eye")
        continue
    scores = {k: v for k, v in seg["best"].items() if v is not None}
    if not scores:
        issue("faces_expression", "warn", f"nokeys-{a}", a, f"frames {a}-{b} ({seg['emotion']}): the face has no ARKit-named expression keys - check the strength by eye")
        continue
    who = max(scores, key=scores.get)
    sc = scores[who]
    fr, vals = seg["best_frame"][who]
    if sc < A.expr_min:
        for x in range(a, b + 1):
            issue("faces_expression", "fail", f"weak-{a}", x,
                  f"{who}'s {seg['emotion']} peaks at only {sc:.2f} (frame {fr}: {vals}) - expressions must be on high, main keys at least {A.expr_min}", sc)

# ---------------------------------------------------------------- write
def ranges(fr):
    fr = sorted(set(fr))
    out, s, e = [], fr[0], fr[0]
    for x in fr[1:]:
        if x <= e + A.step:
            e = x
        else:
            out.append(f"{s}-{e}" if s != e else f"{s}")
            s = e = x
    out.append(f"{s}-{e}" if s != e else f"{s}")
    return ", ".join(out)


for (cat, level, key), d in ISSUES.items():
    RESULT[cat]["failures" if level == "fail" else "warnings"].append({"frames": ranges(d["frames"]), "problem": d["problem"]})
# don't report categories the scene gives nothing to measure
if not any(held_by(o) for o in props) and RESULT["hands_holding"]["frames_checked"] == 0:
    RESULT["hands_holding"]["warnings"].append({"frames": "", "problem": "no held objects found (Child Of to a hand bone or bone parent) - nothing measured"})
if not emo_segments:
    RESULT["faces_expression"]["warnings"].append({"frames": "", "problem": "tags.json marks no emotional beats (\"emotion\": ...) - expression strength not measured"})
out = {"blend": bpy.data.filepath, "frames": [F0, F1], "step": A.step, "fps": fps, "slowmo": A.slowmo,
       "characters": [c["name"] for c in chars], "categories": RESULT,
       "subjects": SUBJECTS, "frame_offset": A.tag_offset}
os.makedirs(os.path.dirname(os.path.abspath(A.out)), exist_ok=True)
with open(A.out, "w") as f:
    json.dump(out, f, indent=1)
for cat, d in RESULT.items():
    print(f"{cat:20s} checked {d['frames_checked']:5d}  failures {len(d['failures']):3d}  warnings {len(d['warnings']):3d}")
print("wrote", A.out)
