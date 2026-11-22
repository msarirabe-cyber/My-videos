"""Scene "yard": shots 7-14 (frames 313-839), Larry's backyard. Timed to ../words.json (Whisper). Run through run.py.

SHOT LIST (frame = round(t*30)+1; moves named after CLAUDE.md 13.3)
 7  f313-386  front retreat (2)        FOCUS Larry carrying the box of balloons, sets it on the stack ("bought 45 giant weather balloons")
    f386-398  whip travel to the tank
 8  f398-406  macro insert (7)         FOCUS his hand on the helium valve ("filled them")
    f406-427  pull back / crane        FOCUS the balloon swelling over the tank ("with helium")
 9  f428-452  macro insert, new angle  FOCUS rope + knot at the chair arm, his hands tying ("and tied them")
    f452-482  line-follow (11)         FOCUS up the rope to the 45-balloon cluster ("to his lawn chair")
10  f483-535  dive to high angle       FOCUS sandwiches in the cooler, the soda can going in ("packed sandwiches, a soda")
11  f536-585  slow lateral dolly (15)  FOCUS pellet gun across his lap ("and a pellet gun")
    f585-648  tilt up along the barrel FOCUS the balloons above ("pop the balloons when he wanted to come down")
12  f649-676  over-the-shoulder (1)    FOCUS the two friends leaning back on the ropes as the chair lifts
    f676-712  crane-up (8)             FOCUS Larry rising in the chair, waving ("His plan was to float about 30 feet")
    f712-744  wrap-around (4)          FOCUS the backyard below him ("over his backyard")
13  f745-797  macro insert, slow orbit FOCUS pocketknife on the tether; it snaps at f787 ("But when he cut the rope")
14  f798-839  object-follow from below FOCUS Larry shooting up, a sandwich drops past the lens ("he went flying") -> next scene: high pull-back

Body motion = CMU mocap only (pick_up_box, idle_standing, kneel, place_object, sit_down_get_up + idle_still / wave / two_hand_work / surprised, drag_heavy).
On top of mocap (allowed): arm IK so hands sit ON props, finger grip poses, props following hands.
Set YARD_FAST=1 for a quick test build without the neighbourhood; YARD_CHECK=1 prints mocap.check for every character."""
import sys, os; sys.path.insert(0, '.')
from lib import *; import chars, sets, props, mocap, anim
from mathutils import Matrix
FPS = 30; FRAMES = (313, 839); F0 = FRAMES[0]; NF = FRAMES[1] - FRAMES[0] + 1
FAST = bool(os.environ.get('YARD_FAST')); CHECK = bool(os.environ.get('YARD_CHECK'))
YX, YY = 0.0, 30.0
CUT = 787; LAUNCH = 790          # rope snaps / chair takes off
G = 9.81

