"""snakebite_short - every shot (hard cuts).  usage:
   python shots.py -- SHOT MODE OUT [F0 F1]      SHOT in 1,1b,2,3,4,5,6a,6b ; MODE raw|ps1|check|blend
   (check = a few raw frames for a look; blend = save the built .blend for the scans)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb
from sb import *

CUTS = {'1': (1, 36), '1b': (37, 65), '2': (66, 146), '3': (147, 199), '4': (200, 274), '5': (275, 311), '6a': (312, 362), '6b': (363, 447)}
END = 447
XF = (fr(2.78), fr(2.78) + 12)            # red X on screen ("NOT" 2.78 s), 0.5 s
JOLT = fr(0.95)                           # "bites" 0.76 s + 0.2 s reaction
POP = fr(17.55)
SNAKE_SNAP = 0.001   # the snake body is only ~2.5 cm thick: the set's 6 mm snap shreds it, 2.5 mm keeps the PS1 wobble readable

def put_cam(cam, f, loc, look, lens, roll=0.0, up=None):
    cam.location = loc
    q = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y')
    if up is not None:                      # screen-up follows a given direction (e.g. his head's up)
        z = (Vector(loc) - Vector(look)).normalized(); y = (Vector(up) - z * Vector(up).dot(z)).normalized(); x = y.cross(z)
        q = Matrix((x, y, z)).transposed().to_quaternion()
    if roll: q = q @ Quaternion((0, 0, 1), math.radians(roll))
    cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = q; cam.data.lens = lens
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f); cam.data.keyframe_insert('lens', frame=f)

def smooth_vecs(vs, sigma=3.0):
    a = np.array([tuple(v) for v in vs]); out = np.zeros_like(a); idx = np.arange(len(a))
    for i in range(len(a)):
        w = np.exp(-0.5 * ((idx - i) / sigma) ** 2); out[i] = (w[:, None] * a).sum(0) / w.sum()
    return [Vector(x) for x in out]

def modesty_curtain(hem, meshes, frames, set_objs, drop=0.26, gap=0.012, arc=68):
    """the long shirt's front tail: a knit curtain hanging straight down from the front hem edge (between the knees)
    to just above the seat / bowl / skin below it, so a frontal camera never sees into his lap. Shape per frame
    (one shape key per frame, constant), columns stop 12 mm above whatever is under them."""
    from mathutils.bvhtree import BVHTree
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    st = hem.data.vertices; cx = sum(v.co.x for v in st) / len(st); cy = sum(v.co.y for v in st) / len(st)
    zmin = min(v.co.z for v in st)
    cols = {}
    for v in st:                      # lowest rest-pose ring, front arc, outer layer
        if v.co.z > zmin + 0.01: continue
        a = math.degrees(math.atan2(v.co.x - cx, -(v.co.y - cy)))
        if abs(a) > arc: continue
        k = round(a / 3.0); r = math.hypot(v.co.x - cx, v.co.y - cy)
        if k not in cols or r > cols[k][1]: cols[k] = (v.index, r)
    idx = [cols[k][0] for k in sorted(cols)]; n = len(idx); rows = 6
    # static obstacles: the set near him (bowl, seat, lid, floor)
    vs, fs = [], []
    for o in set_objs:
        if o.type != 'MESH' or o.hide_render: continue
        e = o.evaluated_get(dg); me = e.to_mesh(); M = e.matrix_world; n0 = len(vs)
        vs += [M @ v.co for v in me.vertices]; fs += [[n0 + i for i in p.vertices] for p in me.polygons]; e.to_mesh_clear()
    set_bvh = BVHTree.FromPolygons(vs, fs)
    shapes = {}
    for f in frames:
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        e = hem.evaluated_get(dg); me = e.to_mesh(); M = e.matrix_world
        top = [M @ me.vertices[i].co for i in idx]; e.to_mesh_clear()
        bv = []                       # skin in WORLD space (FromObject would give object-local coordinates)
        for b in meshes:
            if b.type != 'MESH': continue
            e = b.evaluated_get(dg); me = e.to_mesh(); Mb = e.matrix_world
            bv.append(BVHTree.FromPolygons([Mb @ v.co for v in me.vertices], [list(p_.vertices) for p_ in me.polygons])); e.to_mesh_clear()
        cen = sum(top, Vector()) / n
        pts = []
        for p in top:
            out_ = (p - cen); out_.z = 0
            o_ = p + Vector((0, 0, -0.003))
            L = drop
            for t in [set_bvh] + bv:
                h = t.ray_cast(o_, Vector((0, 0, -1)), drop + gap)
                if h[0] is not None: L = min(L, max(0.0, h[3] - gap))
            if 2.54 < p.x < 3.22 and 3.30 < p.y < 3.76: L = min(L, max(0.0, p.z - 0.435))   # over the bowl: the tail ends above the rim (never hangs into it)
            col = [p + Vector((0, 0, -L * j / rows)) for j in range(rows + 1)]
            if out_.length > 1e-6: col[0] = p + Vector((0, 0, 0.025)) + out_.normalized() * 0.006   # top tucked up under the sweater edge (no crease shows between)
            pts.append(col)
        shapes[f] = pts
    bm = bmesh.new(); V = [[bm.verts.new(shapes[frames[0]][i][j]) for j in range(rows + 1)] for i in range(n)]
    for i in range(n - 1):
        for j in range(rows): bm.faces.new((V[i][j], V[i + 1][j], V[i + 1][j + 1], V[i][j + 1]))
    uv = bm.loops.layers.uv.new('UVMap')
    for fc in bm.faces:
        for l in fc.loops: l[uv].uv = ((1205 + 365 * ((l.vert.index % (rows + 1)) / rows)) / 2048, 1 - 660 / 2048)
    me = bpy.data.meshes.new('HEMTAIL'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('HEMTAIL', me); bpy.context.collection.objects.link(o)
    o.data.materials.append(hem.data.materials[0])
    for p_ in o.data.polygons: p_.use_smooth = False
    nb = (rows + 1) * n; base = len(o.data.vertices)
    o.shape_key_add(name='Basis')
    assert base == nb                 # one-sided sheet (rendered double-sided): vertex i*(rows+1)+j = column i, row j
    for f in frames:
        k = o.shape_key_add(name=f'f{f}', from_mix=False)
        flat = [q for col in shapes[f] for q in col]
        for vi in range(base): k.data[vi].co = flat[vi]
        for ff, val in ((f - 1, 0.0), (f, 1.0), (f + 1, 0.0)):
            k.value = val; k.keyframe_insert('value', frame=ff)
        for fc in o.data.shape_keys.animation_data.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
    return o

def make_briefs(arm, meshes, mat, up=0.04, off=0.008):
    """modesty layer under the long shirt: a copy of the skin of his lap (Stomach-weighted faces below the belt, front
    and sides; not the seat side), skinned with the body's own weights and pushed 8 mm out along the normals - it
    follows every move of the skin exactly, so no camera angle ever sees the crotch. Shirt fabric (dark knit)."""
    sb._rest(arm); sz = (arm.matrix_world @ arm.pose.bones['Stomach'].head).z + up
    out_ = []
    for b in meshes:
        if b.type != 'MESH': continue
        gi = {g.index: g.name for g in b.vertex_groups}
        Mb = b.matrix_world
        sel = set()
        for v in b.data.vertices:
            if not v.groups: continue
            g = gi.get(max(v.groups, key=lambda e: e.weight).group, '')
            if g == 'Stomach' and (Mb @ v.co).z < sz: sel.add(v.index)
        if not sel: continue
        o = b.copy(); o.data = b.data.copy(); o.name = 'BRIEFS'; bpy.context.collection.objects.link(o)
        if o.data.shape_keys: o.shape_key_clear()
        bm = bmesh.new(); bm.from_mesh(o.data)
        R3 = Mb.to_3x3()
        kill = [f for f in bm.faces if not any(v.index in sel for v in f.verts)]   # (front, sides and under; the seat side too - it is 8 mm off the skin)
        bmesh.ops.delete(bm, geom=kill, context='FACES')
        bm.to_mesh(o.data); bm.free()
        for md in list(o.modifiers):
            if md.type != 'ARMATURE': o.modifiers.remove(md)
        o.data.materials.clear(); o.data.materials.append(mat)
        for p_ in o.data.polygons: p_.material_index = 0
        d = o.modifiers.new('out', 'DISPLACE'); d.direction = 'NORMAL'; d.mid_level = 0.0; d.strength = off
        out_.append(o)
    return out_

def man(dress):
    arm, meshes, objs = load_man()
    sb._rest(arm); bare_legs(arm, meshes)
    cloth = make_hem(arm, meshes, dress); pants = make_pants_down(arm, meshes); sb.keep_outside(pants, meshes)
    br = make_briefs(arm, meshes, cloth.data.materials[0])
    return arm, meshes, objs, [cloth, pants] + br

def fist(arm, side, frames, lower=75, upper=85):
    for f in frames:
        for n, d in (('Lower_Fingers_' + side, lower), ('Upper_Fingers_' + side, upper)):
            pb = arm.pose.bones[n]; pb.rotation_mode = 'XYZ'; pb.rotation_euler = (math.radians(d), 0, 0); pb.keyframe_insert('rotation_euler', frame=f)

def place_so(arm, seq_fn, start, at, want_fwd, fz, bone_canon, frame, target, iters=2):
    """apply mocap, then shift the character so bone_canon is at target (x,y) on `frame`"""
    at = Vector(at)
    for _ in range(iters + 1):
        res = B.apply_facing(arm, seq_fn, start, (at.x, at.y), want_fwd, fz)
        bpy.context.scene.frame_set(frame); p = wpos(arm, bone_canon)
        d = Vector((target[0] - p.x, target[1] - p.y))
        if d.length < 0.005: break
        at += d
    return res

def ik_arm(arm, side, frames, wrist_fn, pole_fn, aim_fn=None, infl=lambda f: 1.0, aim_infl=1.0):
    """hand-on-prop IK on the forearm (as 30 IQ scene_bath shot 7) + optional wrist aim; keyed per frame."""
    sc = bpy.context.scene
    fa = arm.pose.bones['Forearm_' + side]
    t = bpy.data.objects.new('IK_T_' + side, None); sc.collection.objects.link(t)
    p = bpy.data.objects.new('IK_P_' + side, None); sc.collection.objects.link(p)
    c = fa.constraints.new('IK'); c.target = t; c.pole_target = p; c.chain_count = 2; c.pole_angle = math.radians(-90)
    a = None
    if aim_fn:
        a = bpy.data.objects.new('AIM_' + side, None); sc.collection.objects.link(a)
        dt = arm.pose.bones['Wrist_' + side].constraints.new('DAMPED_TRACK'); dt.target = a; dt.track_axis = 'TRACK_Y'; dt.influence = aim_infl
    for f in frames:
        sc.frame_set(f)
        t.location = wrist_fn(f); t.keyframe_insert('location', frame=f)
        p.location = pole_fn(f); p.keyframe_insert('location', frame=f)
        c.influence = infl(f); c.keyframe_insert('influence', frame=f)
        if a: a.location = aim_fn(f); a.keyframe_insert('location', frame=f)
    return t, p, a

def _foot_sole(arm, meshes, side):
    """lowest point of the body mesh on that foot (evaluated), and the foot bone head"""
    dg = bpy.context.evaluated_depsgraph_get(); low = 9.0
    for o in meshes:
        g = o.vertex_groups.get('Foot_' + side)
        if g is None: continue
        e = o.evaluated_get(dg); me = e.to_mesh(); M = e.matrix_world
        idx = [v.index for v in o.data.vertices if v.groups and max(v.groups, key=lambda x: x.weight).group == g.index]
        for i in idx: low = min(low, (M @ me.vertices[i].co).z)
        e.to_mesh_clear()
    return low

SEAT_LAST = [0.0]
def shots_sole(arm, meshes, s_): return _foot_sole(arm, meshes, s_)

def _crossings(tree, p, d, maxn=24):
    n = 0; q = Vector(p)
    for _ in range(maxn):
        loc, nrm, i, dist = tree.ray_cast(q, d)
        if loc is None: break
        n += 1; q = loc + d * 1e-4
    return n

_DIRS = (Vector((0.267, 0.534, 0.802)), Vector((-0.802, 0.267, -0.534)), Vector((0.534, -0.802, 0.267)))

def seat_settle(arm, meshes, frames, bowl):
    """lower the armature on the seated frames so the lowest hip/thigh skin over the seat touches the rim (0-1 mm)"""
    from mathutils.bvhtree import BVHTree
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    e = bowl.evaluated_get(dg); me = e.to_mesh(); M = e.matrix_world
    T = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons]); e.to_mesh_clear()
    z0 = arm.location.z; gaps = {}
    for f in frames:
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); best = 1.0
        for o in meshes:
            gi = {g.index for g in o.vertex_groups if g.name in ('Stomach', 'Thigh_L', 'Thigh_R')}
            ee = o.evaluated_get(dg); mm = ee.to_mesh(); MW = ee.matrix_world
            for v in o.data.vertices:
                if v.groups and max(v.groups, key=lambda x: x.weight).group in gi:
                    p = MW @ mm.vertices[v.index].co
                    loc, n, i, d = T.ray_cast(p, Vector((0, 0, -1)), 0.05)
                    if loc is not None: best = min(best, d)
                    else:
                        lu, nu, iu, du = T.ray_cast(p, Vector((0, 0, 1)), 0.05)
                        if lu is not None and nu.z > 0: best = min(best, -du)     # already below the seat surface
            ee.to_mesh_clear()
        gaps[f] = best if best < 0.05 else 0.0
    ks = sorted(gaps); sm = smooth_vecs([Vector((gaps[f], 0, 0)) for f in ks], 0.8)
    for f, v in zip(ks, sm):
        arm.location.z = z0 - (v.x - 0.0008); arm.keyframe_insert('location', index=2, frame=f)
    # 2nd pass: thigh skin pressing on the inner edge of the rim from the side (the vertical ray misses it):
    # raise just enough that no hip/thigh skin is inside the porcelain, then an envelope smooth (no jitter)
    def pen_now():
        dg = bpy.context.evaluated_depsgraph_get(); worst = 0.0
        for o in meshes:
            gi = {g.index for g in o.vertex_groups if g.name in ('Stomach', 'Thigh_L', 'Thigh_R', 'Hips')}
            ee = o.evaluated_get(dg); mm = ee.to_mesh(); MW = ee.matrix_world
            for v in o.data.vertices:
                if v.groups and max(v.groups, key=lambda x: x.weight).group in gi:
                    p = MW @ mm.vertices[v.index].co; loc, n_, i, d = T.find_nearest(p, 0.04)
                    if loc is None or d < 0.0005 or (p - loc).dot(n_) >= 0: continue
                    if all(_crossings(T, p, D_) % 2 == 1 for D_ in _DIRS): worst = max(worst, d)   # same inside test as the scan
            ee.to_mesh_clear()
        return worst
    raise_ = {}
    for f in ks:
        sc.frame_set(f); zb = arm.location.z; r = 0.0
        for _ in range(5):
            pz = pen_now()
            if pz < 0.0005: break
            r += pz + 0.0005; arm.location.z = zb + r; arm.keyframe_insert('location', index=2, frame=f); sc.frame_set(f)
        raise_[f] = r; arm.location.z = zb; arm.keyframe_insert('location', index=2, frame=f)
    env = [max(raise_[k] for k in ks if abs(k - f) <= 3) for f in ks]
    env = [v.x for v in smooth_vecs([Vector((e_, 0, 0)) for e_ in env], 1.2)]
    for f, v, e_ in zip(ks, sm, env):
        arm.location.z = z0 - (v.x - 0.0008) + e_; arm.keyframe_insert('location', index=2, frame=f)
    SEAT_LAST[0] = (sm[-1].x - 0.0008 - env[-1]) if sm else 0.0

def feet_ik(arm, meshes, frames, fz, x_min=None, spread=0.0, pole=False):
    """keyed leg IK (on the Calf, chain 2, target = calf tail = ankle). The feet are PLANTED: each ankle target is
    fixed for all frames at its frame-1 place, moved forward to at least x_min (in front of the toilet, not under
    it), spread sideways by `spread`, and lowered so the sole touches the floor."""
    sc = bpy.context.scene; sc.frame_set(frames[0]); W = arm.matrix_world
    yc = sum((W @ arm.pose.bones['Calf_' + s_].tail).y for s_ in ('L', 'R')) / 2
    for s_ in ('L', 'R'):
        ank = (W @ arm.pose.bones['Calf_' + s_].tail).copy(); sole = _foot_sole(arm, meshes, s_)
        gap = 0.0 if sole > 5 else sole - fz
        tgt = Vector((max(ank.x, x_min) if x_min else ank.x, ank.y + (spread if ank.y > yc else -spread), ank.z - gap - 0.003))
        ca = arm.pose.bones['Calf_' + s_]
        t = bpy.data.objects.new('LEG_T_' + s_, None); sc.collection.objects.link(t); t.location = tgt
        c = ca.constraints.new('IK'); c.target = t; c.chain_count = 2; c.use_tail = True; c.use_stretch = False
        if pole:   # knee guide in front of the knee: the knee can only bend forward (never backward)
            side_, fwd_, _ = B.body_axes(arm, frames[0]); sc.frame_set(frames[0])
            kn0 = (W @ ca.head).copy()
            p = bpy.data.objects.new('LEG_P_' + s_, None); sc.collection.objects.link(p); p.location = kn0 + fwd_ * 0.8 + Vector((0, 0, 0.1))
            c.pole_target = p; best = None
            for a in (0, 90, -90, 180):
                c.pole_angle = math.radians(a); bad = 0.0
                for f in (frames[0], frames[len(frames) // 2], frames[-1]):
                    sc.frame_set(f); hp_, kn_, an_ = W @ arm.pose.bones['Thigh_' + s_].head, W @ ca.head, W @ ca.tail
                    bad += max(0.0, 0.02 - (kn_ - (hp_ + an_) / 2).dot(fwd_))      # knee must sit in front of the hip-ankle line
                    if f == frames[0]: bad += (kn_ - kn0).length                    # and match the mocap knee when seated
                if best is None or bad < best[0]: best = (bad, a)
            c.pole_angle = math.radians(best[1])
    # after the IK, put the soles exactly on the floor (the ankle-to-sole offset changes when the foot rotates)
    for s_ in ('L', 'R'):
        t = bpy.data.objects['LEG_T_' + s_]
        for f in (frames[0],):
            sc.frame_set(f); sole = _foot_sole(arm, meshes, s_)
            if sole < 5: t.location.z -= (sole - fz) - 0.0005

def floor_settle(arm, meshes, frames, fz):
    """standing (shot 5): move the body up/down per frame (smoothed) so the lowest sole skin rests ON the floor"""
    sc = bpy.context.scene; z0 = arm.location.z; lows = []
    for f in frames:
        sc.frame_set(f); lows.append(min(_foot_sole(arm, meshes, s_) for s_ in ('L', 'R')))
    k = 3.0; sm = []
    for i in range(len(lows)):
        w = [math.exp(-0.5 * ((j - i) / k) ** 2) for j in range(len(lows))]
        sm.append(sum(a * b for a, b in zip(w, lows)) / sum(w))
    for f, l in zip(frames, sm):
        arm.location.z = z0 + (fz + 0.001 - l); arm.keyframe_insert('location', index=2, frame=f)

def _hand_masks(meshes, side):
    names = ('Wrist_' + side, 'Lower_Fingers_' + side, 'Upper_Fingers_' + side); res = []
    for o in meshes:
        gi = {o.vertex_groups[n].index for n in names if n in o.vertex_groups}
        idx = [v.index for v in o.data.vertices if v.groups and max(v.groups, key=lambda x: x.weight).group in gi]
        if idx: res.append((o, idx))
    return res

def hand_snake_gap(masks, snake):
    """smallest signed distance (m) of the hand skin from the snake skin (negative = inside) + the snake normal there"""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    e = snake.mesh.evaluated_get(dg); me = e.to_mesh(); M = e.matrix_world
    T = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons]); e.to_mesh_clear()
    best = (9.0, Vector((0, 0, 1)))
    for o, idx in masks:
        e = o.evaluated_get(dg); me = e.to_mesh(); M = e.matrix_world
        for i in idx:
            p = M @ me.vertices[i].co; loc, nrm, _, d = T.find_nearest(p, 0.3)
            if loc is None or d < 1e-6: continue
            inside = (p - loc).dot(nrm) < 0 and all(_crossings(T, p, D_) % 2 == 1 for D_ in _DIRS)   # parity: robust to flipped normals
            out_dir = (p - loc).normalized() * (-1 if inside else 1)        # from the snake skin out toward the hand
            sd = -d if inside else d
            if sd < best[0]: best = (sd, out_dir)
        e.to_mesh_clear()
    return best

def body_clear_of(arm, meshes, obj, frames, sides=('L', 'R'), margin=0.0015):
    """hands never inside obj (the bowl): per frame the deepest hand-skin point inside it (nearest-normal AND 3-ray
    parity, as the scanner) gives the push-out vector; a max envelope (+-3 frames), smoothed, then the whole body is
    shifted by it (a few mm; the planted feet stay put through their IK)"""
    from mathutils.bvhtree import BVHTree
    sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
    e = obj.evaluated_get(dg); me = e.to_mesh(); M = e.matrix_world
    T = BVHTree.FromPolygons([M @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons]); e.to_mesh_clear()
    ms = [m_ for s_ in sides for m_ in _hand_masks(meshes, s_)]
    for _ in range(3):
        need = []
        for f in frames:
            sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); best = Vector((0, 0, 0))
            for o, idx in ms:
                e = o.evaluated_get(dg); me = e.to_mesh(); M = e.matrix_world
                for i in idx:
                    p = M @ me.vertices[i].co; loc, nrm, _, d = T.find_nearest(p, 0.1)
                    if loc is None or d < 1e-6 or (p - loc).dot(nrm) >= 0: continue
                    if not all(_crossings(T, p, D_) % 2 == 1 for D_ in _DIRS): continue
                    v = (loc - p).normalized() * (d + margin)
                    if v.length > best.length: best = v
                e.to_mesh_clear()
            need.append(best)
        if max(v.length for v in need) < 0.0005: break
        env = [max(need[max(0, i - 3):i + 4], key=lambda v: v.length) for i in range(len(need))]
        sm = smooth_vecs(env, 1.5)
        base = {}
        for f in frames: sc.frame_set(f); base[f] = arm.location.copy()        # read every frame BEFORE keying any
        for f, v in zip(frames, sm):
            arm.location = base[f] + v * 1.1; arm.keyframe_insert('location', frame=f)

def finger_fit(arm, meshes, side, snake, frames, lower, upper, steps=(1.0, 0.85, 0.7, 0.55, 0.4, 0.25, 0.1, 0.0), tol=0.0005):
    """the fist closes only as far as the snake lets it: per frame the largest finger curl (fraction of lower/upper
    degrees) with no finger skin inside the snake, smoothed over time (no finger shake), keyed"""
    sc = bpy.context.scene; names = ('Lower_Fingers_' + side, 'Upper_Fingers_' + side)
    fm = []
    for o in meshes:
        gi = {o.vertex_groups[n].index for n in names if n in o.vertex_groups}
        idx = [v.index for v in o.data.vertices if v.groups and max(v.groups, key=lambda x: x.weight).group in gi]
        if idx: fm.append((o, idx))
    def setc(k):
        for n, d in zip(names, (lower, upper)):
            pb = arm.pose.bones[n]; pb.rotation_mode = 'XYZ'; pb.rotation_euler = (math.radians(d * k), 0, 0)
    ks = []
    for f in frames:
        sc.frame_set(f); best = steps[-1]
        for k in steps:
            setc(k); bpy.context.view_layer.update()
            if hand_snake_gap(fm, snake)[0] >= -tol: best = k; break
        ks.append(best)
    env = [min(ks[max(0, i - 4):i + 5]) for i in range(len(ks))]          # open a little early, close a little late
    sm = smooth_vecs([Vector((e_, 0, 0)) for e_ in env], 3.0)
    for f, v in zip(frames, sm):
        sc.frame_set(f); setc(v.x)
        for n in names: arm.pose.bones[n].keyframe_insert('rotation_euler', frame=f)

def settle_contact(masks, snake, frames, move, want=0.0014, passes=4, sigma=1.5, clear_only=False):
    """the hand skin TOUCHES the snake (0-3 mm, never inside): measure the error on every frame, smooth the
    corrections over time (so the hand never shakes), apply, repeat. move(f, vec) shifts the hand by vec on frame f
    (or the snake by -vec) and re-keys it."""
    sc = bpy.context.scene
    for _ in range(passes):
        corr = []
        for f in frames:
            sc.frame_set(f); sd, n = hand_snake_gap(masks, snake)
            co_ = (f in clear_only) if isinstance(clear_only, (set, frozenset)) else clear_only; w_ = 0.003 if (isinstance(clear_only, (set, frozenset)) and co_) else want
            corr.append(Vector((0, 0, 0)) if sd > 5 or (co_ and sd >= w_) else n * (w_ - sd))
        sm = smooth_vecs(corr, sigma)
        if max(c.length for c in corr) < 0.0008: break
        for f, c in zip(frames, sm): move(f, c)
    # last touch: an unsmoothed per-frame nudge, capped at 1.5 mm (below the 2 mm shake limit), for the facet-by-facet
    # unevenness of the low-poly snake skin sliding under the hand
    for f in frames:
        sc.frame_set(f); sd, n = hand_snake_gap(masks, snake)
        if sd > 5: continue
        co_ = (f in clear_only) if isinstance(clear_only, (set, frozenset)) else clear_only; w_ = 0.003 if (isinstance(clear_only, (set, frozenset)) and co_) else want
        if co_ and sd >= w_: continue
        c = n * (w_ - sd)
        if c.length > 0.0015: c = c.normalized() * 0.0015
        if c.length > 0.0003: move(f, c)

def sole_fit(arm, meshes, frames, fz):
    """planted feet (LEG_T_* IK targets): on every frame the lowest sole skin rests ON the floor (0-1.5 mm); the
    per-frame target heights are then smoothed so the feet never shake"""
    sc = bpy.context.scene
    for s_ in ('L', 'R'):
        t = bpy.data.objects['LEG_T_' + s_]; base = t.location.copy(); zs = []
        for f in frames:
            sc.frame_set(f); z = base.z
            for _ in range(3):
                t.location = Vector((base.x, base.y, z)); bpy.context.view_layer.update()
                sole = _foot_sole(arm, meshes, s_)
                if sole > 5 or abs(sole - (fz + 0.0007)) < 0.0004: break
                z += fz + 0.0007 - sole
            zs.append(Vector((0, 0, z)))
        zs = smooth_vecs(zs, 1.0)
        for f, z in zip(frames, zs):
            t.location = Vector((base.x, base.y, z.z)); t.keyframe_insert('location', frame=f)

def floor_bvh(set_objs, zmax=0.05):
    """BVH of the evaluated floor pieces (tiles + shell floor): everything of the set lower than zmax"""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get(); vs, fs = [], []
    for o in set_objs:
        if o.type != 'MESH' or o.hide_render: continue
        e = o.evaluated_get(dg); me = e.to_mesh(); M = e.matrix_world; n0 = len(vs)
        loc = [M @ v.co for v in me.vertices]
        for p in me.polygons:
            if max(loc[i].z for i in p.vertices) < zmax: fs.append([n0 + i for i in p.vertices])
        vs += loc; e.to_mesh_clear()
    return BVHTree.FromPolygons(vs, fs)

def kneel_fix(arm, meshes, frames, fz):
    """kneeling (shot 6): (1) lift the body per frame so the lowest knee/shin skin rests ON the floor (0-1 mm);
    (2) toes tucked: each foot turns (damped track) so its toes rest on the floor behind the ankle, never through it."""
    sc = bpy.context.scene; z0 = arm.location.z; lows = []
    def low_nonfoot():
        dg = bpy.context.evaluated_depsgraph_get(); low = 9.0
        for o in meshes:
            gi = {o.vertex_groups[n].index for n in ('Calf_L', 'Calf_R', 'Thigh_L', 'Thigh_R') if n in o.vertex_groups}
            e = o.evaluated_get(dg); me = e.to_mesh(); M = e.matrix_world
            for v in o.data.vertices:
                if not v.groups or max(v.groups, key=lambda x: x.weight).group not in gi: continue   # knees + shins carry him
                low = min(low, (M @ me.vertices[v.index].co).z)
            e.to_mesh_clear()
        return low
    for f in frames:
        sc.frame_set(f); lows.append(low_nonfoot())
    k = 2.0; sm = []
    for i in range(len(lows)):
        w = [math.exp(-0.5 * ((j - i) / k) ** 2) for j in range(len(lows))]
        sm.append(sum(a * b for a, b in zip(w, lows)) / sum(w))
    for f, l in zip(frames, sm):
        arm.location.z = z0 + (fz + 0.001 - l); arm.keyframe_insert('location', index=2, frame=f)
    tg = {}
    for s_ in ('L', 'R'):
        t = bpy.data.objects.new('TOE_T_' + s_, None); sc.collection.objects.link(t); tg[s_] = t
        c = arm.pose.bones['Foot_' + s_].constraints.new('DAMPED_TRACK'); c.target = t; c.track_axis = 'TRACK_Y'
    for f in frames:
        sc.frame_set(f); W = arm.matrix_world
        for s_ in ('L', 'R'):
            ca = arm.pose.bones['Calf_' + s_]; fb = arm.pose.bones['Foot_' + s_]
            ank = W @ ca.tail; back = (W @ ca.tail) - (W @ ca.head); back.z = 0; back.normalize()
            L = fb.length * arm.matrix_world.to_scale()[0]; h = ank.z - (fz + 0.035)
            p = ank + back * math.sqrt(max(0.0, L * L - h * h)) - Vector((0, 0, min(h, L)))
            tg[s_].location = p; tg[s_].keyframe_insert('location', frame=f)
    # the toe skin rests ON the floor: raise/lower each toe target until the lowest shoe/foot skin is at the floor
    for f in frames:
        for _ in range(3):
            sc.frame_set(f); ok = True
            for s_ in ('L', 'R'):
                sole = _foot_sole(arm, meshes, s_)
                if sole > 5 or abs(sole - (fz + 0.001)) < 0.0015: continue
                ok = False; tg[s_].location.z += (fz + 0.001 - sole); tg[s_].keyframe_insert('location', frame=f)
            if ok: break

# ============================================================== build one shot
def build(shot):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; sc.render.fps = FPS
    F0, F1 = CUTS[shot]; sc.frame_start, sc.frame_end = F0, F1
    S = setup_set(0.42); fz = S['floor_z']; g = bowl_geom(); water = make_water(); lights()
    C = Vector((g['c'].x, g['c'].y, g['water_z']))
    cam = camera((0, 0, 1), (0, 1, 1), 30)
    out = dict(set=S['set'], bowl=S['bowl'], lid=S['lid'], water=water, props=[water], men=[], snake=None, cam=cam, floor_z=fz, shot=shot)
    frames = list(range(F0, F1 + 1))

    if shot in ('1', '1b'):
        arm, meshes, objs, cloth = man('sweater')
        def seq():
            q = mocap.Sequence(fps=FPS)
            q.add('get_up_from_chair', start=2.5 - (JOLT - 1) / FPS, end=2.5)
            q.add('get_up_from_chair', start=2.5, end=4.3, speed=1.35, blend=0.15, hold=1.0)
            return q
        res = B.apply_facing(arm, seq, 1, (2.812, 3.53), (1, 0, 0), fz)   # over the seat opening, back off the wall box
        def dev():
            q = mocap.Sequence(fps=FPS); q.add('look_at_device', start=2.4, end=6.0); return q
        allf = list(range(1, CUTS['1b'][1] + 1))
        layer_clip(arm, dev, ARM_BONES['L'] + ARM_BONES['R'], allf, lambda f: 1.0)   # he keeps the phone up while he jolts (arms never drop through the thighs)
        B.smooth_action(arm, 1, CUTS['1b'][1], lambda f: 3.5 - 1.5 * ss((f - (JOLT - 10)) / 10.0))
        B.upright(arm, allf)
        B.look_at(arm, allf, lambda f: wpos(arm, 'RightHand'), lambda f: 0.8 * (1.0 - ss((f - JOLT) / 6.0)), max_pitch=35)
        # standing-up clip on the lowered seat lifts his feet ~6 cm: from the jolt on, lower the whole body so the
        # shoes stay ON the floor (he is leaving the seat then, so nothing sinks into it)
        def foot_low(f):
            sc.frame_set(f); W = arm.matrix_world
            return min(min((W @ arm.pose.bones['Foot_' + s].head).z, (W @ arm.pose.bones['Foot_' + s].tail).z) for s in ('L', 'R'))
        # 1) seated: leg IK puts each shoe sole ON the floor (pelvis stays on the seat)
        feet_ik(arm, meshes, allf, fz, x_min=3.25, spread=0.07)
        # 2) seated part: settle the pelvis ON the seat (0-3 mm) frame by frame
        seat_settle(arm, meshes, [f for f in allf if f < JOLT], S['bowl'])
        base = foot_low(1); z0 = arm.location.z; corr = {f: max(0.0, foot_low(f) - base) * ss((f - JOLT + 2) / 6.0) for f in allf}
        ks = sorted(corr); vals = smooth_vecs([Vector((corr[f], 0, 0)) for f in ks], 1.5)
        for f, v in zip(ks, vals):
            if f >= JOLT - 4: arm.location.z = z0 - v.x - SEAT_LAST[0]; arm.keyframe_insert('location', index=2, frame=f)
        # 3) soles flat on the floor every frame (ankle targets follow the sole, feet stay planted in x/y)
        sole_fit(arm, meshes, allf, fz)       # smoothed: no leg shake
        # standing up (10.7): right after the jolt each foot steps back under him (a quick lifted step, 8 frames, the
        # right foot 2 frames after the left), so the planted feet never force the knees to bend backward
        for k_, s_ in enumerate(('L', 'R')):
            t_ = bpy.data.objects['LEG_T_' + s_]; c_ = arm.pose.bones['Calf_' + s_].constraints[-1]
            f0_ = CUTS['1b'][0] + 4 * k_; steps = [f for f in allf if f >= f0_]     # in shot 1b (the feet shot keeps them planted), one foot after the other
            c_.mute = True; mo = {}
            for f in steps: sc.frame_set(f); mo[f] = (arm.matrix_world @ arm.pose.bones['Calf_' + s_].tail).copy()
            c_.mute = False
            mv = smooth_vecs([mo[f] for f in steps], 2.0); mo = dict(zip(steps, mv))
            for f in steps:
                sc.frame_set(f); cur = t_.location.copy(); u = ss((f - f0_) / 16.0)
                goal = Vector((max(mo[f].x, 3.38), mo[f].y, cur.z))     # stays in front of the bowl (jeans clear of it)
                t_.location = cur.lerp(goal, u) + Vector((0, 0, 0.008 * math.sin(math.pi * min(1.0, (f - f0_) / 16.0)) ** 2))
                t_.keyframe_insert('location', frame=f)
        # 4) surprise: from the jolt his hands (with the phone) come UP toward the chest, clear of the rising thighs
        side_, fwd_, hip_ = B.body_axes(arm, JOLT)
        wr = {}; 
        for f in allf: sc.frame_set(f); wr[f] = {s_: wpos(arm, 'RightHand' if s_ == 'R' else 'LeftHand').copy() for s_ in ('L', 'R')}
        for s_ in ('L', 'R'):      # the IK follows a smoothed copy of the mocap hand path (no wrist/finger shake)
            vs = smooth_vecs([wr[f][s_] for f in allf], 2.0)
            for f, v in zip(allf, vs): wr[f][s_] = v
        for s_ in ('L', 'R'):
            sg = 1 if s_ == 'R' else -1      # body_axes' side points to his RIGHT (as in shot 6): elbows out to their own side
            ik_arm(arm, s_, allf, lambda f, s_=s_, sg=sg: wr[f][s_] + (Vector((0, 0, 0.16)) + fwd_ * 0.20 + side_ * sg * 0.10) * ss((f - JOLT + 1) / 4.0),
                   lambda f, sg=sg: hip_ + side_ * sg * 1.0 - fwd_ * 0.3 - Vector((0, 0, 0.1)), infl=lambda f: ss((f - JOLT + 1) / 5.0))
        fist(arm, 'R', allf, 35, 45); fist(arm, 'L', allf, 20, 25)
        ph = make_phone(); ph.rotation_mode = 'QUATERNION'
        for f in allf:
            sc.frame_set(f); M = B.hand_hold_matrix(arm, 'Wrist_R', ['Lower_Fingers_R', 'Upper_Fingers_R'], 0.018)
            ph.matrix_world = M; ph.keyframe_insert('location', frame=f); ph.keyframe_insert('rotation_quaternion', frame=f)
        faces.key(meshes, 1, 'neutral'); faces.key(meshes, 12, 'blink'); faces.key(meshes, 16, 'neutral')
        faces.key(meshes, JOLT, 'shocked'); faces.key(meshes, JOLT + 7, 'scream')
        cloth.append(modesty_curtain(cloth[0], meshes, allf, S['set']))     # the long shirt's front tail over the lap (the shorts under it are the safety layer)
        out['men'].append(dict(arm=arm, meshes=meshes, cloth=cloth, res=res, held=[ph], seat=True))
        out['props'] += [ph]
        # camera
        if shot == '1':      # FOCUS him on the toilet: full frontal, eye-ish height, slow push in
            hz = {}
            for f in frames: sc.frame_set(f); hz[f] = wpos(arm, 'Head').z
            zs = np.array([hz[f] for f in frames]); idx = np.arange(len(zs))      # smoothed: the camera never shakes with the head
            for i, f in enumerate(frames): w_ = np.exp(-0.5 * ((idx - i) / 3.0) ** 2); hz[f] = float((w_ * zs).sum() / w_.sum())
            L_, K_ = [], []
            for f in frames:
                u = ease_out((f - F0) / (F1 - F0 + 8)); w = ss((f - JOLT) / 8.0)     # the jolt: back off + tilt up with his head
                L_.append(Vector((4.18, 3.53, 0.78)).lerp(Vector((3.98, 3.53, 0.76)), u) + Vector((0.32, 0, 0.18)) * w)
                K_.append(Vector((2.90, 3.53, 0.66)).lerp(Vector((2.90, 3.53, hz[f] - 0.28)), w))
            for f, loc, look in zip(frames, smooth_vecs(L_, 3.0), smooth_vecs(K_, 3.0)): put_cam(cam, f, loc, look, 22)
        else:                # FOCUS his face: crane up following the jolt
            hs = []
            for f in frames: sc.frame_set(f); hs.append(wpos(arm, 'Head').copy())
            hs = smooth_vecs(hs, 5.0)
            for f, h in zip(frames, hs):
                u = (f - F0) / (F1 - F0)
                put_cam(cam, f, h + Vector((0.95 - 0.1 * u, -0.30, -0.10)), h + Vector((0, 0, 0.0)), 42)

    if shot in ('2', '3', '4'):
        arm, meshes, objs, cloth = man('towel')
        HEAD_T = (3.12, 3.53)
        def seq():
            q = mocap.Sequence(fps=FPS); q.add('place_object', start=2.80, end=3.02, hold=9.0); return q
        res = place_so(arm, seq, CUTS['2'][0], (3.6, 3.53), (-1, 0, 0), fz, 'Head', CUTS['2'][0] + 8, HEAD_T)
        allf = list(range(CUTS['2'][0], CUTS['4'][1] + 1))
        B.smooth_action(arm, allf[0], allf[-1], lambda f: 3.0 + 4.0 * math.exp(-((f - 72) / 6.0) ** 2))   # extra smoothing where the clip settles into the hold (was a head pop)
        B.upright(arm, allf)
        floor_settle(arm, meshes, allf, fz)
        out['men'].append(dict(arm=arm, meshes=meshes, cloth=cloth, res=res, held=[]))
        faces.key(meshes, CUTS['2'][0], 'scream')
        faces.key(meshes, CUTS['3'][0], 'neutral'); faces.key(meshes, fr(6.80), 'angry'); faces.key(meshes, fr(7.70), 'blink'); faces.key(meshes, fr(7.70) + 4, 'angry')
        faces.key(meshes, fr(9.6), 'blink'); faces.key(meshes, fr(9.6) + 4, 'angry')
        sn = Snake(2.4); out['snake'] = sn
        sc.frame_set(CUTS['2'][0] + 10); face = wpos(arm, 'Head') + Vector((0, 0, 0.05))
        for f in allf:
            if f < CUTS['4'][0]:
                h = 0.15
            else:   # shot 4: higher; on "dominance" (10.32) it slowly shrinks back, unsure
                h = 0.21 - 0.08 * ss((f - fr(10.25)) / 14.0)
            back = 0.0 if f < CUTS['4'][0] else 0.03 * ss((f - fr(10.25)) / 14.0)
            look = (face - C); look.z = 0; look = look.normalized() + Vector((0, 0, 0.55))
            sway = 0.004 * math.sin(f * 0.11)
            c_, L_ = rise_curve(C + Vector((0.03, 0, 0)), C + Vector((-0.01 - back, sway, h)), look, k_back=0.06)
            roll = 14 if f < fr(10.25) else 14 - 22 * ss((f - fr(10.25)) / 14.0)
            sn.pose(f, c_, jaw_deg=-14, head_roll=roll, head_pitch=18)
        if shot == '2':      # camera inside the bowl, low behind the snake's head, slow push up toward his open mouth
            hs = []
            for f in frames: sc.frame_set(f); hs.append(wpos(arm, 'Head') + Vector((0, 0, 0.05)))
            hs = smooth_vecs(hs, 4.0)
            for f, hd_ in zip(frames, hs):
                u = ease_out((f - F0) / (F1 - F0 + 10))
                sh_ = C + Vector((-0.01, 0, 0.17))          # snake head in the foreground, his face above it (look follows his head)
                put_cam(cam, f, Vector((2.80, 3.61, C.z + 0.04)).lerp(Vector((2.87, 3.59, C.z + 0.12)), u),
                        (hd_ + Vector((0, 0, 0.01))).lerp(sh_, 0.22 - 0.10 * u), 26)
        elif shot == '3':    # his eyes: close, slow pull back (from just above the bowl rim)
            sc.frame_set(F0); hb = arm.pose.bones['Head']; W = arm.matrix_world
            fd = (W.to_3x3() @ hb.matrix.to_3x3() @ Vector((0, 0, 1))).normalized()     # face direction
            eye = W @ hb.head + (W.to_3x3() @ hb.matrix.to_3x3() @ Vector((0, 1, 0))).normalized() * 0.10 + fd * 0.06
            for f in frames:
                u = ease_out((f - F0) / (F1 - F0 + 6))
                hup = (W.to_3x3() @ hb.matrix.to_3x3() @ Vector((0, 1, 0))).normalized()
                put_cam(cam, f, eye + (fd * 0.26).lerp(fd * 0.38 + Vector((0, 0, -0.03)), u), eye, 45, up=hup.lerp(Vector((0, 0, 1)), 0.25))
        else:                # the snake: slow lateral slide at rim height, his face soft at the top
            for f in frames:
                u = ss((f - F0) / (F1 - F0))
                hp = C + Vector((0, 0, 0.17))
                put_cam(cam, f, Vector((3.30, 3.30, 0.52)).lerp(Vector((3.30, 3.76, 0.52)), u), hp.lerp(hp + Vector((0, 0, 0.05)), 0.5), 30)

    if shot == '5':
        arm, meshes, objs, cloth = man('towel')
        def seq():
            q = mocap.Sequence(fps=FPS); q.add('drag_heavy', start=2.3, end=4.0); return q
        res = place_so(arm, seq, F0, (3.75, 3.62), (-1, 0, 0), fz, 'RightHand', F0, (2.96, 3.55))   # fist in the middle of the bowl, clear of its walls
        B.smooth_action(arm, F0, F1, lambda f: 3.0); B.upright(arm, frames)
        feet_ik(arm, meshes, frames, fz)                     # feet planted while he pulls (no shuffling)
        sole_fit(arm, meshes, frames, fz)
        # left hand braces on his left knee while he pulls (keeps it out of the bowl)
        side, fwd, hip = B.body_axes(arm, F0)
        def knee(f):
            sc.frame_set(f); return arm.matrix_world @ arm.pose.bones['Calf_L'].head
        kn = {f: knee(f).copy() for f in frames}
        knv = smooth_vecs([kn[f] for f in frames], 2.0); kn = dict(zip(frames, knv))
        ik_arm(arm, 'L', frames, lambda f: kn[f] + Vector((0, 0, 0.05)) + fwd * 0.03 - side * 0.17,   # hand on the OUTSIDE of the knee: arm clear of the towel and the bowl
               lambda f: hip - side * 0.6 + Vector((0, 0, 0.2)) - fwd * 0.3, aim_fn=lambda f: kn[f] + fwd * 0.12 - Vector((0, 0, 0.10)),
               infl=lambda f: 1.0, aim_infl=0.6)
        fist(arm, 'R', frames); fist(arm, 'L', frames, 12, 15)
        faces.key(meshes, F0, 'angry')
        sn = Snake(2.4); out['snake'] = sn
        ps1.wobble([sn.mesh], SNAKE_SNAP)
        out['men'].append(dict(arm=arm, meshes=meshes, cloth=cloth, res=res, held=[]))
        off5 = {f: Vector((0, 0, 0)) for f in frames}
        def pose5(f):
            sc.frame_set(f)
            pb = arm.pose.bones['Wrist_R']; W = arm.matrix_world
            w = W @ pb.head; t = W @ arm.pose.bones['Upper_Fingers_R'].head
            grip = w.lerp(t, 0.6) + off5[f]
            pull = ss((f - fr(12.22)) / 12.0)
            # tail: from 6 cm past the fist, through the fist, down into the water
            d_out = (grip - C).normalized()
            tip = grip + Vector((0.01, 0.0, 0.07))          # the tail end pokes 7 cm out of the top of the fist
            pts0, L0 = sb._bezier([tip, tip.lerp(grip, 0.4), grip + Vector((0, 0, 0.02)), grip])
            P = [grip, grip + (C - grip) * 0.25 + Vector((0, 0, 0.08 + 0.05 * pull)), C + Vector((0.02, 0, 0.12)), C]
            pts1, L1 = sb._bezier(P)
            pts = pts0 + pts1[1:]; L = L0 + [L0[-1] + x for x in L1[1:]]
            Lt = sn.length
            def c_(s, pts=pts, L=L):
                u_ = Lt - s                      # distance from the tail tip
                if u_ <= L[-1]: p = sb._sample(pts, L, u_); scl = 1.0
                else: p = C - Vector((0, 0, min(0.05, u_ - L[-1]))); scl = 1.0 if u_ - L[-1] < 0.03 else 0.001
                t_ = sb._sample(pts, L, max(0, u_ - 0.01)) - sb._sample(pts, L, u_ + 0.01) if u_ < L[-1] - 0.01 else Vector((0, 0, 1))
                upv = Vector((0, 0, 1)) if abs(t_.normalized().z) < 0.9 else Vector((1, 0, 0))
                return p, upv, scl
            sn.pose(f, c_)
        for f in frames: pose5(f)
        def mv5(f, v): off5[f] = off5[f] - v; pose5(f)          # the tail shifts so the fist skin touches it (0-3 mm)
        settle_contact(_hand_masks(meshes, 'R'), sn, frames, mv5)
        # camera: macro on the hand + tail, following the tail up
        gs = []
        for f in frames:
            sc.frame_set(f); gs.append(wpos(arm, 'RightHand').copy())
        gs = smooth_vecs(gs, 3.0)
        for f, gp in zip(frames, gs):
            put_cam(cam, f, gp + Vector((0.10, -0.42, 0.22 + 0.16 * (1 - ss((f - F0) / 16.0)))), gp + Vector((-0.06, 0.02, -0.12)), 26)   # starts higher: the fist down in the bowl is not hidden by the rim   # above the rim, looking down: fist + tail from the water

    if shot in ('6a', '6b'):
        sb.TOWEL_MARGIN[0] = 0.065
        B.ps1_apply(S['set'], 128, 0.5)          # PS1 set modifiers now (idempotent), so the snake is fitted to the rendered tiles
        FLOOR_T = floor_bvh(S['set'])
        arm, meshes, objs, cloth = man('towel')
        sn = Snake(2.4); out['snake'] = sn
        ps1.wobble([sn.mesh], SNAKE_SNAP)      # PS1 vertex snap on BEFORE the contact/floor fitting, so the fit is on the rendered shape
        M = Vector((3.83, 2.98, fz + 0.028))          # left toe clear of the wall panel (x 4.77, y > 2.99), ring clear of the bowl          # the mouth stays put; the ring shrinks toward it
        Lfull = sn.length
        # each gulp lasts until just before the next one (slow, smooth swallows: no vertex jumps > 4.5 cm/frame)
        gulps = [(fr(13.60), fr(14.26), 2.196, 1.90), (fr(14.30), fr(15.21), 1.90, 1.55), (fr(15.25), fr(15.82), 1.55, 1.18),
                 (fr(15.86), fr(16.38), 1.18, 0.84), (fr(16.42), fr(16.86), 0.84, 0.52), (fr(16.90), fr(17.24), 0.52, 0.26),
                 (fr(17.26), fr(17.50), 0.26, 0.10)]
        # continuous, smooth swallow (no stop-start gulps: those made the whole loop jerk). Speed ramps in/out over
        # ~1 s with a gentle 15% pulse per hand push; the total is exactly 2.196 -> 0.10 m between 13.70 s and 17.50 s
        T0, T1 = fr(13.70), fr(17.50)
        def _v(f):
            if f <= T0 or f >= T1: return 0.0
            ramp = (0.5 - 0.5 * math.cos(math.pi * min(1.0, (f - T0) / 22.0))) * (0.5 - 0.5 * math.cos(math.pi * min(1.0, (T1 - f) / 22.0)))
            return ramp * (1 + 0.15 * math.sin(2 * math.pi * (f - T0) / 16.0))
        sub = [T0 + i / 10.0 for i in range((T1 - T0) * 10 + 1)]
        cum = [0.0]
        for x0, x1 in zip(sub, sub[1:]): cum.append(cum[-1] + 0.05 * (_v(x0) + _v(x1)))
        tot = cum[-1]
        def lvis(f):
            if f <= T0: return Lfull
            if f >= T1: return 0.10
            i = int(round((f - T0) * 10)); return Lfull - (Lfull - 0.10) * cum[i] / tot
        def gap(f):   # tail end: 12 cm short of the mouth, eased in at "stuff it" (13.0-13.8 s, sine ease: no jerk)
            u = max(0.0, min(1.0, (f - fr(13.0)) / (fr(13.8) - fr(13.0))))
            return 0.12 - 0.14 * (0.5 - 0.5 * math.cos(math.pi * u))
        allf = list(range(CUTS['6a'][0], END + 1))
        state = {}
        dzs = {}
        for f in allf:
            lv = lvis(f); gp = gap(f)
            R = (lv + sn.snout + gp) / (2 * math.pi)
            c_ = ring_curve(M + Vector((-0.7071 * R, 0.7071 * R, 0)), R, math.radians(-45), sn.snout, lvis=lv)   # mouth at the ring's front-right, ring behind it (away from camera + knees)
            jaw = -12 + 8 * max(0.0, min(1.0, (0.03 - gp) / 0.03 + 0.5))
            sn.pose(f, c_, jaw_deg=jaw)
            if f < POP - 1:      # the belly rests ON the floor tiles (0-1 mm): the gap between the snake's low skin and the
                # (PS1-snapped) tiles right under it, then shift the ring by that much
                sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); e = sn.mesh.evaluated_get(dg); me = e.to_mesh()
                vs = sorted(((e.matrix_world @ v.co) for v in me.vertices), key=lambda q: q.z)[:40]; e.to_mesh_clear()
                gaps_ = []
                for q in vs:
                    hit = FLOOR_T.ray_cast(q + Vector((0, 0, 0.03)), Vector((0, 0, -1)), 0.1)[0]
                    if hit is not None: gaps_.append(q.z - hit.z)
                dzs[f] = 0.0006 - (min(gaps_) if gaps_ else min(q.z for q in vs) - fz)
            state[f] = (R, lv, gp, c_, jaw)
        # the height fix is smoothed over time (max over +-2 frames, then a Gaussian): the facets/snapping change the
        # lowest point a little every frame, and following that exactly made the whole ring shake
        ks_ = sorted(dzs); env_ = [max(dzs[k] for k in ks_ if abs(k - f) <= 2) for f in ks_]
        env_ = dict(zip(ks_, [v.z for v in smooth_vecs([Vector((0, 0, e_)) for e_ in env_], 1.5)]))
        for f in allf:
            R, lv, gp, c0, jaw = state[f]; dz = env_.get(f, env_[ks_[-1]])
            def c_(s_, c0=c0, dz=dz):
                p, u_, k_ = c0(s_); return p + Vector((0, 0, dz)), u_, k_
            sn.pose(f, c_, jaw_deg=jaw); state[f] = (R, lv, gp, c_)
        # pop: the tiny ring vanishes in 3 frames
        sn.arm.scale = (2.4,) * 3; sn.arm.keyframe_insert('scale', frame=POP - 1)
        sn.arm.scale = (0.0001,) * 3; sn.arm.keyframe_insert('scale', frame=POP + 2)
        sn.mesh.hide_render = False; sn.mesh.keyframe_insert('hide_render', frame=1)
        sn.mesh.hide_render = True; sn.mesh.keyframe_insert('hide_render', frame=POP + 3)
        for fc in sn.mesh.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
        def seq():
            q = mocap.Sequence(fps=FPS); q.add('get_up_from_floor_2', start=7.3, end=7.70, speed=0.075, hold=1.0); return q   # stays on his knees (only the kneeling part, slowed)
        mouth = M.copy()
        res = place_so(arm, seq, allf[0], (4.15, 3.00), (1, 0, 0), fz, 'RightHand', allf[0] + 5, (mouth.x + 0.02, mouth.y + 0.04))
        B.smooth_action(arm, allf[0], allf[-1], lambda f: 2.0); B.upright(arm, allf)
        kneel_fix(arm, meshes, allf, fz)
        out['men'].append(dict(arm=arm, meshes=meshes, cloth=cloth, res=res, held=[]))
        faces.key(meshes, allf[0], 'angry'); faces.key(meshes, fr(15.0), 'neutral'); faces.key(meshes, fr(16.0), 'blink'); faces.key(meshes, fr(16.0) + 4, 'neutral')
        def tail_pt(f, back):
            R, lv, gp, c_ = state[min(f, POP - 1)]
            p, _, _ = c_(max(0.0, lv - back)); return p
        def head_pt(f):
            R, lv, gp, c_ = state[min(f, POP - 1)]
            p, _, _ = c_(0.0); return p
        side, fwd, hip = B.body_axes(arm, allf[0])
        # right hand: fist round the tail ~9 cm before it enters the mouth (pushes 4 cm in on each gulp)
        def push(f):      # the fist nudges forward with each swallow pulse (in step with the 16-frame pulse above)
            if f <= T0 or f >= T1: return 0.0
            return _v(f) / 1.15 * (0.5 + 0.5 * math.sin(2 * math.pi * (f - T0) / 16.0))
        # hands stay OFF the mouth so the tail entering it reads: right fist round the tail ~24 cm back from its end,
        # left hand on the body ~20 cm behind the head (both shrink with the ring); after the last push he lets go and sits back
        def body_pt(f, s_):
            R, lv, gp, c_ = state[min(f, POP - 1)]
            p, _, _ = c_(max(0.0, min(lv, s_))); return p
        def bR(f):
            R, lv, gp, c_ = state[min(f, POP - 1)]; return lv - min(0.24, 0.35 * lv) + 0.025 * push(f)
        def bL(f):
            R, lv, gp, c_ = state[min(f, POP - 1)]; return min(0.20, 0.30 * lv)
        def let_go(f): return Vector((0, 0, 0.20)) * ss((f - fr(16.85)) / 10.0) - fwd * 0.12 * ss((f - fr(16.85)) / 10.0)
        ikR = ik_arm(arm, 'R', allf, lambda f: body_pt(f, bR(f)) + Vector((0, 0, 0.055)) + fwd * -0.02 + let_go(f),
               lambda f: hip + side * 0.6 + Vector((0, 0, 0.3)), aim_fn=lambda f: body_pt(f, bR(f) + 0.06) + Vector((0, 0, 0.03)) + let_go(f), aim_infl=0.45)
        ikL = ik_arm(arm, 'L', allf, lambda f: body_pt(f, bL(f)) + Vector((0, 0, 0.075)) + fwd * -0.02 + let_go(f),
               lambda f: hip - side * 0.6 + Vector((0, 0, 0.3)), aim_fn=lambda f: body_pt(f, bL(f) - 0.06) + Vector((0, 0, 0.02)) + let_go(f), aim_infl=0.45)
        fist(arm, 'R', allf, 60, 70); fist(arm, 'L', allf, 5, 10)     # fist round the tail from above; guide hand resting on the body
        def hand_low(masks):
            dg = bpy.context.evaluated_depsgraph_get(); low = 9.0
            for o_, idx in masks:
                e = o_.evaluated_get(dg); me = e.to_mesh(); M_ = e.matrix_world
                low = min([low] + [(M_ @ me.vertices[i].co).z for i in idx]); e.to_mesh_clear()
            return low
        def mover(ik, masks=None):
            def mv(f, v):
                sc.frame_set(f)
                for o_ in (ik[0], ik[2]):
                    if o_ is None: continue
                    o_.location = o_.location + v; o_.keyframe_insert('location', frame=f)
                if masks is not None:          # never push the fingers into the floor
                    sc.frame_set(f); dz = fz + 0.0015 - hand_low(masks)
                    if dz > 0:
                        for o_ in (ik[0], ik[2]):
                            if o_ is None: continue
                            o_.location.z += dz; o_.keyframe_insert('location', frame=f)
            return mv
        def floor_clamp(ik, masks):   # fingers never under the floor: raise the hand (smoothed envelope, no shake)
            need = []
            for f in allf:
                sc.frame_set(f); need.append(max(0.0, fz + 0.002 - hand_low(masks)))
            env = [max(need[max(0, i - 3):i + 4]) for i in range(len(need))]
            env = smooth_vecs([Vector((0, 0, e_)) for e_ in env], 1.2)
            for f, e_ in zip(allf, env):
                if e_.z > 1e-5: mover(ik)(f, Vector((0, 0, e_.z * 1.15)))
        held = [f for f in allf if f < fr(16.85)]           # both hands on the snake until he lets go
        mR, mL = _hand_masks(meshes, 'R'), _hand_masks(meshes, 'L')
        for ik, ms in ((ikR, mR), (ikL, mL)):
            floor_clamp(ik, ms); settle_contact(ms, sn, held, mover(ik, ms), passes=8)
        after = [f for f in allf if f >= fr(16.85)]       # let go: the hands only stay clear of the snake
        both = held + after                                          # one continuous fit (no jump at the let-go)
        finger_fit(arm, meshes, 'R', sn, both, 60, 70); finger_fit(arm, meshes, 'L', sn, both, 5, 10)
        rel = fr(16.85)
        for s_, (lo_, up_) in (('R', (60, 70)), ('L', (5, 10))):     # let go: the fingers open from where they were
            names = ('Lower_Fingers_' + s_, 'Upper_Fingers_' + s_)
            sc.frame_set(rel - 1); k0 = [arm.pose.bones[n].rotation_euler.x for n in names]
            for f in after:
                o_ = ss((f - rel + 1) / 4.0)
                for n, a0 in zip(names, k0):
                    pb = arm.pose.bones[n]; pb.rotation_euler = (a0 * (1 - 0.95 * o_), 0, 0); pb.keyframe_insert('rotation_euler', frame=f)
        lift = {f: 0.025 * ss((f - rel + 1) / 6.0) for f in after}       # ... and the hands lift up off the snake
        for ik in (ikR, ikL):
            for f in after:
                for o_ in (ik[0], ik[2]):
                    if o_ is None: continue
                    sc.frame_set(f); o_.location = o_.location + Vector((0, 0, lift[f])); o_.keyframe_insert('location', frame=f)
        for ik, ms in ((ikR, mR), (ikL, mL)):
            settle_contact(ms, sn, both, mover(ik, ms), passes=6, sigma=2.0, clear_only=set(after))
        # sparkle puff
        out['props'] += make_sparkle(Vector((mouth.x - 0.03, mouth.y, fz + 0.04)), POP)
        if shot == '6a':     # line-follow: slide low along the ring/tail to the snake's mouth
            for f in frames:
                u = ss((f - F0) / (F1 - F0))
                m = mouth
                put_cam(cam, f, Vector((m.x + 0.22, m.y - 0.46, 0.30)).lerp(Vector((m.x + 0.10, m.y - 0.27, 0.17)), u),
                        Vector((m.x - 0.10, m.y + 0.10, 0.03)).lerp(m + Vector((-0.01, 0, 0.02)), u), 32)
        else:                # top-down push-in on the shrinking loop, still moving on the last frame
            for f in frames:
                u = (f - F0) / (F1 - F0)
                m = Vector((mouth.x - 0.10, mouth.y, fz + 0.02))
                put_cam(cam, f, m + Vector((-0.50, -0.18, 0.70)).lerp(Vector((-0.34, -0.10, 0.44)), ease_out(u)), m + Vector((-0.02, 0, 0)), 30)
    for fc in cam.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    return out

def make_sparkle(at, f0, n=12):
    """cartoon pop: 4-point stars + soft white puff balls bursting out and fading (emissive warm white)."""
    import random
    rnd = random.Random(3); objs = []
    sm = mat('sparkle', (1.0, 0.95, 0.8), rough=0.4, spec=0.2)
    b = sm.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (1.0, 0.95, 0.75, 1); b.inputs['Emission Strength'].default_value = 6.0
    pm = mat('puff', (0.95, 0.95, 0.95), rough=0.9, spec=0.1)
    for i in range(n):
        bm = bmesh.new()
        pts = []
        for k in range(8):
            a = k * math.pi / 4; r = 0.022 if k % 2 == 0 else 0.007
            pts.append(bm.verts.new((r * math.cos(a), r * math.sin(a), 0)))
        bm.faces.new(pts); bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.003)
        o = obj_from_bm(bm, 'SPARK%d' % i, sm)
        d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0.4, 1.4))).normalized()
        dist = rnd.uniform(0.10, 0.22); spin = rnd.uniform(-2, 2)
        o.rotation_euler = (math.radians(rnd.uniform(60, 90)), 0, rnd.uniform(0, 6.28))
        for f in range(f0 - 1, f0 + 20):
            u = max(0.0, (f - f0) / 16.0)
            o.location = at + d * dist * ease_out(u)
            s_ = 0.0 if f < f0 else (math.sin(math.pi * min(1.0, u)) * 1.4)
            o.scale = (max(1e-4, s_),) * 3; o.rotation_euler.z += spin * 0.1
            o.keyframe_insert('location', frame=f); o.keyframe_insert('scale', frame=f); o.keyframe_insert('rotation_euler', frame=f)
        objs.append(o)
    for i in range(6):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.03)
        o = obj_from_bm(bm, 'PUFF%d' % i, pm)
        for p in o.data.polygons: p.use_smooth = False
        d = Vector((math.cos(i * 1.05), math.sin(i * 1.05), 0.5)).normalized()
        for f in range(f0 - 1, f0 + 16):
            u = max(0.0, (f - f0) / 12.0)
            o.location = at + d * 0.07 * ease_out(u)
            s_ = 0.0 if f < f0 else max(1e-4, math.sin(math.pi * min(1.0, u)) * 1.3)
            o.scale = (s_,) * 3; o.keyframe_insert('location', frame=f); o.keyframe_insert('scale', frame=f)
        objs.append(o)
    return objs

def ps1_pass(out):
    B.ps1_apply(out['set'], 128, 0.5)
    # the big wall mirror reflects garbage (a green band) once the set is decimated: give it a dull, PS1-style finish
    for m in bpy.data.materials:
        if m.name.startswith('Mirror') and m.use_nodes:
            for n in m.node_tree.nodes:
                if n.type == 'BSDF_PRINCIPLED':
                    n.inputs['Base Color'].default_value = (0.32, 0.34, 0.36, 1); n.inputs['Roughness'].default_value = 0.55
                    n.inputs['Metallic'].default_value = 0.0
    if out['snake']:
        # measure the snake's world scale on a frame BEFORE the pop (its armature scales to ~0 at the pop)
        f_ = bpy.context.scene.frame_current; bpy.context.scene.frame_set(min(bpy.context.scene.frame_start, POP - 5))
        ps1.textures([out['snake'].mesh], 128)
        if not any(m_.name == 'ps1_wobble' for m_ in out['snake'].mesh.modifiers): ps1.wobble([out['snake'].mesh], SNAKE_SNAP)
        bpy.context.scene.frame_set(f_)
    ps1.textures([o for o in out['props'] if o.type == 'MESH'] + [c for m in out['men'] for c in m['cloth'] if c.name.startswith('TOWEL')], 32)

def red_x(img, f):
    """owner override 2: a plain red X shape slams onto the screen for 0.5 s (drawn on the low-res frame)."""
    from PIL import ImageDraw
    if not (XF[0] <= f <= XF[1]): return img
    k = f - XF[0]; s = [1.7, 1.25, 1.0][k] if k < 3 else 1.0
    W, H = img.size; cx, cy = W / 2, H * 0.40; r = W * 0.16 * s; w = max(3, int(W * 0.045 * s))
    d = ImageDraw.Draw(img)
    for a, b in (((cx - r, cy - r), (cx + r, cy + r)), ((cx - r, cy + r), (cx + r, cy - r))):
        d.line([a, b], fill=(200, 16, 16), width=w)
    return img

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; SHOT, MODE, OUT = a[0], a[1], a[2]
    os.makedirs(OUT, exist_ok=True)
    out = build(SHOT); sc = bpy.context.scene
    F0, F1 = CUTS[SHOT]
    if len(a) > 4: F0, F1 = int(a[3]), int(a[4])
    if MODE == 'blend':
        bpy.ops.wm.save_as_mainfile(filepath=f'{OUT}/shot_{SHOT}.blend'); os._exit(0)
    if MODE == 'check':
        for f in sorted(set([F0, (F0 + F1) // 2, F1] + [int(x) for x in a[5:]])):
            sc.frame_set(f); render(f'{OUT}/chk_{SHOT}_{f:03d}.png', 270, 480, 8)
        os._exit(0)
    if MODE == 'ps1': ps1_pass(out)
    from PIL import Image
    for f in range(F0, F1 + 1):
        if os.path.exists(f'{OUT}/f_{f:04d}.png'): continue
        sc.frame_set(f)
        if MODE == 'raw': render(f'{OUT}/f_{f:04d}.png', 540, 960, 16)
        else:
            render(f'{OUT}/lo_{f:04d}.png', 270, 480, 8)
            im = red_x(Image.open(f'{OUT}/lo_{f:04d}.png').convert('RGB'), f)
            arr = ps1.post_array(np.array(im), (540, 960))
            Image.fromarray(ps1.post_array(arr, (1080, 1920), levels=256) if False else arr).save(f'{OUT}/f_{f:04d}.png')
    os._exit(0)
