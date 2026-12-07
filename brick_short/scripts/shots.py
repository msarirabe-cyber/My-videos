"""brick_short - every shot. usage:
  python shots.py -- SHOT MODE OUT [F0 F1]     MODE: ps1 (render PS1 frames) | check (3 stills) | blend (save .blend)
Shots (hard cuts, owner override 4), Whisper word times in brick_words.json."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
import bk, math, json, random
import numpy as np
from mathutils import Vector, Matrix, Quaternion, Euler
from bk import fr, ss, ease_out, lerp, FLOOR, GLASS_X, B, mocap, faces
import ps1

CUTS = {'1': (1, 82), '2': (83, 133), '3': (134, 190), '4': (191, 251), '5': (252, 303), '6': (304, 371), '7': (372, 440)}
IMPACT_Y = -0.83                 # middle of the left door leaf
FOREHEAD_X = GLASS_X + 0.0762    # "three inches from the window"
HEAD_Z = FLOOR + 1.63
DOOR_Z0 = bk.DOOR_Z[0] - 0.01    # bottom edge of the glass

# ---------------------------------------------------------------- helpers
MESHES = {}
def apply(arm, seq, start_frame, at, heading, sigma=2.0, up=True):
    """mocap on a floor at z=0, then the whole rig lifted so its lowest point over the clip (feet) is on the porch
    (mocap.apply does not lift the hips, and some clips have their floor below 0)"""
    arm.location.z = 0; bpy.context.view_layer.update()
    res = mocap.apply(arm, seq, start_frame=start_frame, at=at, heading=heading, floor_z=0.0)
    f0, f1 = res.frames; f1 = min(f1, f0 + 200)
    # this rig's soles are not at the retarget's z=0: measure where they are and re-apply with that floor so the
    # mocap foot planting (foot IK) actually engages
    ls = []
    for f in range(f0, f1 + 1, 2):
        bpy.context.scene.frame_set(f); ls.append(lowest(MESHES[arm.name]))
    fz = float(np.percentile(ls, 20))
    sole = 0.0
    for _ in range(2):
        res = mocap.apply(arm, seq, start_frame=start_frame, at=at, heading=heading, floor_z=fz + sole)
        bpy.context.scene.frame_set(f0); ls2 = []
        for f in range(f0, f1 + 1, 2):
            bpy.context.scene.frame_set(f); ls2.append(lowest(MESHES[arm.name]))
        d = fz - float(np.percentile(ls2, 20)); sole += d
        if abs(d) < 0.003: break
    print('GROUND', arm.name, 'floor_z', round(fz + sole, 3), 'lows spread', round(max(ls2) - min(ls2), 3))
    lows = []
    if sigma: B.smooth_action(arm, f0, f1, lambda f: sigma)      # no shaking (filter the mocap) BEFORE grounding
    if up: B.upright(arm, range(f0, f1 + 1), max_deg=25)           # head level, no sideways lean (owner 2026-11-29)
    if up: level_head(arm, range(f0, f1 + 1))
    for f in range(f0, f1 + 1):
        bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
        lows.append(lowest(MESHES[arm.name]))
    # per frame: the planted foot's sole sits ON the porch (lowest skin point = floor + 1 mm), lightly smoothed
    z = FLOOR + 0.001 - np.array(lows)
    g = np.exp(-0.5 * (np.arange(-4, 5) / 1.4) ** 2); g /= g.sum()
    zs = np.convolve(np.pad(z, 4, mode='edge'), g, 'valid')
    zs = np.clip(zs, z - 0.004, z + 0.008)    # the sole touches the porch: 0-4 mm press, never sinks, never floats > 8 mm
    for i, f in enumerate(range(f0, f1 + 1)):
        arm.location.z = zs[i]; arm.keyframe_insert('location', index=2, frame=f)
    bpy.context.view_layer.update()
    return res

def level_head(arm, frames, max_roll=6.0):
    """head roll vs the shoulder line kept within +-max_roll deg (a small head correction, allowed on top of mocap)"""
    W = arm.matrix_world; hb = arm.pose.bones[bk.bone(arm, 'Head')]
    La = arm.pose.bones[bk.bone(arm, 'LeftArm')]; Ra = arm.pose.bones[bk.bone(arm, 'RightArm')]
    hb.rotation_mode = 'QUATERNION'
    for f in frames:
        bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
        W = arm.matrix_world
        sh = (W @ La.head) - (W @ Ra.head); sh.normalize()
        M = W @ hb.matrix; up = (M.to_3x3() @ Vector((0, 1, 0))).normalized()
        roll = math.degrees(math.asin(max(-1, min(1, up.dot(sh)))))
        if abs(roll) <= max_roll: hb.keyframe_insert('rotation_quaternion', frame=f); continue
        ex = roll - math.copysign(max_roll * 0.8, roll)
        fwd = up.cross(sh).normalized(); h = W @ hb.head
        best = None
        for sgn in (1, -1):        # pick the rotation sense that reduces the roll
            Mn = Matrix.Translation(h) @ Matrix.Rotation(math.radians(ex) * sgn, 4, fwd) @ Matrix.Translation(-h) @ M
            u2 = (Mn.to_3x3() @ Vector((0, 1, 0))).normalized()
            r2_ = abs(math.degrees(math.asin(max(-1, min(1, u2.dot(sh))))))
            if best is None or r2_ < best[0]: best = (r2_, Mn)
        hb.matrix = W.inverted() @ best[1]; bpy.context.view_layer.update()
        hb.keyframe_insert('rotation_quaternion', frame=f)

def lowest(meshes):
    dg = bpy.context.evaluated_depsgraph_get(); lo = 1e9
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh(); n = len(me.vertices)
        co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
        M = np.array(o.matrix_world); lo = min(lo, float((co @ M[:3, :3].T + M[:3, 3])[:, 2].min())); e.to_mesh_clear()
    return lo

def seq(*items, fps=24):
    s = mocap.Sequence(fps=fps)
    for it in items: s.add(*it[:1], **it[1]) if isinstance(it, tuple) else s.add(it)
    return s

def H(arm, canon, f=None):
    if f is not None: bpy.context.scene.frame_set(f)
    return bk.wpos(arm, canon)

def bone_mat(arm, canon):
    pb = arm.pose.bones[bk.bone(arm, canon)]
    return arm.matrix_world @ pb.matrix

def palm(arm, side):
    """palm centre: between the wrist and the middle-finger knuckle, pushed a little toward the palm side"""
    hand = 'RightHand' if side == 'R' else 'LeftHand'
    pb = arm.pose.bones[bk.bone(arm, hand)]
    W = arm.matrix_world; h = W @ pb.head; t = W @ pb.tail
    return h + (t - h) * 0.75

def head_pts(arm, meshes):
    """world points of the head (vertices weighted to the head bone) on the current frame"""
    hb = bk.bone(arm, 'Head'); dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in meshes:
        if hb not in o.vertex_groups: continue
        gi = o.vertex_groups[hb].index
        idx = [v.index for v in o.data.vertices if any(g.group == gi and g.weight > 0.5 for g in v.groups)]
        e = o.evaluated_get(dg); me = e.to_mesh(); M = o.matrix_world
        out += [M @ me.vertices[i].co for i in idx]
        e.to_mesh_clear()
    return out

def body_pts(meshes, step=1):
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh(); M = o.matrix_world
        out += [M @ v.co for v in me.vertices[::step]]
        e.to_mesh_clear()
    return out

def eval_np(meshes):
    dg = bpy.context.evaluated_depsgraph_get(); out = []
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh(); n = len(me.vertices)
        co = np.empty(n * 3); me.vertices.foreach_get('co', co); M = np.array(o.matrix_world)
        out.append(co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]); e.to_mesh_clear()
    return np.concatenate(out)

def part_mask(meshes, pred):
    out = []
    for o in meshes:
        gname = {g.index: g.name for g in o.vertex_groups}
        out += [bool(v.groups) and pred(mocap.canonical(gname.get(max(v.groups, key=lambda e: e.weight).group, '?'))) for v in o.data.vertices]
    return np.array(out)

def bvh_of(meshes):
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); vs, fs = [], []
    for o in meshes:
        e = o.evaluated_get(dg); me = e.to_mesh(); M = e.matrix_world; n0 = len(vs)
        vs += [M @ v.co for v in me.vertices]; fs += [[n0 + i for i in p_.vertices] for p_ in me.polygons]; e.to_mesh_clear()
    return BVHTree.FromPolygons(vs, fs)

def signed_gap(tree, pts):
    """min signed distance of pts to the surface (negative = inside), the point and the surface normal there"""
    best = (1e9, None, None)
    for p_ in pts:
        loc, nrm, i, d = tree.find_nearest(Vector(p_), 0.5)
        if loc is None: continue
        sd = d if (Vector(p_) - loc).dot(nrm) >= 0 else -d
        if sd < 0 and not inside_parity(tree, Vector(p_)): sd = d     # near an edge the face normal lies: ray parity decides
        if sd < best[0]: best = (sd, loc, nrm)
    return best

def inside_parity(tree, p, dirs=(Vector((0.577, 0.577, 0.577)), Vector((-0.6, 0.48, -0.64)))):
    """closed-surface inside test: odd number of crossings along a ray (two rays must agree)"""
    votes = 0
    for d in dirs:
        o = p.copy(); n = 0
        for _ in range(64):
            loc, nrm, i, dist = tree.ray_cast(o, d)
            if loc is None: break
            n += 1; o = loc + d * 1e-5
        votes += n % 2
    return votes == 2

def ik_hands_onto(arm, meshes, frames, target_fn, sides=('Right', 'Left'), gap=0.0015, infl=lambda f: 1.0, passes=4):
    """IK (forearm, chain 2, pole keeps the elbow where the mocap had it) moving each hand so its skin rests ON the
    target surface (0-3 mm) - hand-on-prop contact, as 30 IQ / snakebite. target_fn(f) -> list of target meshes."""
    sc = bpy.context.scene; out = {}
    for side in sides:
        fa = arm.pose.bones[bk.bone(arm, side + 'ForeArm')]
        t = bpy.data.objects.new('IK_T_' + arm.name + side, None); sc.collection.objects.link(t)
        p_ = bpy.data.objects.new('IK_P_' + arm.name + side, None); sc.collection.objects.link(p_)
        c = fa.constraints.new('IK'); c.target = t; c.pole_target = p_; c.chain_count = 2; c.pole_angle = 0.0; c.influence = 0
        out[side] = (t, p_, c, part_mask(meshes, lambda n, s_=side: n.startswith(s_ + 'Hand')))
    for f in frames:
        for side, (t, p_, c, hm) in out.items():
            c.influence = 0; sc.frame_set(f); bpy.context.view_layer.update()
            W = arm.matrix_world
            sh = W @ arm.pose.bones[bk.bone(arm, side + 'Arm')].head; el = W @ arm.pose.bones[bk.bone(arm, side + 'ForeArm')].head
            wr = W @ arm.pose.bones[bk.bone(arm, side + 'Hand')].head
            mid = (sh + wr) / 2; pole = el + (el - mid).normalized() * 0.4
            t.location = wr; p_.location = pole; w = infl(f); c.influence = w
            # pole angle for THIS rig's bone roll (the formula from the Blender IK docs): with it, influence 1 keeps
            # the mocap elbow exactly where it was - no arm swing when the IK blends in or out
            ua = arm.pose.bones[bk.bone(arm, side + 'Arm')]; Wi = W.inverted()
            pl = Wi @ pole; base_v = ua.tail - ua.head
            pn = (fa.tail - ua.head).cross(pl - ua.head); proj = pn.cross(base_v)
            xa = ua.x_axis
            ang = xa.angle(proj) if proj.length > 1e-6 else 0.0
            if xa.cross(proj).dot(base_v) < 0: ang = -ang
            c.pole_angle = ang
            for o in (t, p_): o.keyframe_insert('location', frame=f)
            c.keyframe_insert('influence', frame=f); c.keyframe_insert('pole_angle', frame=f)
            if w <= 0: continue
            tree = bvh_of(target_fn(f))
            for _ in range(passes):
                sc.frame_set(f); bpy.context.view_layer.update()
                P = eval_np(meshes)[hm]
                sd, loc, nrm = signed_gap(tree, P[::2])
                if loc is None: break
                err = sd - gap
                if abs(err) < 0.0007: break
                if abs(err) > 0.04: break            # hand already let go: never chase a far surface (IK flip)
                t.location = t.location - nrm * err; t.keyframe_insert('location', frame=f)
    return out

def finger_reach(arm, meshes, frames, target, gap=0.0015):
    """auto-grip: per frame, bend each hand's finger bones (base knuckle + middle joint, toward the palm up to 90 deg,
    back at most 15 deg) to the angle where the finger skin rests ON the target surface (closest to 1.5 mm, never inside).
    Angles smoothed over time."""
    sc = bpy.context.scene
    for side in ('L', 'R'):
        lb = arm.pose.bones.get('Lower_Fingers_' + side); ub = arm.pose.bones.get('Upper_Fingers_' + side)
        if lb is None: continue
        hm = part_mask(meshes, lambda n: 'Fingers_' + side in n or n.startswith(('Left' if side == 'L' else 'Right') + 'Hand'))
        wr = arm.pose.bones[bk.bone(arm, ('Left' if side == 'L' else 'Right') + 'Hand')]
        q0 = {f: None for f in frames}
        def setang(a):
            lb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(a)); ub.rotation_quaternion = Quaternion((1, 0, 0), math.radians(a * 0.6))
        # curl sign: curling brings the finger tip toward the wrist
        sc.frame_set(frames[0]); W = arm.matrix_world
        setang(30); bpy.context.view_layer.update(); d1 = ((W @ ub.tail) - (W @ wr.head)).length
        setang(-30); bpy.context.view_layer.update(); d2 = ((W @ ub.tail) - (W @ wr.head)).length
        sgn = 1 if d1 < d2 else -1
        angs = []
        for f in frames:
            sc.frame_set(f); tree = bvh_of(target if isinstance(target, list) else target)
            best = None
            for a in range(-15, 91, 5):
                setang(sgn * a); bpy.context.view_layer.update()
                sd = signed_gap(tree, eval_np(meshes)[hm][::2])[0]
                if sd >= 0.0005 and (best is None or abs(sd - gap) < abs(best[1] - gap)): best = (a, sd)
            angs.append(best[0] if best else 0)
        g = np.exp(-0.5 * (np.arange(-3, 4) / 1.2) ** 2); g /= g.sum()
        sm = np.convolve(np.pad(np.array(angs, float), 3, mode='edge'), g, 'valid')
        for f, a in zip(frames, sm):
            setang(sgn * a); lb.keyframe_insert('rotation_quaternion', frame=f); ub.keyframe_insert('rotation_quaternion', frame=f)
        for f in (frames[-1] + 6,):
            setang(0); lb.keyframe_insert('rotation_quaternion', frame=f); ub.keyframe_insert('rotation_quaternion', frame=f)
        print('FINGERS', side, 'sign', sgn, 'angles', [int(a) for a in angs[::4]])

def cam_track(f0, f1, loc_fn, look_fn, lens_fn, roll_fn=lambda f: 0.0):
    c = bk.camera((0, 0, 10), (0, 0, 0), 30); c.rotation_mode = 'QUATERNION'
    prev = None
    for f in range(f0, f1 + 1):
        loc = Vector(loc_fn(f)); look = Vector(look_fn(f))
        q = (look - loc).to_track_quat('-Z', 'Y')
        r = roll_fn(f)
        if r: q = q @ Quaternion((0, 0, 1), math.radians(r))
        if prev is not None and q.dot(prev) < 0: q = -q
        prev = q
        c.location = loc; c.rotation_quaternion = q; c.data.lens = lens_fn(f)
        c.keyframe_insert('location', frame=f); c.keyframe_insert('rotation_quaternion', frame=f); c.data.keyframe_insert('lens', frame=f)
    for fc in c.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    return c

def key_vis(o, frames_on, f0, f1):
    """hide/show an object (and its children) per frame (constant)"""
    for ob in [o] + list(o.children_recursive):
        for f in range(f0 - 1, f1 + 2):
            v = f in frames_on
            ob.hide_render = not v; ob.keyframe_insert('hide_render', frame=f)
            ob.scale = ob.scale;

def pop_scale(o, f_in, f_out, s_full=1.0, dur=4):
    """pop in (scale 0 -> 1.15 -> 1) and out (1 -> 0) - keyframed scale"""
    for f, s in ((f_in - 1, 0.001), (f_in + dur - 1, s_full * 1.12), (f_in + dur + 1, s_full), (f_out - dur, s_full), (f_out, 0.001)):
        o.scale = (s, s, s); o.keyframe_insert('scale', frame=f)

def face_seq(meshes, keys):
    """keys: [(frame, name)]"""
    for f, n in keys: faces.key(meshes, f, n)

def bake_world(o, frames, mat_fn):
    o.rotation_mode = 'QUATERNION'
    prev = None
    for f in frames:
        M = mat_fn(f); loc, q, sc = M.decompose()
        if prev is not None and q.dot(prev) < 0: q = -q
        prev = q
        o.location = loc; o.rotation_quaternion = q
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)

def smooth_vecs(vs, sigma=2.0):
    a = np.array([list(v) for v in vs]); n = len(a); out = a.copy()
    for i in range(n):
        w = np.exp(-0.5 * ((np.arange(n) - i) / sigma) ** 2); out[i] = (w[:, None] * a).sum(0) / w.sum()
    return [Vector(v) for v in out]

def blinks(meshes, f0, f1, base_keys, seed):
    """4-frame blinks every 2-6 s on top of base face keys"""
    rnd = random.Random(seed); f = f0 + rnd.randint(10, 30)
    keys = list(base_keys)
    def base_at(x):
        b = base_keys[0][1]
        for k, n in base_keys:
            if k <= x: b = n
        return b
    while f < f1 - 6:
        if base_at(f) in ('neutral', 'angry', 'smile', 'big grin'):
            keys += [(f, 'blink'), (f + 4, base_at(f + 4))]
        f += rnd.randint(48, 120)
    keys.sort(key=lambda k: k[0])
    face_seq(meshes, keys)

def forward_of(arm, f):
    side, fwd, mid = B.body_axes(arm, f); return side, fwd, mid

# ---------------------------------------------------------------- scene
def base_scene():
    S = bk.build_set(); L = bk.night_lights()
    r1, m1, b1 = bk.load_robber('r1'); r2, m2, b2 = bk.load_robber('r2')
    bk.scale_to(r1, m1, 1.79); bk.scale_to(r2, m2, 1.76)
    MESHES[r1.name] = m1; MESHES[r2.name] = m2
    sc = bpy.context.scene; sc.render.fps = 24
    return S, L, (r1, m1, b1), (r2, m2, b2)

def r2_mannequin(r2, f0, f1, at, heading):
    """Robber 2 locked in ONE rigid standing pose (owner: moved like an object): one mocap frame held."""
    res = apply(r2, seq(('idle_still', dict(start=1.0, end=1.05, hold=(f1 - f0 + 30) / 24))), f0, at, heading)
    return res

def r2_place_forehead(r2, m2, f, target_x=FOREHEAD_X, target_y=IMPACT_Y):
    """shift the Robber 2 rig (object level) so his forehead is exactly at target_x, head centred on target_y"""
    bpy.context.scene.frame_set(f)
    P = head_pts(r2, m2)
    fx = min(p.x for p in P); cy = sum(p.y for p in P) / len(P)
    allP = eval_np(m2); allP = allP[allP[:, 2] > DOOR_Z0]
    dx = max(target_x - fx, GLASS_X + 0.004 - allP[:, 0].min())
    r2.location.x += dx; r2.location.y += target_y - cy; bpy.context.view_layer.update()

def make_pane():
    return bk.Pane((IMPACT_Y - float(os.environ.get('PY', '-0.25')), FLOOR + 1.52), r_break=float(os.environ.get('RB', '0.6')), n_inner=110)

def place_pane_static(pane):
    for c in pane.cells:
        c['obj'].location = c['c']; c['obj'].rotation_quaternion = Quaternion()

def make_bump(r2):
    """cartoon bump on the back-top of his head, under the beanie (beanie-coloured dome), parented to the head bone"""
    m = bpy.data.materials.get('beanie_r2')
    bm = __import__('bmesh').new(); __import__('bmesh').ops.create_icosphere(bm, subdivisions=2, radius=0.035)
    o = B.obj_from_bm(bm, 'BUMP', m)
    for p in o.data.polygons: p.use_smooth = False
    hb = bk.bone(r2, 'Head')
    o.parent = r2; o.parent_type = 'BONE'; o.parent_bone = hb
    bpy.context.view_layer.update()
    return o

def place_bump(o, r2, m2, f):
    """put the bump on the skull at the back-top (world), keep that offset (parented to the head bone)"""
    bpy.context.scene.frame_set(f)
    P = head_pts(r2, m2); top = max(p.z for p in P)
    back = max(p.x for p in P)               # he faces -X: back of the head = max x
    c = sum(P, Vector()) / len(P)
    target = Vector((lerp(c.x, back, 0.75), c.y, top - 0.02))
    o.matrix_world = Matrix.Translation(target)
    bpy.context.view_layer.update()
    o.matrix_parent_inverse = o.matrix_parent_inverse.copy()
    return o

# ---------------------------------------------------------------- shots
def shot1(ctx):
    """0.0-3.4 'So you want to rob a bank through a glass window.' FOCUS: the glass window.
    Both creep up (walk_sneak), camera close behind their beanies pushing forward between them."""
    f0, f1 = CUTS['1']; (r1, m1, b1), (r2, m2, b2) = ctx['r1'], ctx['r2']
    s = lambda: seq(('walk', dict(start=0.4, end=0.4 + 3.6 * 0.6, speed=0.6)))     # slow sneaky walk, ~1.2 steps/s
    # aim: both end ~1.1 m from the glass
    for arm, y, endx in ((r1, -0.25, 4.35), (r2, -0.95, 4.3)):
        hd = -90.0; at = [5.6, y]
        for it in range(4):
            res = apply(arm, s(), f0, tuple(at), hd)
            bpy.context.scene.frame_set(f0); h0 = H(arm, 'Hips'); bpy.context.scene.frame_set(f1); h1 = H(arm, 'Hips')
            d = h1 - h0; err = math.degrees(math.atan2(d.y, -d.x))
            print('SNEAK', arm.name, it, round(err, 1), round(h1.x, 2), round(h1.y, 2))
            if abs(err) > 2: hd += err; continue
            if abs(h1.x - endx) < 0.03 and abs(h1.y - y) < 0.03: break
            at[0] += endx - h1.x; at[1] += y - h1.y
    blinks(m1, f0, f1, [(f0, 'neutral')], 1); blinks(m2, f0, f1, [(f0, 'neutral')], 2)
    def loc(f):
        u = (f - f0) / (f1 - f0); bpy.context.scene.frame_set(f)
        a = (H(r1, 'Head') + H(r2, 'Head')) / 2
        return a + Vector((lerp(1.25, 0.8, ss(u)), 0.0, lerp(0.22, 0.16, u)))
    def look(f):        # their faces (owner: show faces, not backs)
        bpy.context.scene.frame_set(f); return (H(r1, 'Head') + H(r2, 'Head')) / 2 + Vector((0, 0, -0.1))
    def loc(f):
        u = (f - f0) / (f1 - f0); bpy.context.scene.frame_set(f)
        a = (H(r1, 'Hips') + H(r2, 'Hips')) / 2
        ah = (H(r1, 'Head') + H(r2, 'Head')) / 2
        return Vector((max(ah.x - lerp(1.75, 1.15, ss(u)), GLASS_X + 0.3), ah.y - lerp(0.95, 0.55, ss(u)), ah.z + lerp(0.02, -0.04, u)))
    lp = [loc(f) for f in range(f0, f1 + 1)]; lp = smooth_vecs(lp, 4)
    lk = smooth_vecs([look(f) for f in range(f0, f1 + 1)], 3)
    cam_track(f0, f1, lambda f: lp[f - f0], lambda f: lk[f - f0], lambda f: 26)

def shot2_3(ctx, which):
    """2: 3.4-5.55 'Step one. Move your accomplice' FOCUS: R1 moving R2 like an object (waist-up side, tilt to the feet).
       3: 5.55-7.9 'about three inches from the window' FOCUS: the 3-inch gap (macro side, slow slide)."""
    (r1, m1, b1), (r2, m2, b2) = ctx['r1'], ctx['r2']
    F0, F1 = CUTS['2'][0], CUTS['3'][1]
    SP = 0.45; C0 = 2.92; C1 = 3.85
    f_set = F0 + int(round((C1 - C0) / SP * 24))
    s = lambda: seq(('pick_up_box', dict(start=C0, end=C1, speed=SP)), ('idle_still', dict(start=1.0, end=3.5, blend=0.45)))
    at = [4.55, IMPACT_Y + 0.02]; hd = -90.0
    for it in range(4):
        res = apply(r1, s(), F0, tuple(at), hd)
        # walk straight at the window: correct the heading by the direction of the carry walk
        bpy.context.scene.frame_set(F0); h0 = H(r1, 'Hips'); bpy.context.scene.frame_set(F0 + 40); h1 = H(r1, 'Hips')
        d = h1 - h0; err = math.degrees(math.atan2(d.y, -d.x))
        print('CARRY heading err', round(err, 1))
        if abs(err) > 2 and it < 2: hd += err; continue
        # carry frame: hands midpoint + hip yaw
        frames = list(range(F0, F1 + 1)); mids = []; yaws = []
        for f in frames:
            bpy.context.scene.frame_set(f)
            mids.append((palm(r1, 'R') + palm(r1, 'L')) / 2)
            side, fwd, _ = B.body_axes(r1); yaws.append(math.atan2(fwd.y, fwd.x))
        mids = smooth_vecs(mids, 2.0); yaws = np.convolve(np.pad(yaws, 6, mode='edge'), np.ones(13) / 13, 'valid')
        # Robber 2: one rigid pose; standing z when his feet are on the porch
        r2.matrix_world = ctx.setdefault('r2_obj0', r2.matrix_world.copy()); bpy.context.view_layer.update()     # same base every iteration
        r2_mannequin(r2, F0, F1 + 30, (0, 0), -90)
        bpy.context.scene.frame_set(F0); bpy.context.view_layer.update()
        lo, hi = bk.bbox(m2); z_stand = r2.location.z
        r2_base = r2.matrix_world.copy(); print('CARRY r2_base', it, tuple(round(x, 3) for x in r2_base.translation))
        hips2 = H(r2, 'Hips')
        # contact: R2's waist centre goes between R1's palms; lift reference frame = clip 2.8 s (hands at carry height)
        f_ref = F0
        z_ref = mids[f_ref - F0].z
        waist = hips2 + Vector((0, 0, 0.12))
        # in R1's yaw frame: R2's waist sits at the palm midpoint
        lift = 0.0
        # like moving a mannequin: R1 tips the stiff R2 back onto his heels against his own chest and walks him forward,
        # hands on his lower back; R2's heels stay on the pavement and slide (pushed like furniture - planned gag)
        TILT = math.radians(float(os.environ.get('TILT', '10')))
        Pb = eval_np(m2); Pb = Pb[Pb[:, 2] < FLOOR + 0.03]
        heel = Vector((float(Pb[:, 0].max()), float(Pb[:, 1].mean()), FLOOR))
        OFFY = float(os.environ.get('OFFY', '-0.2'))      # his head beside R1's head, not in his face
        f_land = f_set - 3
        def env(i, f): return max(0.0, ss(i / 7.0) * (1 - ss((f - f_land + 11) / 11.0)))
        def tilt_m(a):
            return Matrix.Translation(heel) @ Matrix.Rotation(a, 4, 'Y') @ Matrix.Translation(-heel)
        # R1 lifts him from behind by the belt / lower back: per frame, R2 sits just in front of R1 (hands and body),
        # his back touching R1's palms (1.5 mm); measured in 3 x 3 cm (z, y) bins so nothing of R2 is inside R1
        if it == 0 or 'pushes' not in ctx:
            from mathutils.bvhtree import BVHTree
            r1_sel = part_mask(m1, lambda n: True)
            r2.matrix_world = r2_base; bpy.context.scene.frame_set(F0); bpy.context.view_layer.update()
            tree2 = bvh_of(m2)                       # R2 is one rigid pose: his surface in base placement
            ctx['tree2_base'] = r2_base.copy()
            lo2, hi2 = bk.bbox(m2)
            TL = {}
            def place(i, f, push, a=0.0):
                m = mids[i]; dz = lift * env(i, f)
                return Matrix.Translation(Vector((m.x - push, m.y + OFFY, z_stand + dz)) - Vector((waist.x, waist.y, z_stand))) @ tilt_m(TL.get(i, TILT) * env(i, f)) @ Matrix.Translation(waist) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation(-waist)
            def min_sd(P):
                best = 1e9
                for p_ in P:
                    loc, nrm, _, d = tree2.find_nearest(Vector(p_), 0.3)
                    if loc is None: continue
                    sd = d if (Vector(p_) - loc).dot(nrm) >= 0 else (-d if inside_parity(tree2, Vector(p_)) else d)
                    best = min(best, sd)
                return best
            hR = part_mask(m1, lambda n: n.startswith('RightHand') or 'Fingers_R' in n)[r1_sel]
            hL = part_mask(m1, lambda n: n.startswith('LeftHand') or 'Fingers_L' in n)[r1_sel]
            def to_local(PW, i, f, push, a):
                Ti = np.array(place(i, f, push, a).inverted()); return PW @ Ti[:3, :3].T + Ti[:3, 3]
            def solve_push(PW, i, f, a):
                lo_, hi_ = 0.0, 0.45
                for _ in range(13):
                    mid = (lo_ + hi_) / 2; PL = to_local(PW, i, f, mid, a)
                    near = np.all((PL > np.array(lo2) - 0.05) & (PL < np.array(hi2) + 0.05), axis=1)
                    sd = min_sd(PL[near]) if near.any() else 1e9
                    if sd < 0.0018: lo_ = mid
                    else: hi_ = mid
                return hi_
            def hand_gap(PW, msk, i, f, push, a):
                PL = to_local(PW[msk], i, f, push, a)
                return min(tree2.find_nearest(Vector(p_), 0.5)[3] or 1.0 for p_ in PL)
            fr_c = frames[:f_land - F0 + 1]
            PWs = {}
            for i, f in enumerate(fr_c):
                bpy.context.scene.frame_set(f); bpy.context.view_layer.update(); PWs[f] = eval_np(m1)[r1_sel]
            # his back stays parallel to the line between R1's palms (so both palms rest on it); smoothed
            yaws_c = []
            for i, f in enumerate(fr_c):
                sc_ = bpy.context.scene; sc_.frame_set(f); d = palm(r1, 'R') - palm(r1, 'L')
                if d.y < 0: d = -d
                yaws_c.append(math.atan2(-d.x, d.y))
            g = np.exp(-0.5 * (np.arange(-6, 7) / 2.5) ** 2); g /= g.sum()
            yaws_c = np.clip(np.convolve(np.pad(np.array(yaws_c), 6, mode='edge'), g, 'valid'), -0.4, 0.4)
            # tip angle per frame: his back leans on R1's chest AND his lower back rests on R1's palms
            def hgap(i, f, t):
                TL[i] = t; pu = solve_push(PWs[f], i, f, yaws_c[i])
                return hand_gap(PWs[f], hL, i, f, pu, yaws_c[i])      # the pushing hand: his LEFT palm on R2's lower back
            tl = []
            for i, f in enumerate(fr_c):
                best = None
                for td in np.arange(1.0, 17.0, 1.5):
                    gg = hgap(i, f, math.radians(td))
                    if best is None or abs(gg - 0.0018) < abs(best[1] - 0.0018): best = (math.radians(td), gg)
                tl.append(best[0])
            g = np.exp(-0.5 * (np.arange(-4, 5) / 1.5) ** 2); g /= g.sum()
            tl = np.convolve(np.pad(np.array(tl), 4, mode='edge'), g, 'valid')
            for i in range(len(fr_c)): TL[i] = float(tl[i])
            print('CARRY tip deg', round(math.degrees(tl.min()), 1), round(math.degrees(tl.max()), 1))
            ctx['carry_tilt'] = tl
            for rnd in range(2):        # small turn so BOTH palms rest on his back: gap' = gap + da * y_hand (his frame)
                pushes = [solve_push(PWs[f], i, f, yaws_c[i]) for i, f in enumerate(fr_c)]
                new = []
                for i, f in enumerate(fr_c):
                    PW = PWs[f]; a = yaws_c[i]; pu = pushes[i]
                    gL = hand_gap(PW, hL, i, f, pu, a)
                    yL = float(to_local(PW[hL], i, f, pu, a)[:, 1].mean() - waist.y)
                    da = (0.0018 - gL) / yL if abs(yL) > 0.04 else 0.0      # turn him so his back meets the left palm
                    new.append(a + float(np.clip(da, -0.15, 0.15)))
                g = np.exp(-0.5 * (np.arange(-4, 5) / 1.5) ** 2); g /= g.sum()
                yaws_c = np.clip(np.convolve(np.pad(np.array(new), 4, mode='edge'), g, 'valid'), -0.4, 0.4)
                yaws_c = yaws_c * np.array([env(i, f) ** 2 for i, f in enumerate(fr_c)])     # square to the window as he lands
                print('CARRY yaw round', rnd, 'deg', round(math.degrees(yaws_c.min()), 1), round(math.degrees(yaws_c.max()), 1))
            pushes = [solve_push(PWs[f], i, f, yaws_c[i]) for i, f in enumerate(fr_c)]
            r2.matrix_world = r2_base; bpy.context.scene.frame_set(F0); bpy.context.view_layer.update()
            P2b = eval_np(m2); P2b = P2b[P2b[:, 2] > DOOR_Z0 - 0.02]
            if os.environ.get('CARRYDBG'):
                nm_ = []
                for o in m1:
                    gname = {g.index: g.name for g in o.vertex_groups}
                    nm_ += [mocap.canonical(gname.get(max(v.groups, key=lambda e: e.weight).group, '?')) if v.groups else '?' for v in o.data.vertices]
                nm_ = np.array(nm_)[r1_sel]
                for i, f in enumerate(fr_c):
                    PL = to_local(PWs[f], i, f, pushes[i], yaws_c[i]); idx = np.nonzero(np.all((PL > np.array(lo2) - 0.05) & (PL < np.array(hi2) + 0.05), axis=1))[0]
                    ds = [(tree2.find_nearest(Vector(PL[j]), 0.3)[3] or 1, j) for j in idx]
                    gr_ = hand_gap(PWs[f], hR, i, f, pushes[i], yaws_c[i]); gl_ = hand_gap(PWs[f], hL, i, f, pushes[i], yaws_c[i])
                    ds.sort(); print('CARRYDBG', f, 'R', round(gr_, 4), 'L', round(gl_, 4), round(pushes[i], 3), [(nm_[j], round(d, 4), round(PWs[f][j][2] - FLOOR, 2)) for d, j in ds[:1]], 'hands', round(min([d for d, j in ds if 'Hand' in nm_[j] or 'Fingers' in nm_[j]] or [1]), 4))
            ctx['carry_yaw'] = yaws_c
            p_ = np.array(pushes); g = np.exp(-0.5 * (np.arange(-4, 5) / 1.5) ** 2); g /= g.sum()
            sm = lambda v: np.convolve(np.pad(v, 4, mode='edge'), g, 'valid')
            s3 = np.convolve(np.pad(p_, 1, mode='edge'), [0.25, 0.5, 0.25], 'valid')
            ps = np.maximum(s3, p_ - 0.0006)         # contact every frame, lightly smoothed (no zigzag)
            ctx['pushes'] = ps; print('CARRY push range', round(ps.min(), 3), round(ps.max(), 3))
        PS = ctx['pushes']
        landed = None; mats = []
        for i, f in enumerate(frames):
            yaw = yaws[i]; m = mids[i]
            dz = lift * env(i, f)                           # lifted in the first 0.3 s, set down (feet first) at the end
            m = mids[min(i, f_land - F0)]                   # once set down he stays where he was put
            if landed is None and f >= f_land and dz <= 0.0005: landed = f
            Rz = Matrix()                                  # R2 keeps facing the window (-X), rigid
            Mw = Matrix.Translation(Vector((m.x - PS[min(i, len(PS) - 1)], m.y + OFFY, z_stand + dz))) @ Rz @ Matrix.Translation(-Vector((waist.x, waist.y, z_stand))) @ tilt_m(float(ctx['carry_tilt'][min(i, len(PS) - 1)]) * env(i, f)) @ Matrix.Translation(waist) @ Matrix.Rotation(float(ctx['carry_yaw'][min(i, len(PS) - 1)]), 4, 'Z') @ Matrix.Translation(-waist) @ r2_base
            if landed is not None: Mw = mats[frames.index(landed) - 1] if frames.index(landed) > 0 else Mw
            mats.append(Mw)
        if os.environ.get('CARRYMODE', 'solve') == 'chest':
            # R2 leans on R1's chest: ONE fixed offset in R1's chest frame (smooth by construction - the torso is
            # smooth mocap), from the median of the per-frame contact solution; blended in/out with the lift/set-down
            try: cb = bk.bone(r1, 'Spine2')
            except IndexError: cb = bk.bone(r1, 'Spine1')
            def chest(f):
                bpy.context.scene.frame_set(f); return r1.matrix_world @ r1.pose.bones[cb].matrix
            wf = [i for i, f in enumerate(frames) if env(i, f) > 0.999]
            Os = [chest(frames[i]).inverted() @ mats[i] for i in wf]
            tr = np.median(np.array([O.translation for O in Os]), axis=0)
            q0 = Os[len(Os) // 2].to_quaternion(); qs = [O.to_quaternion() for O in Os]
            qa = np.mean(np.array([q if q.dot(q0) >= 0 else -q for q in qs]), axis=0); qa = Quaternion(qa).normalized()
            O = Matrix.Translation(Vector(tr)) @ qa.to_matrix().to_4x4()
            ctx['carry_O'] = O
            def blend(A, B_, w):
                la, qa_, _ = A.decompose(); lb, qb, _ = B_.decompose()
                return Matrix.Translation(la.lerp(lb, w)) @ qa_.slerp(qb, w).to_matrix().to_4x4()
            new = []
            for i, f in enumerate(frames):
                w = env(i, f)
                if w <= 0.0: new.append(mats[i]); continue
                new.append(blend(mats[i], chest(f) @ O, w))
            # smooth 1-axis correction: slide him along +X (toward R1) so the left palm rests on his back (1.8 mm),
            # never letting any part of R1 into him (>= 1.2 mm clearance)
            Rb_i = ctx['tree2_base'].inverted(); sh = []; lims = []
            for i, f in enumerate(frames):
                if f >= (landed or f_set): sh.append(0.0); lims.append(1.0); continue
                bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
                PW = eval_np(m1)[r1_sel]
                Li = np.array((new[i] @ Rb_i).inverted()); PL = PW @ Li[:3, :3].T + Li[:3, 3]
                near = np.all((PL > np.array(lo2) - 0.05) & (PL < np.array(hi2) + 0.05), axis=1)
                msd = min_sd(PL[near]) if near.any() else 1.0
                gl = min(tree2.find_nearest(Vector(p_), 0.5)[3] or 1.0 for p_ in PL[hL])
                lims.append(msd - 0.0012); sh.append(min(gl - 0.0018, msd - 0.0012))
            sh = np.array(sh); lims = np.array(lims)
            shs = np.minimum(np.convolve(np.pad(sh, 2, mode='edge'), np.array([1, 4, 6, 4, 1]) / 16.0, 'valid'), lims)
            print('CARRY chest shift mm', round(shs.min() * 1000, 1), round(shs.max() * 1000, 1))
            mats = [Matrix.Translation(Vector((float(shs[i]), 0, 0))) @ new[i] for i in range(len(frames))]
        if os.environ.get('R2SMOOTH', '0') == '1':       # remove frame-to-frame zigzag of the solved path
            n_ = (landed or f_set) - F0
            T_ = np.array([m_.translation for m_ in mats[:n_ + 1]]); g5 = np.array([1, 4, 6, 4, 1]) / 16.0
            Ts = np.stack([np.convolve(np.pad(T_[:, k], 2, mode='edge'), g5, 'valid') for k in range(3)], 1)
            for i in range(1, n_):
                d_ = Vector(Ts[i] - T_[i]); mats[i] = Matrix.Translation(d_) @ mats[i]
        ctx['r2_mats'] = dict(zip(frames, mats)); ctx['landed'] = landed
        # where does his forehead end up? move R1's start so it is exactly 3 inches from the glass
        r2.matrix_world = mats[-1]; bpy.context.scene.frame_set(F1); bpy.context.view_layer.update()
        P = head_pts(r2, m2); fx = min(p.x for p in P); cy = sum(p.y for p in P) / len(P)
        allP = eval_np(m2); allP = allP[allP[:, 2] > DOOR_Z0]
        cy = sum(p.y for p in P) / len(P)
        gv = GLASS_X + 0.004 - allP[:, 0].min()
        for ff in range(F0, F1 + 1, 2):         # nothing of him touches the glass on the way in either
            r2.matrix_world = mats[ff - F0]; bpy.context.view_layer.update()
            Q = eval_np(m2); Q = Q[Q[:, 2] > bk.DOOR_Z[0]]
            if len(Q): gv = max(gv, GLASS_X + 0.004 - Q[:, 0].min())
        r2.matrix_world = mats[-1]; bpy.context.view_layer.update()
        ex = max(FOREHEAD_X - fx, gv); ey = IMPACT_Y - cy
        print('CARRY iter', it, 'forehead err', round(ex, 4), round(ey, 4), 'landed', landed)
        if abs(ex) < 0.002 and abs(ey) < 0.004: break
        at[0] += ex; at[1] += ey
    # bake Robber 2's rigid object transform (keyframes) - carried = one fixed offset to R1's hands
    r2.rotation_mode = 'QUATERNION'
    bake_world(r2, frames, lambda f: ctx['r2_mats'][f])
    ctx['r1_at'] = tuple(at)
    # R1's hands rest ON R2 (his flanks) while he carries him; they let go as he straightens up after setting him down
    lf = ctx['landed'] or f_set
    # (no IK: it flipped the elbows on this rig) - fingers auto-grip onto his back instead (UPDATES 2026-11-29 hands 2)
    finger_reach(r1, m1, list(range(F0, lf)), m2)
    face_seq(m2, [(F0, 'neutral')])                         # mannequin: blank face, no blinks
    blinks(m1, F0, F1, [(F0, 'angry'), (CUTS['3'][0] + 20, 'neutral')], 3)   # effort face while lifting
    if which == '2':
        f0, f1 = CUTS['2']
        def loc(f):
            u = (f - f0) / (f1 - f0); bpy.context.scene.frame_set(f)
            c = (H(r1, 'Spine1') + H(r2, 'Spine1')) / 2
            p = c + Vector((-0.95, -1.3, lerp(0.14, 0.04, u))); p.x = min(max(p.x, 3.22), 4.3)   # 3/4 front, outside the glass
            return p
        def look(f):
            u = (f - f0) / (f1 - f0); bpy.context.scene.frame_set(f)
            c = (H(r1, 'Spine1') + H(r2, 'Spine1')) / 2
            feet = (H(r2, 'LeftFoot') + H(r2, 'RightFoot')) / 2
            k = ss((u - 0.35) / 0.2) * (1 - ss((u - 0.72) / 0.2))      # quick tilt down to his dangling feet and back
            return c.lerp(feet + Vector((0, 0, 0.12)), k * 0.85) + Vector((0, 0, 0.05))
        lp = smooth_vecs([loc(f) for f in range(f0, f1 + 1)], 2.5); lk = smooth_vecs([look(f) for f in range(f0, f1 + 1)], 1.5)
        cam_track(f0, f1, lambda f: lp[f - f0], lambda f: lk[f - f0], lambda f: 26)
    else:
        f0, f1 = CUTS['3']
        measure_props(ctx)
        def loc(f):
            u = (f - f0) / (f1 - f0)
            e = 0.6 * ss(u) + 0.4 * u          # eased + a constant drift: never still at the ends
            return Vector((lerp(3.27, 3.19, e), IMPACT_Y - lerp(0.6, 0.5, u), HEAD_Z + 0.04))
        def look(f):          # the gap (glass at 3.01, forehead ~3.09) stays in the middle of the frame
            u = (f - f0) / (f1 - f0); e = 0.6 * ss(u) + 0.4 * u
            return Vector((lerp(3.095, 3.085, e), IMPACT_Y, HEAD_Z + 0.0))
        cam_track(f0, f1, loc, look, lambda f: 34)

def measure_props(ctx):
    """3": white line with end ticks between his forehead and the glass, label above, tape measure slides in under it.
    pinned in 3D next to the gap. Pops in on 'three' (5.82 s), stays ~1.3 s."""
    (r2, m2, b2) = ctx['r2']
    f_in = fr(5.82); f_out = fr(5.82 + 1.3)
    bpy.context.scene.frame_set(f_in)
    P = head_pts(r2, m2); fp = min(P, key=lambda p: p.x)
    z = fp.z; y = IMPACT_Y - 0.13
    FX = fp.x
    root, parts = bk.measure_line('MEASURE3', FX - GLASS_X)
    root.location = (GLASS_X, y, z); root.rotation_euler = (0, 0, 0)   # along +X, faces -Y (toward the camera side)
    lab = bk.label('3"', 'LAB3', 0.035); lab.location = ((GLASS_X + FX) / 2, y, z + 0.03)
    TS = 0.42; ox = GLASS_X + 0.065 * TS + 0.002
    tape, blade = bk.make_tape_measure(); tape.scale = (TS,) * 3
    blade.scale.x = (FX - ox) / TS
    for o in (root, lab):
        pop_scale(o, f_in, f_out)
    # tape: slides in from the camera side under the line
    for f, yy in ((f_in - 1, y - 0.25), (f_in + 8, y), (f_out - 4, y), (f_out, y - 0.25)):
        tape.location = (ox, yy, z - 0.034); tape.keyframe_insert('location', frame=f)
    for f, s in ((f_in - 1, 0.001), (f_in, TS), (f_out - 1, TS), (f_out, 0.001)):
        tape.scale = (s,) * 3; tape.keyframe_insert('scale', frame=f)
    ctx['measure'] = [root, lab, tape]

def make_pile(base, h, R3):
    """loose building material on the pavement: a hollow cinder block with bricks on it, total height h (the top is
    where the big brick rests). Built props, PS1 32 px textures."""
    import bmesh as _bm
    conc = B.mat('cinder', (0.5, 0.5, 0.48), rough=0.95, img=B.noise_image('cinder_tex', (0.5, 0.5, 0.48), 0.05, 32, 21))
    parts = []
    yaw = math.atan2(R3.col[0].y, R3.col[0].x)
    BH = 0.068
    nb = max(0, int((h - 0.15) // BH)); hb = h - nb * BH       # block height absorbs the rest (0.15-0.22 m)
    bm = _bm.new(); _bm.ops.create_cube(bm, size=1); _bm.ops.scale(bm, vec=(0.39, 0.19, hb), verts=bm.verts)
    _bm.ops.bevel(bm, geom=bm.edges[:], offset=0.004, segments=1, affect='EDGES')
    o = B.obj_from_bm(bm, 'CINDER', conc); o.location = base + Vector((0, 0, hb / 2)); o.rotation_euler.z = yaw; parts.append(o)
    for p_ in o.data.polygons: p_.use_smooth = False
    for i in range(nb):
        b = bk.make_brick('PILE_BRICK%d' % i); b.location = base + Vector((0, 0, hb + BH * i + BH / 2)); b.rotation_euler.z = yaw + (0.08 if i % 2 else -0.05)
        b.scale = (0.74, 0.73, 0.756); parts.append(b)     # standard 21.5 x 10.2 x 6.8 cm bricks (the hero brick is the big 15 lb one)
    return parts

def fit_in_palm(arm, meshes, side, obj, hold_fn, frames, d_hint, gap=0.0015):
    """slide the held object along d (palm normal guess, hand-bone space) until its surface is 1.5 mm from the palm
    skin with no finger inside it (checked on every hold frame; one fixed offset)."""
    from mathutils.bvhtree import BVHTree
    hm = part_mask(meshes, lambda n: n.startswith(side + 'Hand'))
    me = obj.data; vs = [v.co.copy() for v in me.vertices]; fs = [list(p_.vertices) for p_ in me.polygons]
    S = Matrix.Diagonal(obj.scale.to_4d())
    def worst(t):
        w = 1e9
        for f in frames[::3]:
            bpy.context.scene.frame_set(f); M = hold_fn(f) @ Matrix.Translation(d_hint * t) @ S
            tree = BVHTree.FromPolygons([M @ v for v in vs], fs)
            sd, loc, nrm = signed_gap(tree, eval_np(meshes)[hm])
            w = min(w, sd)
        return w
    lo_, hi_ = -0.08, 0.08
    for _ in range(16):           # bisection on the offset: closest skin point exactly `gap` outside the surface
        mid = (lo_ + hi_) / 2
        if worst(mid) < gap: lo_ = mid
        else: hi_ = mid
    return hi_

def box_sd(obj, M, P):
    """signed distance of points P (world, Nx3) to the brick as a box (its local bbox x scale) placed at matrix M
    (no scale in M). Exact for a box; the brick is a bevelled box."""
    co = np.array([v.co for v in obj.data.vertices]); h = (co.max(0) - co.min(0)) / 2 * np.array(obj.scale); c = (co.max(0) + co.min(0)) / 2 * np.array(obj.scale)
    Mi = np.array(M.inverted()); L = P @ Mi[:3, :3].T + Mi[:3, 3] - c
    r = 0.006 * float(min(obj.scale))                 # the brick's edge bevel: a rounded box
    q = np.abs(L) - (h - r)
    return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r

def palm_dir_fit(arm, meshes, side, obj, hold_fn, f, gap=0.0015, frames=None):
    """fingers have no mocap, so the hand is rigid around the hand bone: at one frame, try 26 directions (hand-bone
    space) and slide the object out from the palm point along each until the skin is `gap` outside its surface; keep
    the direction where it sits deepest in the hand (= in the palm, fingers around it)."""
    from mathutils.bvhtree import BVHTree
    cases = []
    for ff in (frames or [f]):          # every hold frame: fingers AND anything else of his body near the brick
        bpy.context.scene.frame_set(ff); bpy.context.view_layer.update()
        P = eval_np(meshes); M0 = hold_fn(ff); c_ = np.array(M0.translation); cases.append((M0, P[np.linalg.norm(P - c_, axis=1) < 0.4]))
    def g(d, t):
        return min(box_sd(obj, M0 @ Matrix.Translation(d * t), P).min() for M0, P in cases)
    best = None
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if dx == dy == dz == 0: continue
                d = Vector((dx, dy, dz)).normalized()
                lo_, hi_ = 0.0, 0.2
                if g(d, hi_) < gap: continue
                for _ in range(14):
                    mid = (lo_ + hi_) / 2
                    if g(d, mid) < gap: lo_ = mid
                    else: hi_ = mid
                if best is None or hi_ < best[1]: best = (d, hi_)
    # refine against the real (bevelled, chipped) mesh: nearest skin 1.5 mm from its surface, nothing inside it
    d, t = best
    vs = np.array([v.co for v in obj.data.vertices]) * np.array(obj.scale); fs = [list(p_.vertices) for p_ in obj.data.polygons]
    tree = BVHTree.FromPolygons([Vector(v) for v in vs], fs)
    def real_gap(t):
        w = 1e9
        for M0, P in cases:
            Mi = np.array((M0 @ Matrix.Translation(d * t)).inverted()); PL = P @ Mi[:3, :3].T + Mi[:3, 3]
            PL = PL[np.all(np.abs(PL) < 0.25, axis=1)]
            for p_ in PL:
                loc, nrm, _, dd = tree.find_nearest(Vector(p_), 0.05)
                if loc is None: continue
                sd = dd if (Vector(p_) - loc).dot(nrm) >= 0 else (-dd if inside_parity(tree, Vector(p_)) else dd)
                w = min(w, sd)
        return w
    for _ in range(8):
        e = real_gap(t) - gap
        if abs(e) < 0.0004: break
        t -= e * 0.9
    print('PALM dir', tuple(round(x, 2) for x in d), 'dist', round(t, 4), 'real gap', round(real_gap(t), 4))
    return d, t

def shot4(ctx):
    """7.9-10.45 'Step two. Take a fifteen pound brick,' FOCUS: the brick (macro on the hands lifting it, follow up)."""
    f0, f1 = CUTS['4']; (r1, m1, b1), (r2, m2, b2) = ctx['r1'], ctx['r2']
    # R2 stays where he was put (one held pose)
    r2_mannequin(r2, f0, CUTS['7'][1], (0, 0), -90); r2_place_forehead(r2, m2, f0)
    face_seq(m2, [(f0, 'neutral')])
    s = lambda: seq(('pick_up_box', dict(start=0.85, end=3.35)))
    # he walks to the brick, picks it up and turns back toward the window: heading chosen so he ends facing -X
    at = [4.4, IMPACT_Y + 0.9]; hd = 37.0
    for it in range(3):
        res = apply(r1, s(), f0, tuple(at), hd, sigma=3.0)
        side, fwd, _ = B.body_axes(r1, f1)
        err = math.degrees(math.atan2(fwd.cross(Vector((-1, 0, 0))).z, fwd.dot(Vector((-1, 0, 0)))))
        print('BRICK heading err', round(err, 1))
        if abs(err) < 3: break
        hd += err
    frames = list(range(f0, f1 + 1))
    # lowest hands = grab
    lows = []
    for f in frames:
        bpy.context.scene.frame_set(f); lows.append(((palm(r1, 'R') + palm(r1, 'L')) / 2).z)
    fg = frames[int(np.argmin(lows))]
    brick = bk.make_brick(); ctx['brick'] = brick; brick.scale = (0.62, 0.8, 0.85)   # 18 x 11 x 7.6 cm
    def hold_frame(f):                       # right palm point + right hand bone rotation (same grip as shot 5)
        bpy.context.scene.frame_set(f)
        M = bone_mat(r1, 'RightHand'); p = palm(r1, 'R')
        return Matrix.Translation(p) @ M.to_3x3().normalized().to_4x4()
    Hg = hold_frame(fg)
    # brick lies FLAT on the pile at the grab: its axes = R1's heading (yaw only), expressed in the hand frame
    side, fwd, _ = B.body_axes(r1, fg); yaw = math.atan2(side.y, side.x)
    flat = Matrix.Rotation(yaw, 4, 'Z')
    off0 = Hg.to_3x3().to_4x4().inverted() @ flat
    d_hint, t = palm_dir_fit(r1, m1, 'Right', brick, lambda f: hold_frame(f) @ off0, fg, frames=list(range(fg, f1 + 1, 2)))
    off = off0 @ Matrix.Translation(d_hint * t)
    rest = hold_frame(fg) @ off
    bake_world(brick, frames, lambda f: rest if f <= fg else hold_frame(f) @ off)
    ctx['brick_grab'] = fg
    bpy.context.scene.frame_set(f0); bpy.context.view_layer.update()
    bot = min((brick.matrix_world @ Vector(v.co[:]) ).z for v in brick.data.vertices) if False else None
    Mb = brick.matrix_world; co = np.array([v.co for v in brick.data.vertices]) * np.array(brick.scale)
    bot = float((co @ np.array(Mb.to_3x3().normalized()).T + np.array(Mb.translation))[:, 2].min())
    ctx['pile'] = make_pile(Vector((rest.translation.x, rest.translation.y, FLOOR)), bot - FLOOR, flat.to_3x3())
    print('BRICK one-hand grip', tuple(round(x, 2) for x in d_hint), round(t, 4), 'pile h', round(bot - FLOOR, 3))
    # 15 lb label next to the brick, pops in on 'fifteen' (9.42 s), stays ~1.2 s
    lab = bk.label('15 lb', 'LAB15', 0.05); f_in = fr(9.42); f_out = min(f1 + 6, fr(9.42 + 1.2))
    lab.parent = brick; lab.location = (0, -0.0, 0.10)
    pop_scale(lab, f_in, f_out)
    blinks(m1, f0, f1, [(f0, 'neutral'), (fg - 4, 'angry'), (fg + 18, 'neutral')], 4)
    def loc(f):
        u = (f - f0) / (f1 - f0); bpy.context.scene.frame_set(f)
        b = brick.matrix_world.translation
        return b + Vector((lerp(-0.75, -0.95, u), lerp(-1.25, -1.05, ss(u)), lerp(0.55, 0.35, ss(u))))
    def look(f):
        bpy.context.scene.frame_set(f); return brick.matrix_world.translation + Vector((0, 0, 0.06))
    lp = smooth_vecs([loc(f) for f in frames], 5); lk = smooth_vecs([look(f) for f in frames], 4)
    cam_track(f0, f1, lambda f: lp[f - f0], lambda f: lk[f - f0], lambda f: 30)

def shot5(ctx, render_cam=True):
    """10.45-12.6 'and throw it at your partner's head.' FOCUS: R1's face winding up, then the brick in flight
    (camera rides with it to the back of R2's head). Dotted trajectory + target circle ~0.8 s."""
    f0, f1 = CUTS['5']; (r1, m1, b1), (r2, m2, b2) = ctx['r1'], ctx['r2']
    r2_mannequin(r2, f0, CUTS['7'][1], (0, 0), -90); r2_place_forehead(r2, m2, f0)
    face_seq(m2, [(f0, 'neutral')])
    REL_CLIP, REL_T = 3.03, 11.30
    c0 = REL_CLIP - (REL_T - 10.45)
    s = lambda: seq(('throw', dict(start=c0, end=4.6)))
    bpy.context.scene.frame_set(f0); P = head_pts(r2, m2); hc = sum(P, Vector()) / len(P); hback = max(p.x for p in P)
    at = (hc.x + 1.75, hc.y + 0.12)
    res = apply(r1, s(), f0, at, -90, sigma=1.2)
    f_rel = fr(REL_T); f_hit = f1 + 1      # hard cut exactly on impact
    brick = bk.make_brick(); ctx['brick'] = brick; brick.scale = (0.62, 0.8, 0.85)    # same brick as shot 4
    def hold_frame(f):
        bpy.context.scene.frame_set(f)
        M = bone_mat(r1, 'RightHand'); p = palm(r1, 'R')
        R = M.to_3x3().normalized()
        return Matrix.Translation(p) @ R.to_4x4()
    # brick in the right palm: long side across the palm, pushed out by half its thickness from the palm (one offset)
    off0 = Matrix.Rotation(math.radians(90), 4, 'Y')
    bpy.context.scene.frame_set(f_rel - 8); Mh = hold_frame(f_rel - 8)
    # palm normal guess (hand space): from the hand bone toward the middle of the fingers' inner side
    d_hint, t = palm_dir_fit(r1, m1, 'Right', brick, lambda f: hold_frame(f) @ off0, f_rel - 8, frames=list(range(f0, f_rel + 1, 2)))
    off = off0 @ Matrix.Translation(d_hint * t)
    print('PALM fit', round(t, 4))
    rel_M = hold_frame(f_rel) @ off
    p_rel = rel_M.translation
    target = Vector((hback + 0.034, hc.y, hc.z + 0.02))       # back of his head (brick half-thickness away)
    # flight: slow motion (object-follow), eased; parabola with a 12 cm arc
    nfl = f_hit - f_rel
    def flight(f):
        u = (f - f_rel) / nfl; p = p_rel.lerp(target, u) + Vector((0, 0, 0.12 * 4 * u * (1 - u)))
        R = rel_M.to_3x3().to_4x4() @ Matrix.Rotation(-u * math.radians(200), 4, 'Y')
        return Matrix.Translation(p) @ R
    bake_world(brick, list(range(f0, f1 + 1)), lambda f: hold_frame(f) @ off if f <= f_rel else flight(f))
    from mathutils.bvhtree import BVHTree
    for _ in range(30):         # at the cut the brick just touches the back of his head, never inside it
        bpy.context.scene.frame_set(f1); bpy.context.view_layer.update()
        M = brick.matrix_world; loc_, q_, _s = M.decompose()
        P2 = eval_np(m2); P2 = P2[np.linalg.norm(P2 - np.array(M.translation), axis=1) < 0.3]
        sd = box_sd(brick, Matrix.Translation(loc_) @ q_.to_matrix().to_4x4(), P2).min()
        print('IMPACT gap', round(sd, 4))
        if sd > 0.0005: break
        target.x += max(0.003, -sd + 0.001)
        bake_world(brick, list(range(f_rel + 1, f1 + 1)), flight)
    ctx.update(f_rel=f_rel, target=target, p_rel=p_rel)
    # dotted trajectory + target circle (10.95 -> ~11.75 s), gone before the brick lands
    dots = []; wm = bk.emit_mat('measure_white', (1, 1, 1), 1.0); rm = bk.emit_mat('target_red', (1.0, 0.08, 0.05), 1.2)
    fa, fb = fr(10.95), fr(11.75)
    for i in range(1, 12):
        u = i / 12; p = p_rel.lerp(target, u) + Vector((0, 0, 0.12 * 4 * u * (1 - u)))
        bm = __import__('bmesh').new(); __import__('bmesh').ops.create_icosphere(bm, subdivisions=1, radius=0.009)
        d = B.obj_from_bm(bm, 'DOT%02d' % i, wm); d.location = p; d.visible_shadow = False
        pop_scale(d, fa + i, fb, dur=2); dots.append(d)
    import bmesh as _bm
    bm = _bm.new(); _bm.ops.create_circle(bm, segments=24, radius=0.075)
    ring = []
    for r_, m_ in ((0.075, rm), (0.03, rm)):
        bm = _bm.new(); g = _bm.ops.create_circle(bm, segments=24, radius=r_)
        ex = _bm.ops.extrude_edge_only(bm, edges=bm.edges[:]);
        for v in [e for e in ex['geom'] if isinstance(e, _bm.types.BMVert)]: v.co *= (r_ - 0.009) / r_
        o = B.obj_from_bm(bm, 'TARGET', m_); o.rotation_euler = (0, math.radians(90), 0)
        o.location = target + Vector((0.012, 0, 0)); o.visible_shadow = False; pop_scale(o, fa + 4, fb); ring.append(o)
    blinks(m1, f0, f1, [(f0, 'angry')], 5)
    if not render_cam: return
    fr_ = list(range(f0, f1 + 1))
    def loc(f):          # behind the thrower (over his left shoulder), then glide in to the back of R2's head
        bpy.context.scene.frame_set(f)
        ots = H(r1, 'Head') + Vector((1.45, -0.55, 0.3))
        close = target + Vector((0.42, -0.26, 0.07))
        u = ss((f - f_rel) / max(1, f1 - f_rel))
        return ots.lerp(close, u) if f > f_rel else ots
    def look(f):
        bpy.context.scene.frame_set(f); b = brick.matrix_world.translation
        if f <= f_rel: return H(r2, 'Head').lerp(b, 0.5)
        return b.lerp(target, 0.4 + 0.6 * ss((f - f_rel) / max(1, f1 - f_rel)))
    lp = smooth_vecs([loc(f) for f in fr_], 2.0); lk = smooth_vecs([look(f) for f in fr_], 1.5)
    cam_track(f0, f1, lambda f: lp[f - f0], lambda f: lk[f - f0], lambda f: lerp(24, 42, ss((f - f_rel) / max(1, f1 - f_rel))))

def shot6_7(ctx, which):
    """6: 12.6-15.45 'The force will push his hard head into the glass,' FOCUS: his head breaking the glass (inside,
       slow motion, shards toward the lens, slow pull-back). 7: 15.45-18.3 'thereby opening an entranceway.'
       FOCUS: the hole / his head through it (dizzy, birds, bump), R1 peeks in and nods proudly; slow push-in."""
    (r1, m1, b1), (r2, m2, b2) = ctx['r1'], ctx['r2']
    F0 = CUTS['6'][0]; F1 = CUTS['7'][1]
    # Robber 2: stunned stand (idle mocap) + lean forward from the ankles into the glass (rig object rotation)
    res = apply(r2, seq(('idle_still', dict(start=2.0, end=8.0, speed=0.8))), F0, (0, 0), -90, sigma=2.0, up=False)
    r2_place_forehead(r2, m2, F0)
    pane = make_pane()
    # physics time: 5x slow motion for the first 1.4 s of the shot, then ramps to real time
    def tau(f):
        t = (f - F0) / 24.0
        if t < 1.4: return t / 5.0
        return 1.4 / 5.0 + (t - 1.4) * lerp(0.2, 1.0, ss((t - 1.4) / 0.8)) if t < 2.2 else 1.4 / 5.0 + 0.8 * 0.6 + (t - 2.2)
    pane.simulate(tau, F0, F1)
    bpy.context.scene.frame_set(F0)
    lo, hi = bk.bbox(m2)
    Pf = eval_np(m2); Pf = Pf[Pf[:, 2] < FLOOR + 0.06]
    piv = Vector((Pf[:, 0].min() + 0.01, IMPACT_Y, FLOOR))       # pivot at the toe tips
    base = r2.matrix_world.copy()
    LEAN = math.radians(7.5)
    def lean(f):
        t = tau(f)
        a = LEAN * ease_out(t / 0.12) if t < 0.12 else LEAN * (1 - 0.06 * math.sin(min(1, (t - 0.12) / 0.3) * math.pi))
        sag = math.radians(1.2) * ss((t - 0.6) / 0.5)    # then sags a little into the hole
        return a + sag
    def mat_r2(f):
        R = Matrix.Translation(piv) @ Matrix.Rotation(-(lean(f)), 4, 'Y') @ Matrix.Translation(-piv)
        return R @ base
    # he faces -X: rotating about +Y by a negative angle tips the head toward -X
    bake_world(r2, list(range(F0, F1 + 1)), mat_r2)
    zfix = {}
    for f in range(F0, F1 + 1):            # toes stay ON the porch while he tips (lowest skin point = floor + 1 mm)
        bpy.context.scene.frame_set(f); bpy.context.view_layer.update()
        P_ = eval_np(m2); P_ = P_[P_[:, 2] < FLOOR + 0.25]
        zfix[f] = FLOOR + 0.001 - P_[:, 2].min()
    zs = smooth_vecs([Vector((0, 0, zfix[f])) for f in range(F0, F1 + 1)], 1.0)
    bake_world(r2, list(range(F0, F1 + 1)), lambda f: Matrix.Translation(zs[f - F0]) @ mat_r2(f))
    level_head(r2, range(F0, F1 + 1), max_roll=18.0)
    fr_ = list(range(F0, F1 + 1))
    for bn_ in ('Neck', 'Head'):       # head nearly in line with the spine (reviewer: neck read as broken)
        pbn = r2.pose.bones[bk.bone(r2, bn_)]; qs_ = []
        for f in fr_:
            bpy.context.scene.frame_set(f); qs_.append(pbn.matrix_basis.to_quaternion())
        pbn.rotation_mode = 'QUATERNION'
        for f, q in zip(fr_, qs_):
            pbn.rotation_quaternion = Quaternion().slerp(q, 0.3); pbn.keyframe_insert('rotation_quaternion', frame=f)
    hb2 = r2.pose.bones[bk.bone(r2, 'Head')]
    Q = []
    for f in fr_: bpy.context.scene.frame_set(f); Q.append(np.array(hb2.rotation_quaternion))
    Q = np.array(Q)
    for i in range(1, len(Q)):
        if Q[i] @ Q[i - 1] < 0: Q[i] = -Q[i]
    k = np.exp(-0.5 * (np.arange(-6, 7) / 2.5) ** 2); k /= k.sum()
    Qs = np.array([np.convolve(np.pad(Q[:, j], 6, mode='edge'), k, 'valid') for j in range(4)]).T
    for f, q in zip(fr_, Qs):
        hb2.rotation_quaternion = q / np.linalg.norm(q); hb2.keyframe_insert('rotation_quaternion', frame=f)
    face_seq(m2, [(F0, 'shocked'), (F0 + 8, 'eyes closed')])
    # bump swells on the back-top of his head
    bump = make_bump(r2); place_bump(bump, r2, m2, F0)
    for f, s in ((F0, 0.001), (F0 + 10, 0.001), (F0 + 40, 0.9), (F0 + 48, 1.05), (CUTS['7'][0], 1.0)):
        bump.scale = (s,) * 3; bump.keyframe_insert('scale', frame=f)
    # tooth spinning past the camera, then tinks onto the floor; a few cartoon blood drops among the shards
    tooth = bk.make_tooth(); tooth.rotation_mode = 'XYZ'
    bpy.context.scene.frame_set(F0 + 6)
    P = head_pts(r2, m2); mouth = min(P, key=lambda p: p.x + 0.4 * abs(p.z - (HEAD_Z - 0.09)))
    p0 = Vector((GLASS_X - 0.05, mouth.y, HEAD_Z - 0.10)); v0 = Vector((-1.7, 0.45, 0.9))
    for f in range(F0, F1 + 1):
        t = max(0.0, tau(f) - tau(F0 + 6))
        p = p0 + v0 * t + Vector((0, 0, -4.9 * t * t))
        if p.z < FLOOR + 0.004: p.z = FLOOR + 0.004
        tooth.location = p; tooth.rotation_euler = (t * 40, t * 25, 0) if p.z > FLOOR + 0.005 else (math.radians(90), 0, 0.6)
        tooth.hide_render = f < F0 + 6
        for k in ('location', 'rotation_euler', 'hide_render'): tooth.keyframe_insert(k, frame=f)
    drops = []
    rng = np.random.default_rng(9)
    for i in range(5):
        d = bk.make_drop('DROP%d' % i, 0.005 + 0.002 * rng.random())
        q0 = Vector((GLASS_X - 0.04, IMPACT_Y + rng.uniform(-0.08, 0.08), HEAD_Z + rng.uniform(-0.05, 0.05)))
        v = Vector((-rng.uniform(1.0, 2.0), rng.uniform(-0.5, 0.5), rng.uniform(0.2, 0.8)))
        for f in range(F0, F1 + 1):
            t = max(0.0, tau(f) - tau(F0 + 4))
            p = q0 + v * t + Vector((0, 0, -4.9 * t * t))
            landed = p.z <= FLOOR + 0.003
            if landed: p.z = FLOOR + 0.002
            d.location = p; d.scale = (1.6, 1.6, 0.25) if landed else (1, 1, 1)
            d.hide_render = f < F0 + 4
            for k in ('location', 'scale', 'hide_render'): d.keyframe_insert(k, frame=f)
        drops.append(d)
    ctx.update(pane=pane, tooth=tooth, drops=drops, bump=bump)
    # R1 (shot 7): beside the hole outside, leans in toward the camera, thumbs-up (fist, thumb up) and a wink
    f7 = CUTS['7'][0]
    g_at = f7 + 8
    CL7 = os.environ.get('CLIP7', 'wave'); CS7 = float(os.environ.get('CS7', '3.2')); CE7 = float(os.environ.get('CE7', '3.75'))
    s1 = seq(('idle_still', dict(start=0.5, end=0.5 + (g_at - F0) / 24 * 0.8 + 0.4, speed=0.8)),
             (CL7, dict(start=CS7, end=CE7, speed=float(os.environ.get('SP7', '0.7')), blend=0.4, hold=float(os.environ.get('HO7', '3')))))
    r1res = apply(r1, s1, F0, (GLASS_X + float(os.environ.get('X7', '0.6')), IMPACT_Y + float(os.environ.get('Y7', '0.2'))), float(os.environ.get('HD7', '-90')), sigma=2.0)
    cam_pos_7 = Vector((GLASS_X - 1.0, IMPACT_Y + 0.25, HEAD_Z - 0.05))
    B.look_at(r1, range(f7, F1 + 1), lambda f: cam_pos_7, lambda f: ss((f - f7 - 4) / 10), max_yaw=45, max_pitch=15)
    level_head(r1, range(f7, F1 + 1))
    # THUMBS-UP: the PSX rigged hand (assets/characters/psx/psx_rigged_hand) posed as a fist with the thumb up,
    # mirrored to a right hand and fixed on his right wrist; his own mitten hand is shrunk away inside it
    import psx_thumb
    wb = r1.pose.bones['Wrist_R']; wb.rotation_mode = 'QUATERNION'
    for f in (F0, F1):
        wb.scale = (0.02, 0.02, 0.02); wb.keyframe_insert('scale', frame=f)
    fa = r1.pose.bones['Forearm_R']
    def _w(f): return r1.matrix_world @ fa.tail
    def _a(f): return (r1.matrix_world @ fa.tail) - (r1.matrix_world @ fa.head)
    def _in(f):
        W = r1.matrix_world.to_3x3(); side, fwd, mid = B.body_axes(r1, f)
        return -side if side.y > 0 else side          # toward his left (he faces -X, his left is -Y)
    # fist turned toward the camera (wrist bent ~60 deg forward, inside the 80 deg limit), thumb straight up
    th_arm, th_me = psx_thumb.attach_thumbs_up(r1, list(range(f7, F1 + 1)), _w, lambda f: (_a(f).normalized() * 0.5 + Vector((-0.87, 0, 0))).normalized(),
                                               lambda f: Vector((0, 1, 0)), 0.19)
    for f, v in ((F0, True), (f7 - 1, True), (f7, False)):
        th_me.hide_render = v; th_me.keyframe_insert('hide_render', frame=f)
    ctx['thumb_hand'] = th_me
    for o_ in m1:            # R1 is not at the window during the hit (shot 6): he steps up for shot 7
        for f, v in ((F0, True), (f7 - 1, True), (f7, False)):
            o_.hide_render = v; o_.keyframe_insert('hide_render', frame=f)
    face_seq(m1, [(F0, 'neutral'), (f7 + 6, 'big grin'), (g_at + 18, 'wink'), (g_at + 30, 'big grin'), (g_at + 40, 'wink'), (g_at + 50, 'big grin')])
    # birds circling his head
    birds = []
    for i in range(3):
        bd = bk.make_bird('BIRD%d' % i, ((1.0, 0.85, 0.1), (0.3, 0.7, 1.0), (1.0, 0.55, 0.15))[i]); birds.append(bd)
        wl = [c for c in bd.children if c.name.endswith(('_wingL', '_wingR'))]
        for f in range(F0, F1 + 1):
            bpy.context.scene.frame_set(f)
            hp = H(r2, 'Head', None); P = None
            t = (f - F0) / 24.0
            a = t * 3.2 + i * 2 * math.pi / 3
            c = hp + Vector((0, 0, 0.27))
            bd.location = c + Vector((math.cos(a) * 0.17, math.sin(a) * 0.17, 0.02 * math.sin(a * 2)))
            bd.rotation_euler = (0, 0, a + math.pi / 2)
            bd.hide_render = f < F0 + 30
            for k in ('location', 'rotation_euler', 'hide_render'): bd.keyframe_insert(k, frame=f)
            for ch in bd.children_recursive:
                ch.hide_render = f < F0 + 30; ch.keyframe_insert('hide_render', frame=f)
            for w in wl:
                s_ = 1 if w.name.endswith('L') else -1
                w.rotation_euler = (s_ * math.radians(35) * math.sin(f * 1.6), 0, 0); w.keyframe_insert('rotation_euler', frame=f)
    ctx['birds'] = birds
    if which == '6':
        f0, f1 = CUTS['6']
        def loc(f):
            u = (f - f0) / (f1 - f0)
            return Vector((lerp(GLASS_X - 0.6, GLASS_X - 1.25, ease_out(u)), IMPACT_Y + lerp(0.3, 0.5, u), HEAD_Z - lerp(0.04, 0.12, u)))
        look = lambda f: Vector((GLASS_X, IMPACT_Y, HEAD_Z - 0.06))
        cam_track(f0, f1, loc, look, lambda f: lerp(42, 24, ss((f - f0) / 30)), roll_fn=lambda f: lerp(-8, -4, (f - f0) / (f1 - f0)))
    else:
        f0, f1 = CUTS['7']
        bpy.context.scene.frame_set(f0 + 30); tgt = (H(r2, 'Head') * 0.5 + H(r1, 'Head') * 0.5) + Vector((0, 0, -0.04))
        bpy.context.scene.frame_set(f0 + 40)
        th = ctx['thumb_hand']; hb_ = sum((th.matrix_world @ Vector(b) for b in th.bound_box), Vector()) / 8
        tgt2 = H(r1, 'Head') * 0.5 + hb_ * 0.5            # his wink + the thumbs-up
        def loc(f):        # inside the bank, looking out through the broken hole; pushes in on R1's thumbs-up + wink
            u = ss((f - (f0 + 10)) / 26)
            return tgt.lerp(tgt2, u) + Vector((lerp(-1.9, -1.7, u) - 0.12 * (f - f0) / (f1 - f0), 0.24 * u, -0.04))
        look = lambda f: tgt.lerp(tgt2, ss((f - (f0 + 10)) / 26))
        cam_track(f0, f1, loc, look, lambda f: lerp(26, 36, ss((f - (f0 + 10)) / 26)))

def build(shot):
    S, L, r1, r2 = base_scene()
    ctx = dict(S=S, L=L, r1=r1, r2=r2)
    if shot != '6' and shot != '7':
        ctx['pane'] = pane = make_pane(); place_pane_static(pane)
    if shot == '1': shot1(ctx)
    elif shot in ('2', '3'): shot2_3(ctx, shot)
    elif shot == '4': shot4(ctx)
    elif shot == '5': shot5(ctx)
    elif shot in ('6', '7'): shot6_7(ctx, shot)
    bpy.context.scene.frame_set(CUTS[shot][0])
    return ctx

def ps1_pass(ctx):
    S = ctx['S']
    ps1.textures(S['bank'], 128); ps1.decimate(S['bank'], 0.5); ps1.wobble(S['bank'])
    props = [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith(('BRICK', 'TAPE', 'BIRD', 'COUNTER', 'STREET', 'GROUND', 'SIDEWALK', 'BANK_FLOOR'))]
    ps1.textures(props, 32)

def render_lo(path):
    sc = bpy.context.scene
    if os.environ.get('ENGINE', 'cycles') == 'eevee':
        B.render(path, 270, 480, 8); return
    sc.render.engine = 'CYCLES'; cy = sc.cycles
    cy.device = 'CPU'; cy.samples = int(os.environ.get('SAMPLES', '10')); cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.05
    cy.use_denoising = True; cy.denoiser = 'OPENIMAGEDENOISE'
    cy.max_bounces = 3; cy.diffuse_bounces = 1; cy.glossy_bounces = 1; cy.transmission_bounces = 2; cy.transparent_max_bounces = 8
    cy.caustics_reflective = False; cy.caustics_refractive = False; cy.use_light_tree = True
    sc.render.threads_mode = 'AUTO'
    sc.render.resolution_x, sc.render.resolution_y = 270, 480; sc.render.resolution_percentage = 100
    sc.render.use_motion_blur = False; sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    sc.render.image_settings.file_format = 'PNG'; sc.render.filepath = path; sc.render.use_persistent_data = True
    bpy.ops.render.render(write_still=True)

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; SHOT, MODE, OUT = a[0], a[1], a[2]
    os.makedirs(OUT, exist_ok=True)
    ctx = build(SHOT); sc = bpy.context.scene
    F0, F1 = CUTS[SHOT]
    if len(a) > 4: F0, F1 = int(a[3]), int(a[4])
    if MODE == 'blend':
        bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/shot_{SHOT}.blend'); os._exit(0)
    ps1_pass(ctx)
    from PIL import Image
    if MODE == 'check':
        fs = sorted(set([F0, (F0 + F1) // 2, F1] + [int(x) for x in a[5:]]))
    else:
        fs = list(range(F0, F1 + 1))
    import time
    for f in fs:
        if MODE != 'check' and os.path.exists(f'{OUT}/f_{f:04d}.png'): continue
        t = time.time()
        sc.frame_set(f); render_lo(f'{OUT}/lo_{f:04d}.png')
        arr = ps1.post_array(np.array(Image.open(f'{OUT}/lo_{f:04d}.png').convert('RGB')), (540, 960))
        Image.fromarray(arr).save(f'{OUT}/{"chk_" + SHOT + "_" if MODE == "check" else "f_"}{f:04d}.png')
        os.remove(f'{OUT}/lo_{f:04d}.png')
        print('FRAME', f, round(time.time() - t, 1), flush=True)
    os._exit(0)