def sstep(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def win(f0, f1, rin=8, rout=8):
    """weight per scene frame: 0 -> 1 over [f0-rin, f0], 1 until f1, -> 0 by f1+rout (rin/rout 0 = step)"""
    f = np.arange(F0, F0 + NF, dtype=float)
    a = sstep((f - (f0 - rin)) / rin) if rin else (f >= f0) * 1.0
    b = sstep(((f1 + rout) - f) / rout) if rout else (f <= f1) * 1.0
    return a * b
def Zr(f):
    """height of the flying rig (chair + Larry + balloons)"""
    f = np.asarray(f, float)
    z = 10.0 * sstep((f - 655) / 70.0)
    z = z + .12 * np.sin((f - 725) / 30 * 2.2) * (f > 725) * sstep((f - 725) / 20) * (1 - sstep((f - 736) / 10))      # gentle bob, steady for the knife macro
    t = np.maximum(f - LAUNCH, 0) / FPS
    return z + .5 * 26.0 * t * t

# ---------------------------------------------------------------- numpy helpers on mocap arrays
def fit_len(M, hips, n):
    if len(M) >= n: return M[:n].copy(), hips[:n].copy()
    k = n - len(M); return np.concatenate([M, np.repeat(M[-1:], k, 0)]), np.concatenate([hips, np.repeat(hips[-1:], k, 0)])
def xform(M, hips, deg, src, dst):
    Rz = mocap.rot_axis('Z', math.radians(deg)); s = np.array([src[0], src[1], 0.0]); d = np.array([dst[0], dst[1], 0.0])
    return Rz @ M, (hips - s) @ Rz.T + d
def fix_root(T, M):
    """bones above the hips (the rig's root) must stay at rest: mocap.place() turns them with the heading, which swings the whole
    character around the rig origin (mocap.apply bug with heading != 0 on rigs whose hips have a parent bone) - worked around here"""
    i = T.parent[T.map['Hips']]; M = M.copy()
    while i >= 0: M[:, i] = T.R[i]; i = T.parent[i]
    return M
def unit(v): return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
def palm(T, P, side):
    """palm centre, palm normal (out of the palm), finger direction, thumb-side direction - per frame, world"""
    h, i1, p1, m1 = (P[:, T.j(side + k)] for k in ('Hand', 'HandIndex1', 'HandPinky1', 'HandMiddle1'))
    sgn = 1 if side == 'Left' else -1
    n = unit(-sgn * np.cross(i1 - h, p1 - h)); u = unit(m1 - h); pc = h + .8 * (m1 - h); vt = unit(i1 - p1)
    return pc, n, u, vt
def hand_bones(T, side): return [i for i, b in enumerate(T.bnames) if mocap.canonical(b).startswith(side + 'Hand')]
def orient_hand(T, M, hips, side, w, n_des, u_des=None):
    """turn the hand (wrist) so the palm faces n_des (and fingers point along u_des), weight w per frame"""
    P = mocap.target_fk(T, M, hips); pc, n, u, vt = palm(T, P, side); F = len(M)
    n_des = unit(np.broadcast_to(np.asarray(n_des, float), (F, 3)))
    if u_des is None: R = mocap.swing(n, n_des)
    else:
        u_des = np.broadcast_to(np.asarray(u_des, float), (F, 3)); u_des = unit(u_des - n_des * (u_des * n_des).sum(-1, keepdims=True))
        Bc = np.stack([n, u, np.cross(n, u)], -1); Bd = np.stack([n_des, u_des, np.cross(n_des, u_des)], -1); R = Bd @ np.swapaxes(Bc, -1, -2)
    R = mocap.slerp_mats(np.broadcast_to(np.eye(3), (F, 3, 3)), R, np.asarray(w, float)); M = M.copy()
    for i in hand_bones(T, side): M[:, i] = R @ M[:, i]
    return M
def ik_to(T, M, hips, side, goal, w, off=(0, 0, 0)):
    """arm IK so the palm point (palm centre + off[0]*finger dir + off[1]*thumb dir + off[2]*palm normal) reaches goal, weight w per frame"""
    P = mocap.target_fk(T, M, hips); pc, n, u, vt = palm(T, P, side); wr = P[:, T.j(side + 'Hand')]
    pt = pc + u * off[0] + vt * off[1] + n * off[2]; goal = np.broadcast_to(np.asarray(goal, float), pt.shape)
    return mocap.arm_ik(T, M, hips, side, wr + np.asarray(w, float)[:, None] * (goal - pt), P)
def frame_mat(x, y, z, o, s=1.0):
    m = Matrix.Identity(4)
    for i in range(3): m[i][0], m[i][1], m[i][2], m[i][3] = x[i] * s, y[i] * s, z[i] * s, o[i]
    return m
def key_mats(obj, mats, f0, const_after=True):
    """bake world matrices (list) onto obj from frame f0 (obj keeps its scale from the matrix)"""
    obj.rotation_mode = 'QUATERNION'; prev = None
    for i, m in enumerate(mats):
        obj.matrix_world = m; q = obj.rotation_quaternion.copy()
        if prev is not None and q.dot(prev) < 0: q.negate(); obj.rotation_quaternion = q
        prev = q; obj.keyframe_insert('location', frame=f0 + i); obj.keyframe_insert('rotation_quaternion', frame=f0 + i)
    for fc in obj.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
def show(objs, f_on=None, f_off=None):
    """render-visible only for f_on <= frame <= f_off"""
    for o in objs:
        for d in [o] + descendants(o):
            if f_on is not None and f_on > F0:
                d.hide_render = True; d.keyframe_insert('hide_render', frame=F0); d.keyframe_insert('hide_render', frame=f_on - 1)
                d.hide_render = False; d.keyframe_insert('hide_render', frame=f_on)
            if f_off is not None:
                d.hide_render = False; d.keyframe_insert('hide_render', frame=f_off)
                d.hide_render = True; d.keyframe_insert('hide_render', frame=f_off + 1)
            d.hide_render = False
def line(name, r, mat):
    """taut rope between two moving points: a unit cylinder, baked per frame with set_line"""
    bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=r, depth=1, location=(0, 0, 0)); o = bpy.context.object; o.name = name
    for v in o.data.vertices: v.co.z += .5
    for p in o.data.polygons: p.use_smooth = True
    assign(o, mat); return o
def set_line(o, A, B, f0):
    mats = []
    for a, b in zip(A, B):
        d = Vector(b) - Vector(a); L = max(d.length, 1e-4); q = Vector((0, 0, 1)).rotation_difference(d.normalized())
        mats.append(Matrix.Translation(Vector(a)) @ q.to_matrix().to_4x4() @ Matrix.Diagonal((1, 1, L, 1)))
    o.rotation_mode = 'QUATERNION'; prev = None
    for i, m in enumerate(mats):
        loc, q, sc = m.decompose()
        if prev is not None and q.dot(prev) < 0: q.negate()
        prev = q; o.location = loc; o.rotation_quaternion = q; o.scale = sc
        for p in ('location', 'rotation_quaternion', 'scale'): o.keyframe_insert(p, frame=f0 + i)
    for fc in o.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
def set_rope(name, r, mat, A, B, sag, f0, n=8):
    """rope from A[f] to B[f] as n short segments on a sagging curve (sag[f] = vector the middle hangs by); returns the segments"""
    A = np.asarray(A, float); B = np.asarray(B, float); sag = np.asarray(sag, float); segs = []
    def pt(k): t = k / n; p = A + (B - A) * t + sag * (4 * t * (1 - t)); p[:, 2] = np.maximum(p[:, 2], .012); return p
    for k in range(n):
        o = line(f'{name}_{k}', r, mat); set_line(o, pt(k), pt(k + 1), f0); segs.append(o)
    return segs
