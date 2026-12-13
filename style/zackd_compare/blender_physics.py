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
A = ap.parse_args(argv)
if A.blend:
    bpy.ops.wm.open_mainfile(filepath=A.blend)

scene = bpy.context.scene
fps = scene.render.fps / (scene.render.fps_base or 1)
dt = A.step / fps
F0 = A.start if A.start is not None else scene.frame_start
F1 = A.end if A.end is not None else scene.frame_end
FRAMES = list(range(F0, F1 + 1, A.step))
CONTACT = A.contact_mm / 1000.0
FEET = A.feet_cm / 100.0
G = 9.81 * A.slowmo ** 2

RESULT = {c: {"frames_checked": 0, "failures": [], "warnings": []} for c in
          ["stance_balance", "pressure_contact", "hands_holding", "physics_motion", "no_intersections",
           "no_motion_blur", "faces_expression"]}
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
        body = max(meshes, key=lambda m: len(m.data.vertices))
        groups = {}
        for vg in body.vertex_groups:
            part, s, f = classify(vg.name)
            if part:
                groups[vg.index] = (part, s, f)
        idx = {}
        w = {}
        for v in body.data.vertices:
            for g in v.groups:
                if g.group in groups and g.weight > 0.5 and g.weight > w.get(v.index, 0):
                    w[v.index] = g.weight
                    idx[v.index] = groups[g.group]
        sel = {}
        for vi, key in idx.items():
            sel.setdefault(key, []).append(vi)
        faces = [m for m in meshes if m.data.shape_keys]
        chars.append({"arm": o, "body": body, "meshes": meshes, "parts": {k: np.array(v) for k, v in sel.items()},
                      "faces": faces, "name": o.name})
char_objs = {m.name for c in chars for m in c["meshes"]} | {c["arm"].name for c in chars}
ALL_BODIES = {o.name for o in scene.objects if o.type == "MESH" and any(m.type == "ARMATURE" and m.object for m in o.modifiers)}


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


SEG_MASS = (  # share of body mass per segment (Dempster / Winter), matched on the bone name
    (("head",), 0.081), (("neck",), 0.0), (("spine", "chest", "abdomen", "torso"), 0.355), (("hips", "pelvis"), 0.142),
    (("forearm", "lowerarm"), 0.016), (("hand",), 0.006), (("upperarm", "uparm", "arm"), 0.028),
    (("upleg", "thigh", "upperleg"), 0.100), (("shin", "calf", "lowerleg", "leg"), 0.0465), (("foot",), 0.0145))


def bone_com(arm):
    """centre of mass from the skeleton: each body segment at its middle, weighted by its real share of the mass.
    (The mesh is clothes + hair + a dense face, so a surface/volume centre sits too far forward.)
    None if the rig is not recognisably human."""
    pts, ws, seen, grp = [], [], set(), []
    for pb in arm.pose.bones:
        n = re.sub(r"[^a-z]", "", pb.name.lower())
        if any(x in n for x in ("finger", "thumb", "index", "middle", "ring", "pinky", "toe", "eye", "jaw", "twist", "nub", "end", "ik", "pole")):
            continue
        n = re.sub(r"^(bip\d*|mixamorig|def|org)", "", n); n = re.sub(r"(left|right|l|r)$", "", n); n = re.sub(r"^(left|right|l|r)", "", n)
        n = re.sub(r"\d+$", "", n)
        for keys, w in SEG_MASS:
            if any(n == k or n.endswith(k) for k in keys):
                if w > 0:
                    M = arm.matrix_world
                    side = "L" if re.match(r"(?i).*(left|\.l$|_l$)", pb.name) else ("R" if re.match(r"(?i).*(right|\.r$|_r$)", pb.name) else "")
                    pts.append(np.array((M @ pb.head + M @ pb.tail) / 2)); ws.append(w); grp.append((keys[0], side))
                    seen.add(keys[0])
                break
    if not {"head", "upleg", "foot", "hand"} <= seen or len(ws) < 10:
        return None
    # a segment made of several bones (Spine, Spine1, Spine2 ...) shares its mass between them
    cnt = {}
    for g in grp: cnt[g] = cnt.get(g, 0) + 1
    ws = np.array([w / cnt[g] for w, g in zip(ws, grp)]); return (np.array(pts) * ws[:, None]).sum(0) / ws.sum()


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
        if obj.name not in skip and obj.name not in ALL_BODIES and not obj.hide_render:   # the ground: not a body (her own, a kid in her arms, an animal), not a hidden object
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
            n = re.sub(r"^ak(?=[a-z])", "", n) if re.match(r"(?i)^ak_?\d", kb.name) else n      # Rocketbox 'AK_21_EyeWideLeft'
            n = re.sub(r"(left|right)$", "", n)                                                 # one value per key, either side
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