def grip(arm, T, side, w, angs=((70, 85, 60), (18, 30, 25))):
    """finger pose on top of the mocap: curl the fingers of one hand (weight w per scene frame) - for holding things"""
    act = arm.animation_data.action; sgn = 1 if side == 'Left' else -1
    h, i1, p1 = T.j(side + 'Hand'), T.j(side + 'HandIndex1'), T.j(side + 'HandPinky1')
    n = unit(sgn * np.cross(T.H[i1] - T.H[h], T.H[p1] - T.H[h]))
    for f in ('Index', 'Middle', 'Ring', 'Pinky', 'Thumb'):
        for k in (1, 2, 3):
            b = T.j(f'{side}Hand{f}{k}'); c = T.j(f'{side}Hand{f}{k + 1}')
            if b is None or c is None: continue
            d = T.H[c] - T.H[b]
            if np.linalg.norm(d) < 1e-6: continue
            ang = (angs[1] if f == 'Thumb' else angs[0])[k - 1]; ax = np.cross(n, d) * (.6 if f == 'Thumb' else 1)
            qg = mocap.mat_to_quat((T.R[b].T @ mocap.rot_axis(ax, math.radians(ang)) @ T.R[b])[None])[0]
            fcs = [act.fcurves.find(f'pose.bones["{T.bnames[b]}"].rotation_quaternion', index=i) for i in range(4)]
            if any(fc is None for fc in fcs): continue
            q = np.stack([np.array([kp.co[1] for kp in fc.keyframe_points]) for fc in fcs], 1)
            if (q[0] * qg).sum() < 0: qg = -qg
            q2 = q * (1 - w[:, None]) + qg[None] * w[:, None]; q2 /= np.linalg.norm(q2, axis=1, keepdims=True)
            for i, fc in enumerate(fcs):
                co = np.empty(len(fc.keyframe_points) * 2); fc.keyframe_points.foreach_get('co', co); co[1::2] = q2[:, i]; fc.keyframe_points.foreach_set('co', co); fc.update()
def result(arm, T, M, hips, f0, act):
    r = mocap.Result(); r.action, r.M, r.hips, r.T, r.info, r.rad = act, M, hips, T, {}, None; r.frames = (f0, f0 + len(M) - 1); r.floor_z = 0.0; return r
def top_of(o):
    while o.parent: o = o.parent
    return o

# ---------------------------------------------------------------- the scene
def build():
    clear(); S = bpy.context.scene; S.frame_start, S.frame_end = FRAMES
    sets.hdri(strength=1.0, rot=2.4)
    if FAST: sets.plane('ground', (200, 200), (0, 0, -.02), sets.grass_mat())
    else: sets.neighborhood()
    rope_m = new_mat('tether_rope', (.72, .62, .42), rough=.9)
    rig = bpy.data.objects.new('rig', None); S.collection.objects.link(rig); rig.location = (YX, YY, 0)
    def ride(o):
        bpy.context.view_layer.update(); mw = o.matrix_world.copy(); o.parent = rig; o.matrix_world = mw

    # ---------------- Larry: seated pose first (chair is fitted to it)
    at = (YX, YY, 0); r, arm, ms = chars.make_larry(at); ch = sets.lawn_chair()
    ND = 839 - 536 + 1
    up = mocap.Sequence(fps=30); up.add('idle_still', start=1.0, end=5.1); up.add('wave', start=.3, end=3.0, blend=.35)
    up.add('two_hand_work', start=1.25, end=3.2, blend=.3); up.add('surprised', start=3.3, end=5.0, blend=.15)
    rd = anim.seated_mix(arm, up, ND, start_frame=536, at=at); T = rd.T; MD, HD = rd.M, rd.hips
    s = anim.fit_chair(arm, ch, 540, at); bpy.context.view_layer.update(); CH = ch.location.copy()
    anchors = [(-.36 * s, -.06 * s, .70 * s), (.36 * s, -.06 * s, .70 * s), (-.25 * s, .3 * s, .9 * s), (.25 * s, .3 * s, .9 * s)]
    cl, bl, rp = props.balloon_cluster(45, anchors=anchors); cl.location = (CH.x, CH.y, 0)
    KN = np.array([CH.x + anchors[0][0], CH.y + anchors[0][1], anchors[0][2]])            # knot he ties (chair arm, his right side)
    TA = np.array([CH.x - .37 * s, CH.y + .20 * s, .68 * s]); TB = np.array([CH.x + .36 * s, CH.y + .20 * s, .68 * s])   # tether tie points
    # cooler bag hanging on the chair arm (his left); hollow so the food is seen going in
    c, lid = props.cooler(); closed = (lid.location.copy(), lid.rotation_euler.copy())
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, .24)); cut = bpy.context.object; cut.scale = (.32, .20, .40)
    md = c.modifiers.new('hollow', 'BOOLEAN'); md.object = cut; md.operation = 'DIFFERENCE'; md.solver = 'EXACT'
    bpy.context.view_layer.objects.active = c; bpy.ops.object.modifier_apply(modifier='hollow'); bpy.data.objects.remove(cut)
    c.scale = (.8, .8, .8); c.rotation_euler = (0, 0, math.pi / 2); c.location = (CH.x + .345, CH.y - .19, .72 * s - .41)
    COOL = np.array(c.location); floor_z = COOL[2] + .04 * .8 + .002; rim_z = COOL[2] + .24 * .8
    lid.location = (0, .24 / 2 + .02, .24 + .11); lid.rotation_euler = (math.radians(-80), 0, 0)
    for p in ('location', 'rotation_euler'): lid.keyframe_insert(p, frame=535)
    lid.location, lid.rotation_euler = closed
    for p in ('location', 'rotation_euler'): lid.keyframe_insert(p, frame=536)
    for fc in lid.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
    sw1 = props.sandwich('sandwich_a'); sw1.location = (COOL[0], COOL[1] + .07, floor_z); sw1.rotation_euler = (0, 0, .3)
    sw2 = props.sandwich('sandwich_b'); sw2.location = (COOL[0] + .005, COOL[1] + .068, floor_z + .054); sw2.rotation_euler = (0, 0, 1.2)
    # pellet gun across the chair arms
    g = props.pellet_gun(); g.rotation_euler = (math.radians(90), 0, .10); g.location = (CH.x + .05, CH.y - .34, .75)
    bpy.context.view_layer.update(); sets.rest_on(g, mocap.body_meshes(arm) + meshes(ch) + rp); bpy.context.view_layer.update()
    gmw = g.matrix_world.copy(); GR = np.array(gmw @ Vector((-.27, .026, -.012))); GL = np.array(gmw @ Vector((.13, .026, .018)))
    show([g], 536)

    # ---------------- segment A (f313-392): carries the box in and sets it on the stack   [mocap pick_up_box]
    NA = 392 - 313 + 1; sq = mocap.Sequence(fps=30); sq.add('pick_up_box', start=2.45, end=4.75, speed=.86)
    ra = mocap.apply(arm, sq, at=(0, 0), heading=0); MA, HA = fit_len(ra.M, ra.hips, NA); P = mocap.target_fk(T, MA, HA)
    pcl = palm(T, P, 'Left')[0]; pcr = palm(T, P, 'Right')[0]; mid = (pcl + pcr) / 2
    iset = 30 + int(np.argmin(mid[30:70, 2])); vel = HA[42] - HA[22]; ang = math.degrees(math.atan2(vel[1], vel[0]))
    STACK = (YX - 2.7, YY + 1.5)
    MA, HA = xform(MA, HA, 180 - ang, mid[iset], STACK); P = mocap.target_fk(T, MA, HA)
    pcl, nl = palm(T, P, 'Left')[:2]; pcr, nr = palm(T, P, 'Right')[:2]; mid = (pcl + pcr) / 2
    bw = .40; kb = bw / .388; bh = .342 * kb          # 40 cm box: the hands are moved out onto its sides
    X = unit(pcl - pcr); Zb = np.zeros_like(X); Zb[:, 2] = 1; Zb = unit(Zb - X * (X * Zb).sum(-1, keepdims=True))
    lev = sstep((np.arange(NA) - (iset - 8)) / 8.0)[:, None]; Xf = X.copy(); Xf[:, 2] *= (1 - lev[:, 0]); X = unit(Xf)
    Zb = unit(np.array([0, 0, 1.0]) - X * X[:, 2:3]); Yb = np.cross(Zb, X); cen = mid.copy()
    hold = np.arange(NA) <= iset; cen[~hold] = cen[iset]; X[~hold] = X[iset]; Yb[~hold] = Yb[iset]; Zb[~hold] = Zb[iset]
    wA = win(F0, F0 + iset, 0, 6)[:NA]
    MA = ik_to(T, MA, HA, 'Left', cen + X * (bw / 2), wA, off=(0, 0, .012)); MA = ik_to(T, MA, HA, 'Right', cen - X * (bw / 2), wA, off=(0, 0, .012))
    box, _ = imp(f'{WORK}/ph/cardboard_box_01/cardboard_box_01.gltf', 'box_carried')
    key_mats(box, [frame_mat(X[i], Yb[i], Zb[i], cen[i] - Zb[i] * (bh / 2) + Yb[i] * (.033 * kb * .72 - .07), kb) for i in range(NA)], F0); box.scale = (kb, kb * .72, kb)
    z_top = float(cen[iset, 2] - bh / 2); k0 = z_top / .335; yaw = math.atan2(X[iset, 1], X[iset, 0]); stack = []
    b0, _ = imp(f'{WORK}/ph/cardboard_box_01/cardboard_box_01.gltf', 'box_0'); b0.scale = (k0, k0 * .5, k0); b0.rotation_euler = (0, 0, yaw); b0.location = (cen[iset, 0] - Yb[iset, 0] * .10, cen[iset, 1] - Yb[iset, 1] * .10, .007 * k0); stack.append(b0)
    for i, (dx, dy, rz, k) in enumerate(((.0, .86, .5, 1.1), (-.05, -.84, -.3, 1.0), (-.2, 1.75, 1.3, .9))):
        b, _ = imp(f'{WORK}/ph/cardboard_box_01/cardboard_box_01.gltf', f'box_{i + 1}'); b.scale = (k,) * 3; b.rotation_euler = (0, 0, rz); b.location = (cen[iset, 0] + dx, cen[iset, 1] + dy, .007 * k); stack.append(b)

    # ---------------- segment B (f393-482): at the helium tank, then kneels and ties the rope to the chair   [mocap idle_standing + kneel]
    NB = 482 - 393 + 1; sq = mocap.Sequence(fps=30); sq.add('idle_standing', start=1.0, end=1.12); sq.add('kneel', start=0.0, end=3.0, blend=.1)
    BAT = (KN[0] - .92, KN[1] - .16)
    rb = mocap.apply(arm, sq, at=BAT, heading=90); MB, HB = fit_len(rb.M, rb.hips, NB)
    tank, wheel = props.helium_tank(); tank.location = (BAT[0] + .46, BAT[1] - .40, 0); tank.rotation_euler = (0, 0, 0)
    VALVE = np.array([tank.location.x, tank.location.y, 1.30 + .15 + .009])
    wv = win(393, 409, 0, 9)[80:80 + NB]; wk = win(441, 482, 12, 0)[80:80 + NB]
    sq = mocap.Sequence(fps=30); sq.add('two_hand_work', start=2.0, end=3.6); rt = mocap.apply(arm, sq, at=(0, 0), heading=0); Pt = mocap.target_fk(T, rt.M, rt.hips); R90 = mocap.rot_axis('Z', math.radians(90))
    def tie(side):                        # the clip's own two-handed working motion, carried over to the knot
        w = (Pt[:, T.j(side + 'Hand')] - rt.hips)[:42]; w = (w - w.mean(0)) @ R90.T; m = np.linalg.norm(w, axis=1, keepdims=True); w = w * np.minimum(1, .07 / (m + 1e-9))
        out = np.zeros((NB, 3)); out[48:48 + len(w)] = w; return out
    MB = orient_hand(T, MB, HB, 'Right', wv * .85, (0, 0, -1)); MB = ik_to(T, MB, HB, 'Right', VALVE, wv, off=(0, 0, .008))
    MB = ik_to(T, MB, HB, 'Left', KN + np.array([-.08, .055, .05]) + tie('Left'), wk, off=(0, 0, .03)); MB = ik_to(T, MB, HB, 'Right', KN + np.array([-.10, -.04, .30]) + tie('Right') * .6, wk, off=(0, 0, .02))     # right hand holds the rope above the knot, left hand works the knot
    # one balloon swelling on the tank outlet
    ob = props.balloon(.65, name='balloon_fill'); ob.location = (VALVE[0] + .168, VALVE[1], 1.30 + .095); ob.rotation_euler = (math.radians(8), math.radians(45), 0)      # tilted out along the nozzle: clear of his head (exact mesh test, f400-427)
    for f in range(396, 428):
        k = .04 + .96 * sstep((f - 402) / 23.0) ** 1.3 + .02 * math.sin((f - 397) * .9) * sstep((f - 408) / 10.0); ob.scale = (k, k, k * (1 + .08 * (1 - k))); ob.keyframe_insert('scale', frame=f)
    show([ob], 396, 427)

    # ---------------- segment C (f483-535): drops the soda can into the cooler   [mocap place_object]
    NC = 535 - 483 + 1; sq = mocap.Sequence(fps=30); sq.add('place_object', start=1.93, end=3.75)
    rc = mocap.apply(arm, sq, at=(0, 0), heading=0); MC, HC = fit_len(rc.M, rc.hips, NC); irel = 521 - 483
    P = mocap.target_fk(T, MC, HC); pc, n, u, vt = palm(T, P, 'Left'); gp = pc + n * .04
    CAN_XY = (COOL[0] + .035, COOL[1] - .095); MC, HC = xform(MC, HC, -90, gp[irel], CAN_XY)
    P = mocap.target_fk(T, MC, HC); pc, n, u, vt = palm(T, P, 'Left'); wc = win(513, 526, 9, 7)[170:170 + NC]
    MC = ik_to(T, MC, HC, 'Left', pc + np.array([0, 0, .11]), wc); P = mocap.target_fk(T, MC, HC); pc, n, u, vt = palm(T, P, 'Left')      # keep the hand above the rim: he lets the can drop in
    can = props.soda_can(); ride(can); mats = []
    for i in range(NC):
        if i <= irel: Zc = vt[i]; Xc = n[i]; Yc = np.cross(Zc, Xc); o = pc[i] + n[i] * .04 - Zc * .061; mats.append(frame_mat(Xc, Yc, Zc, o)); last = (Xc, Yc, Zc, o.copy()); zc0 = float(pc[i, 2] + n[i, 2] * .04)
        else:
            t = (i - irel) / FPS; w = float(sstep((i - irel) / 4.0)); Zc = unit(last[2] * (1 - w) + np.array([0, 0, 1.0]) * w); Xc = unit(last[0] - Zc * (last[0] @ Zc)); Yc = np.cross(Zc, Xc)
            zc = max(zc0 - .5 * G * t * t, floor_z + .061); o = np.array([CAN_XY[0], CAN_XY[1], zc]) - Zc * .061; o[2] = max(o[2], floor_z); mats.append(frame_mat(Xc, Yc, Zc, o))
    key_mats(can, mats, 483); show([can], 483)

    # ---------------- segment D (f536-839): seated - gun on his lap, waves, cuts the tether, startled as he shoots up
    wgr = win(536, 734, 0, 9)[223:]; wgl = (win(536, 652, 0, 14) + win(752, 786, 14, 8))[223:]; wkn = win(748, CUT, 10, 7)[223:]
    MD = orient_hand(T, MD, HD, 'Right', wgr * .9, (0, 0, -1)); MD = orient_hand(T, MD, HD, 'Left', wgl * .9, (0, 0, -1))
    MD = ik_to(T, MD, HD, 'Right', GR, wgr, off=(0, 0, .07)); MD = ik_to(T, MD, HD, 'Left', GL, wgl, off=(0, 0, .07))
    FA0 = np.array([YX - 2.3, YY + .95]); FB0 = np.array([YX + 2.35, YY + 1.15])                      # where the friends stand
    dirA = unit(np.array([FA0[0] + .4, FA0[1] - .1, 1.0]) - (TA + np.array([0, 0, 10.0]))); CUTP = TA + dirA * .075      # cut point on the tether (rig frame)
    P = mocap.target_fk(T, MD, HD); wr = P[:, T.j('RightHand')]; i0, i1 = 748 - 536, CUT - 536
    wig = (wr - wr[i0:i1].mean(0)) * .2; wig *= np.minimum(1, .012 / (np.linalg.norm(wig, axis=1, keepdims=True) + 1e-9)); wig += np.outer(np.sin(np.arange(ND) * 1.5), dirA * 0 + np.array([0, .012, -.003]))         # keep the clip's own small motion + sawing
    wah = win(797, 839, 8, 0)[223:]; AR = np.array([CH.x - .36 * s, CH.y - .12 * s, .70 * s + .012]); AL = np.array([CH.x + .36 * s, CH.y - .12 * s, .70 * s + .012])   # launch: he clutches the chair arms
    MD = orient_hand(T, MD, HD, 'Right', wah * .9, (0, 0, -1)); MD = orient_hand(T, MD, HD, 'Left', wah * .9, (0, 0, -1))
    MD = ik_to(T, MD, HD, 'Right', AR, wah, off=(0, 0, .06)); MD = ik_to(T, MD, HD, 'Left', AL, wah, off=(0, 0, .06))
    MD = orient_hand(T, MD, HD, 'Right', wkn, (1, 0, 0), (0, -.15, -1)); MD = ik_to(T, MD, HD, 'Right', CUTP + wig, wkn, off=(0, .08, .025))

    # ---------------- one action for Larry
    M = fix_root(T, np.concatenate([MA, MB, MC, MD])); H = np.concatenate([HA, HB, HC, HD]); assert len(M) == NF
    for pb in arm.pose.bones: pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0)
    act = mocap.write_action(T, M, H, F0, 'larry_yard'); PL = mocap.target_fk(T, M, H)
    grip(arm, T, 'Right', np.clip(win(393, 409, 0, 6) + win(444, 482, 6, 0) + win(748, CUT + 2, 8, 4) + win(798, 839, 6, 0), 0, 1))
    grip(arm, T, 'Left', np.clip(win(444, 482, 6, 0) + win(483, 521, 0, 3) + win(798, 839, 6, 0), 0, 1), angs=((48, 60, 40), (15, 25, 20)))
    # knife in his right hand
    kn = props.pocketknife(); pc, n, u, vt = palm(T, PL, 'Right'); i0 = 742 - F0; zoff = Zr(np.arange(F0, F0 + NF))
    mats = []
    for i in range(i0, 792 - F0):
        Xk = vt[i]; Zk = -n[i]; Yk = np.cross(Zk, Xk); o = pc[i] + vt[i] * .045 + n[i] * .015 + np.array([0, 0, zoff[i]]); mats.append(frame_mat(Xk, Yk, Zk, o))
    key_mats(kn, mats, 742); show([kn], 742, 790)
    ia, ib = 441 - F0, 483 - F0; e0 = pc + n * .022                                    # rope end between his fingers while he ties (shot 9)
    show(set_rope('rope_end', .0055, rope_m, np.repeat(KN[None] + np.array([-.02, 0, .01]), ib - ia, 0), (palm(T, PL, 'Left')[0] + palm(T, PL, 'Left')[1] * .022 + palm(T, PL, 'Left')[3] * .08)[ia:ib], np.repeat(np.array([[0, 0, -.015]]), ib - ia, 0), 441, n=5), 441, 482)

    # ---------------- friends on the tethers (f649-839)   [mocap drag_heavy]
    NFr = 839 - 649 + 1; fr_hand = {}; friends = []
    for kind, pos, tie, t0 in (('friend_cap', FA0, TA, 5.0), ('friend_tank', FB0, TB, 5.3)):
        fr, farm, fms = chars.make_extra(kind, (pos[0], pos[1], 0)); d = tie[:2] - pos; hd = math.degrees(math.atan2(d[0], -d[1]))
        sq = mocap.Sequence(fps=30); sq.add('drag_heavy', start=t0, end=9.9, speed=.8)
        rf = mocap.apply(farm, sq, at=(pos[0], pos[1]), heading=hd); Mf, Hf = fit_len(rf.M, rf.hips, NFr); Tf = rf.T
        Pf = mocap.target_fk(Tf, Mf, Hf); pc, n, u, vt = palm(Tf, Pf, 'Right'); gr = pc + n * .018
        a = tie[None] + np.stack([np.zeros(NFr), np.zeros(NFr), Zr(np.arange(649, 840))], 1); dr = unit(a - gr)
        wl = np.ones(NFr) if kind == 'friend_cap' else win(649, LAUNCH, 0, 10)[649 - F0:]
        Mf = ik_to(Tf, Mf, Hf, 'Left', gr - dr * .13, wl, off=(0, 0, .018))
        for pb in farm.pose.bones: pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0)
        Mf = fix_root(Tf, Mf); fact = mocap.write_action(Tf, Mf, Hf, 649, kind + '_yard')
        rr = result(farm, Tf, Mf, Hf, 649, fact); mocap.fix_floor(farm, rr); fr_hand[kind] = gr - dr * .24 + (rr.hips - Hf); friends.append((kind, farm, rr))
        grip(farm, Tf, 'Right', np.ones(NFr)); grip(farm, Tf, 'Left', wl)
        show([top_of(farm)], 649)

    # ---------------- tethers: chair -> stake (till f648) / friend's hands (from f649); A is cut at f787, B slips free at launch
    fa = np.arange(F0, F0 + NF); rz = np.stack([np.zeros(NF), np.zeros(NF), Zr(fa)], 1); iF = 649 - F0
    STA = np.array([TA[0] - .45, TA[1] + .9, .03]); STB = np.array([TB[0] - .1, TB[1] + 1.1, .03])
    for st in (STA, STB):
        pg = props.cyl('stake', .011, .26, new_mat('stake', (.5, .5, .52), rough=.4, metal=1), (st[0], st[1], .04), (math.radians(12), 0, 0), 10, .002); show([pg], 428, 648)
    endA = np.concatenate([np.repeat(STA[None], iF, 0), fr_hand['friend_cap']]); endB = np.concatenate([np.repeat(STB[None], iF, 0), fr_hand['friend_tank']])
    iC = CUT - F0; iL = LAUNCH - F0
    Z3 = lambda k: np.repeat(np.array([[0, 0, -1.0]]), k, 0)
    slackA = np.concatenate([np.full(iF, .05), .05 + .10 * (1 - sstep((np.arange(NF - iF)) / 40.0))])[:, None]       # a little slack until the balloons take the load
    show(set_rope('tether_a', .0065, rope_m, (TA + rz)[:iC], endA[:iC], Z3(iC) * slackA[:iC], F0), 428, CUT - 1)
    stub = line('tether_a_stub', .0065, rope_m); set_line(stub, (TA + rz)[iC:], (TA + rz + dirA * .075)[iC:], CUT); show([stub], CUT)
    cp = (CUTP + rz)[iC]; fall = np.array([[cp[0], cp[1], max(.02, cp[2] - .5 * G * ((i - iC) / FPS) ** 2)] for i in range(iC, NF)])
    fall[:, :2] += (endA[iC:, :2] - cp[:2]) * sstep(np.arange(NF - iC) / 45.0)[:, None] * .75
    show(set_rope('tether_a_low', .0065, rope_m, fall, endA[iC:], Z3(NF - iC) * (.9 * sstep(np.arange(NF - iC) / 14.0))[:, None] + np.array([.5, .2, 0]) * sstep(np.arange(NF - iC) / 20.0)[:, None], CUT), CUT)
    Lb = float(np.linalg.norm((TB + rz)[iL] - endB[iL])); wrel = sstep((np.arange(NF) - iL) / 9.0)[:, None]
    endB2 = endB * (1 - wrel) + ((TB + rz) + np.array([.25, .15, -Lb])) * wrel
    show(set_rope('tether_b', .0065, rope_m, TA * 0 + (TB + rz), endB2, Z3(NF) * slackA * (1 - wrel) + np.array([.9, -.5, 0]) * wrel, F0), 428)

    # ---------------- everything that flies hangs on the rig
    for o in (top_of(arm), ch, cl, c, g, sw1, sw2): ride(o)
    for f in range(F0, F0 + NF):
        if f < 650 and f != F0: continue
        rig.location = (YX, YY, float(Zr(f))); rig.keyframe_insert('location', frame=f)
    for fc in rig.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    # the balloon cluster only exists once he has tied it on (shot 9)
    cl.keyframe_insert('location', frame=428); loc = cl.location.copy(); cl.location = (loc.x, loc.y, -3000); cl.keyframe_insert('location', frame=427); cl.location = loc
    for fc in cl.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = 'CONSTANT'

    # ---------------- camera: one flying camera, always moving
    def LP(f, bone): p = PL[f - F0, T.j(bone)]; return np.array([p[0], p[1], p[2] + float(Zr(f))])
    def V(*a): return tuple(float(x) for x in a)
    keys = []
    for f in (313, 325, 337, 349, 361, 373, 386):                   # 7 front retreat, low angle: he walks at the lens with the box
        b = cen[f - F0]; k = (f - 313) / 73.0
        keys.append((f, V(b[0] - 2.75 + .35 * k, b[1] - .8 + .5 * k, .62 + .1 * k), V(b[0], b[1], b[2] - .08)))
    keys += [
        (398, V(VALVE[0] - .30, VALVE[1] - .72, 1.68), V(*VALVE)),                       # 8 whip to the valve (macro)
        (406, V(VALVE[0] - .22, VALVE[1] - .84, 1.72), V(VALVE[0], VALVE[1], VALVE[2] + .05)),
        (427, V(VALVE[0] + 1.3, VALVE[1] - 3.0, 1.25), V(VALVE[0] + .1, VALVE[1] + .05, 2.05)),     #   pull back: the balloon swells over the tank
        (438, V(KN[0] + .22, KN[1] - .85, 1.12), V(KN[0], KN[1], KN[2] + .04)),          # 9 knot at the chair arm (macro)
        (452, V(KN[0] + .34, KN[1] - .98, 1.02), V(KN[0], KN[1], KN[2] + .10)),
        (466, V(KN[0] + .9, KN[1] - 2.4, .8), V(CH.x - .3, CH.y, 2.1)),                  #   line-follow up the rope
        (482, V(CH.x + 1.6, CH.y - 4.6, .9), V(CH.x, CH.y, 4.5)),                        #   ... to the 45 balloons
        (496, V(COOL[0] - .42, COOL[1] - .80, 1.25), V(COOL[0], COOL[1], floor_z + .05)),      # 10 dive to a high angle into the cooler
        (522, V(COOL[0] - .30, COOL[1] - .58, .98), V(COOL[0], COOL[1], floor_z + .05)),
        (535, V(COOL[0] - .26, COOL[1] - .50, .88), V(COOL[0], COOL[1] - .02, floor_z + .05)),
        (553, V(CH.x + .55, CH.y - 1.20, 1.28), V(*((GR + GL) / 2))),                    # 11 high angle from the front: the gun across his lap
        (585, V(CH.x + .12, CH.y - 1.32, 1.08), V(GL[0] + .1, GL[1], GL[2])),            #   lateral dolly along the gun to the muzzle
        (612, V(CH.x - .45, CH.y - 1.9, .62), V(CH.x + .2, CH.y - .1, 2.4)),             #   tilt up from the barrel ...
        (648, V(CH.x - 1.0, CH.y - 3.0, .5), V(CH.x, CH.y, 4.3)),                        #   ... to the balloons
    ]
    keys += [(660, V(FA0[0] - .75, FA0[1] + 1.15, 1.5), V(CH.x + .5, CH.y, 1.0)),                # 12 over a friend's shoulder: both friends lean back on the ropes as the chair lifts
             (676, V(FA0[0] - 1.0, FA0[1] + .5, 1.75), V(CH.x, CH.y, float(Zr(676)) + .9)),
             (694, V(CH.x - 3.7, CH.y - 2.3, float(Zr(694)) + .5), V(CH.x, CH.y, float(Zr(694)) + 1.05)),   #   crane up and round to his front: he waves
             (712, V(CH.x - 1.4, CH.y - 4.4, float(Zr(712)) + .8), V(CH.x, CH.y, float(Zr(712)) + 1.1))]
    for f, off in ((726, (.2, 1.9, 2.25)), (744, (.75, 1.55, 2.0))):                                 #   wrap round behind him: the backyard below
        z = float(Zr(f)); keys.append((f, V(CH.x + off[0], CH.y + off[1], z + off[2]), V(CH.x, CH.y - (0 if f == 726 else .5), z + .3 if f == 726 else z * .5)))
    c3 = CUTP + np.array([0, 0, 10.0])
    keys += [(752, V(c3[0] - .46, c3[1] + .10, c3[2] + .42), V(*c3)),                    # 13 pocketknife on the tether (close macro, slow orbit)
             (766, V(c3[0] - .48, c3[1] + .20, c3[2] + .37), V(*c3)), (789, V(c3[0] - .42, c3[1] + .30, c3[2] + .33), V(*c3)),
             (799, V(c3[0] + .9, c3[1] - 2.6, c3[2] - .4), V(c3[0], c3[1], c3[2] + float(Zr(799)) - 10 + .6))]      # after the snap: pull back fast so the chair shoots up past at a distance (no grazing the lens)
    lag = {802: 0, 808: 0, 814: 0, 820: .5, 826: 2.5, 832: 6.5, 839: 13.0}
    for f, dz in lag.items():                                                            # 14 from below as he rockets up; he pulls away at the end
        z = float(Zr(f)); k = (f - 802) / 37.0; keys.append((f, V(CH.x + 1.1 + .5 * k, CH.y - 3.4 - .6 * k, z - .9 - dz), V(CH.x, CH.y, z + 1.1)))
    cam = camera(keys[0][1], keys[0][2], 28); tgt = bpy.data.objects.new('cam_target', None); S.collection.objects.link(tgt); cam.rotation_euler = (0, 0, 0)
    anim.key_cam(cam, tgt, keys, lens_keys=[(313, 26), (386, 28), (398, 55), (406, 50), (427, 26), (438, 45), (452, 42), (482, 22), (496, 35), (535, 40), (553, 30), (585, 32), (648, 22),
                                            (712, 24), (744, 20), (752, 62), (789, 58), (799, 26), (806, 22), (839, 22)])
    # a sandwich shaken loose drops past the lens (shot 14)
    sf = props.sandwich('sandwich_fall'); f1, f2 = 803, 815; S.frame_set(f2); p2 = np.array(cam.matrix_world.translation) + np.array([-.16, .22, .05]); p1 = COOL + np.array([0, 0, float(Zr(f1)) + .3]); mats = []
    for f in range(f1, 840):
        k = (f - f1) / (f2 - f1); xy = p1[:2] + (p2[:2] - p1[:2]) * min(k, 1.6); z = p1[2] + (p2[2] - p1[2]) * k + 2.0 * k * (1 - k) if k <= 1 else p2[2] - 6.0 * (k - 1) - 14 * (k - 1) ** 2
        q = Matrix.Rotation(f * .55, 4, 'X') @ Matrix.Rotation(f * .31, 4, 'Y'); q.translation = Vector((xy[0], xy[1], z)); mats.append(q)
    key_mats(sf, mats, f1); show([sf], f1)

    # ---------------- checks
    if CHECK:
        segs = (('A carry', 313, 392, [m for o in stack for m in meshes(o)]), ('B tank/kneel', 393, 482, [tank] + meshes(ch)), ('C cooler', 483, 535, [c] + meshes(ch)), ('D seated', 536, 839, meshes(ch) + [g]))
        for nm, a, b, obs in segs:
            print('CHECK Larry', nm); mocap.check(arm, result(arm, T, M[a - F0:b - F0 + 1], H[a - F0:b - F0 + 1], a, act), obstacles=obs, every=3)
        for kind, farm, rf in friends: print('CHECK', kind); mocap.check(farm, rf, every=3)
        lab = np.array(mocap.vertex_parts(mocap.body_meshes(arm), step=1)); msk = np.array([l.startswith('LeftHand') or l.startswith('LeftForeArm') for l in lab]); worst = 0
        for f in range(505, 530):          # cooler: is the hand in the opening (inner box) or through a wall?
            S.frame_set(f); p = mocap._eval_points(mocap.body_meshes(arm), bpy.context.evaluated_depsgraph_get(), step=1)[msk]; q = p - COOL
            outer = (np.abs(q[:, 0]) < .096) & (np.abs(q[:, 1]) < .144) & (q[:, 2] > 0) & (q[:, 2] < .19); inner = (np.abs(q[:, 0]) < .08) & (np.abs(q[:, 1]) < .128) & (q[:, 2] > .03)
            worst = max(worst, int((outer & ~inner).sum()))
        print('COOLER: most hand/forearm vertices inside a wall on any frame f505-529:', worst)
        S.frame_set(560); bpy.context.view_layer.update(); print('GUN vs body triangles touching at f560:', sets.intersections([g], mocap.body_meshes(arm)), ' vs chair:', sets.intersections([g], meshes(ch)))
    print('YARD s=%.3f chair=%s KN=%s TA=%s VALVE=%s COOL=%s iset=f%d box k=%.2f stack k0=%.2f' % (s, tuple(round(x, 2) for x in CH), KN.round(2), TA.round(2), VALVE.round(2), COOL.round(2), F0 + iset, kb, k0))
    S.frame_start, S.frame_end = FRAMES; S.render.fps = FPS; S.frame_set(F0)       # importers overwrite the frame range - set it last
    return S