# ---------------------------------------------------------------- per-frame pass
if scene.render.use_motion_blur:
    issue("no_motion_blur", "fail", "render", F0, "Render motion blur is switched ON (Render Properties > Motion Blur) - the owner's rule is no motion blur")
RESULT["no_motion_blur"]["frames_checked"] = 1

track = {c["name"]: {"com": [], "foot": {"L": [], "R": []}, "supported": [], "imbal": [], "hover": []} for c in chars}
prop_track = {o.name: [] for o in props}
for fi, f in enumerate(FRAMES):
    scene.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    for c in chars:
        T = track[c["name"]]
        if c["body"].hide_render:                 # not on screen on this frame (e.g. the kid before he appears)
            T["com"].append(np.full(3, np.nan)); T["foot"]["L"].append(None); T["foot"]["R"].append(None)
            T["supported"].append(True); T["imbal"].append(None); T["hover"].append({})
            continue
        co, tris = world_verts(c["body"], dg)
        com = bone_com(c["arm"])
        if com is None:
            com = centre_of_mass(co, tris)
        T["com"].append(com)
        skip = {m.name for m in c["meshes"]}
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
            T["foot"][s].append((cen.copy(), h, {int(i): co[i].copy() for i in fv[pts[:, 2] <= gz + 0.01]}))
            if -FEET <= h <= FEET:
                feet_contact = True
                support_pts += list(pts[pts[:, 2] <= gz + 0.02][:, :2])
            if h < -FEET:
                issue("pressure_contact", "fail", f"sink-{c['name']}-{s}", f, f"{c['name']} {s} foot sinks {-h * 100:.1f} cm into the ground", h)
                issue("no_intersections", "fail", f"sink-{c['name']}-{s}", f, f"{c['name']} {s} foot passes {-h * 100:.1f} cm into the ground", h)
        # other body parts resting on the ground (kneeling, sitting, lying)
        gz_c = ground_below(com, dg, skip)
        if gz_c is not None:
            rest = co[co[:, 2] <= gz_c + 0.02]
            if len(rest) > 20:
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
            if os.environ.get('PHYSDBG'): print('PHYSDBG', c['name'], f, 'com', np.round(com, 3).tolist(), 'npts', len(support_pts), 'hull', np.round(np.array(poly), 2).tolist()[:12], 'out', round(float(out), 3), 'feet', feet_contact, flush=True)
            T["imbal"].append(out)
        else:
            T["imbal"].append(None)
        RESULT["stance_balance"]["frames_checked"] += 1
        RESULT["pressure_contact"]["frames_checked"] += 1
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
    # held objects
    for o in props:
        hb = held_by(o)
        ev = o.evaluated_get(dg)
        a, b = bbox_world(o)
        prop_track[o.name].append({"pos": np.array(ev.matrix_world.translation), "bottom": float(a[2]),
                                   "center": (a + b) / 2, "held": bool(hb)})
        if o.hide_render:
            continue                      # not rendered on this frame (e.g. keys still in the pocket): nothing to judge
        for arm, bone in hb:
            c = next((x for x in chars if x["arm"] == arm), None)
            if c is None:
                continue
            RESULT["hands_holding"]["frames_checked"] += 1
            s = side_of(bone)
            bv = bvh_of(o, dg)
            if bv is None:
                continue
            co, _ = world_verts(c["body"], dg)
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
            (p0, h0, g0), (p1, h1, g1) = seq[i - 1], seq[i]
            v = np.linalg.norm(p1[:2] - p0[:2]) / dt
            common = set(g0) & set(g1)
            if common:                    # a foot rolling heel -> toe moves its low part, not the skin on the ground
                v = min(np.linalg.norm(g1[k][:2] - g0[k][:2]) for k in common) / dt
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
            and T["imbal"][i] is None]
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
       "characters": [c["name"] for c in chars], "categories": RESULT}
os.makedirs(os.path.dirname(os.path.abspath(A.out)), exist_ok=True)
with open(A.out, "w") as f:
    json.dump(out, f, indent=1)
for cat, d in RESULT.items():
    print(f"{cat:20s} checked {d['frames_checked']:5d}  failures {len(d['failures']):3d}  warnings {len(d['warnings']):3d}")
print("wrote", A.out)
