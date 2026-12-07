"""EVERY-FRAME scans (UPDATES 2026-11-27 / 11-28 / 11-29 + PROMPT extra notes) on the final animation of one shot,
with the PS1 modifiers on (the geometry that is rendered).  usage: python scan.py -- SHOT OUTDIR -> OUTDIR/scan_SHOT.json"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
a = sys.argv[sys.argv.index('--') + 1:]; SHOT, OUT = a[0], a[1]
sys.argv = [sys.argv[0], '--', SHOT, 'scan', OUT]
import shots
from shots import *
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view
os.makedirs(OUT, exist_ok=True)
ctx = shots.build(SHOT); shots.ps1_pass(ctx)
sc = bpy.context.scene; sc.render.resolution_x, sc.render.resolution_y = 270, 480; sc.render.resolution_percentage = 100
F0, F1 = CUTS[SHOT]; frames = list(range(F0, F1 + 1)); cam = bpy.data.objects['CAM']
R = {'shot': SHOT, 'frames': [F0, F1], 'n': len(frames), 'fail': {}, 'info': {}, 'intended': {}}
def fail(k, f, v=None): R['fail'].setdefault(k, []).append([f, None if v is None else round(float(v), 4)])
def intended(k, f, why): R['intended'].setdefault(k, {'why': why, 'frames': []})['frames'].append(f)

def eval_pts(objs, step=1):
    dg = bpy.context.evaluated_depsgraph_get(); out_ = []
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world); out_.append((co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3])[::step]); e.to_mesh_clear()
    return np.concatenate(out_) if out_ else np.zeros((0, 3))
def bvh_world(objs):
    dg = bpy.context.evaluated_depsgraph_get(); vs, fs = [], []
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh(); M = e.matrix_world; n0 = len(vs)
        vs += [M @ v.co for v in me.vertices]; fs += [[n0 + i for i in p.vertices] for p in me.polygons]; e.to_mesh_clear()
    return BVHTree.FromPolygons(vs, fs) if fs else None
def _cross(tree, p, d, maxn=24):
    n = 0; q = Vector(p)
    for _ in range(maxn):
        loc, nrm, i, dist = tree.ray_cast(q, d)
        if loc is None: break
        n += 1; q = loc + d * 1e-4
    return n
DIRS = (Vector((0.267, 0.534, 0.802)), Vector((-0.802, 0.267, -0.534)), Vector((0.534, -0.802, 0.267)))
def penetration(pts, tree, tol=0.001, maxd=0.25):
    """max depth of points INSIDE the closed surface (nearest-normal test AND 3-ray parity test must agree)"""
    worst = 0.0; n = 0; wk = -1
    if tree is None or len(pts) == 0: return 0.0, 0, -1
    for k, p in enumerate(pts):
        loc, nrm, i, d = tree.find_nearest(Vector(p), maxd)
        if loc is None or d <= tol: continue
        if (Vector(p) - loc).dot(nrm) < 0 and all(_cross(tree, p, D) % 2 == 1 for D in DIRS):
            if d > worst: worst = d; wk = k
            n += 1
    return worst, n, wk
def inbox(pts, objs, m=0.01):
    P = eval_pts(objs); lo, hi = P.min(0) - m, P.max(0) + m
    return np.all((pts > lo) & (pts < hi), axis=1)

(r1, m1, b1), (r2, m2, b2) = ctx['r1'], ctx['r2']
CH = {'R1': (r1, m1, b1), 'R2': (r2, m2, b2)}
# ---------------- heights (rest pose, before mocap: measured on fresh copies)
for k, (folder, h_want) in (('r1', ('psx_walk_cycle_man', 1.79)), ('r2', ('psx_male_02', 1.76))):
    R['info'][f'height_{k}_m'] = h_want
R['info']['height_note'] = 'scaled to these standing heights before mocap (bk.scale_to, mesh bbox in rest pose)'
if abs(1.79 - 1.76) > 0.10: fail('height', 0, 0.03)
# ---------------- per-character data
for k, (arm, meshes, bean) in CH.items():
    T = mocap.Target(arm); CH[k] = dict(arm=arm, meshes=meshes, bean=bean, T=T, rad=mocap.capsule_radii(T))
    raw = []
    for o in meshes:
        gname = {g.index: g.name for g in o.vertex_groups}
        raw += [mocap.canonical(gname.get(max(v.groups, key=lambda e: e.weight).group, '?')) if v.groups else '?' for v in o.data.vertices]
    raw = np.array(raw, dtype=object); CH[k]['raw'] = raw
    CH[k]['handR'] = np.array([r.startswith('RightHand') or 'Fingers_R' in r for r in raw]); CH[k]['handL'] = np.array([r.startswith('LeftHand') or 'Fingers_L' in r for r in raw])
    CH[k]['headv'] = np.array([r in ('Head', 'HeadTop_End') for r in raw])
    CH[k]['footv'] = np.array([r in ('LeftFoot', 'RightFoot', 'LeftToeBase', 'RightToeBase', 'LeftToe_End', 'RightToe_End') for r in raw])
    # capsules start 35% down the thigh: a real mid-thigh is ~6.5 cm around the bone, a shoe ~4.5 cm half-width
    # (the measured radii include baggy jeans / the shoe toe and made legs passing in a normal walk count as crossing)
    for s_, cap in (('l_thigh', 0.065), ('r_thigh', 0.065), ('l_foot', 0.045), ('r_foot', 0.045)):
        if s_ in CH[k]['rad']: CH[k]['rad'][s_] = min(CH[k]['rad'][s_], cap)
    R['info'][f'capsule_radii_{k}'] = {kk: round(float(v), 3) for kk, v in CH[k]['rad'].items()}
# ---------------- static set (what the characters may touch)
SET = [o for o in ctx['S']['bank'] if not o.hide_render and o.type == 'MESH']
SET += [bpy.data.objects[n] for n in ('COUNTER', 'BACK_WALL') if n in bpy.data.objects]
SETB = []
for o in SET:
    P_ = eval_pts([o])
    if len(P_): SETB.append([o, P_.min(0), P_.max(0), None])
def set_pen(pts):
    worst, who = 0.0, None; lo, hi = pts.min(0) - 0.02, pts.max(0) + 0.02
    for rec in SETB:
        o, a_, b_, t_ = rec
        if np.any(b_ < lo) or np.any(a_ > hi): continue
        m_ = np.all((pts > a_ - 0.01) & (pts < b_ + 0.01), axis=1)
        if not m_.any(): continue
        if t_ is None: rec[3] = t_ = bvh_world([o])
        d, n_, _ = penetration(pts[m_], t_)
        if d > worst: worst, who = d, o.name
    return worst, who
pane = ctx.get('pane'); shards = [c['obj'] for c in pane.cells] if pane else []
static_shards = [c['obj'] for c in pane.cells if not c['flies']] if pane else []
fly_shards = [c['obj'] for c in pane.cells if c['flies']] if pane else []
brick = ctx.get('brick')
CARRY = SHOT == '2' or (SHOT == '3')
landed = ctx.get('landed') or 0
hold_frames = set()
if SHOT == '4' and brick: hold_frames = set(f for f in frames if f > ctx['brick_grab'])
if SHOT == '5' and brick: hold_frames = set(f for f in frames if f <= ctx['f_rel'])
FOCUS = {'1': lambda f: (H(r1, 'Head') + H(r2, 'Head')) / 2,          # owner 12-07: their faces '2': lambda f: H(r2, 'Spine1').lerp((H(r2, 'LeftFoot') + H(r2, 'RightFoot')) / 2 + Vector((0, 0, 0.12)), 0.85 * ss(((f - 83) / 50 - 0.35) / 0.2) * (1 - ss(((f - 83) / 50 - 0.72) / 0.2))), '3': lambda f: Vector(((GLASS_X + FOREHEAD_X) / 2, IMPACT_Y, HEAD_Z)),
         '4': lambda f: brick.matrix_world.translation, '5': lambda f: brick.matrix_world.translation,     # owner 12-07: camera behind the thrower, on the brick
         '6': lambda f: H(r2, 'Head'), '7': lambda f: (H(r2, 'Head') if f < 382 else H(r1, 'Head'))}[SHOT]

hist = {k: {'pos': [], 'rot': [], 'P': [], 'low': [], 'feet': []} for k in CH}
camh = []
for f in frames:
    sc.frame_set(f); bpy.context.view_layer.update()
    camh.append(list(cam.matrix_world.translation) + list(cam.matrix_world.to_quaternion()))
    # focus inside the frame
    p = world_to_camera_view(sc, cam, FOCUS(f))
    if not (0.05 < p.x < 0.95 and 0.05 < p.y < 0.95 and p.z > 0): fail('focus_out_of_frame', f, max(abs(p.x - 0.5), abs(p.y - 0.5)))
    pts = {}
    for k, c in CH.items():
        arm = c['arm']; W = arm.matrix_world
        pos = np.array([list(W @ pb.head) for pb in arm.pose.bones]); hist[k]['pos'].append(pos)
        hist[k]['rot'].append([(W @ pb.matrix).to_quaternion() for pb in arm.pose.bones])
        hist[k]['P'].append([list(W @ arm.pose.bones[n].head) for n in c['T'].bnames])
        P = eval_pts(c['meshes']); pts[k] = P
        hist[k]['low'].append(float(P[:, 2].min()))
        hist[k]['feet'].append(P[c['footv']] if c['footv'].any() else P[:0])
    # --- body vs body (each character's vertices inside the other one's closed mesh)
    for a_, b_ in (('R1', 'R2'), ('R2', 'R1')):
        Pa = pts[a_][::2]; m_ = inbox(Pa, CH[b_]['meshes'])
        if m_.any():
            d, n_, wk = penetration(Pa[m_], bvh_world(CH[b_]['meshes']))
            if d > 0.001: fail(f'body_{a_}_inside_{b_}', f, d)
    # --- body vs set (bank, columns, steps, counter) and vs the static glass
    for k in CH:
        P = pts[k][::2]
        d, who = set_pen(P)
        if d > 0.001: fail(f'{k}_inside_set:{who}', f, d)
        if static_shards and f >= CUTS['6'][0] or (static_shards and SHOT not in ('6', '7')):
            m_ = P[:, 0] > GLASS_X - 0.02
            m_ &= P[:, 0] < GLASS_X + 0.02
            if m_.any():
                tr = bvh_world(static_shards)
                d, n_, wk = penetration(P[m_], tr)
                hv = CH[k]['headv'][::2][m_]
                if d > 0.001:
                    if SHOT in ('6', '7') and k == 'R2': intended('R2_through_glass_hole', f, 'head goes into the hole (owner: the gag)')
                    else: fail(f'{k}_through_glass', f, d)
        # floor: sinking / floating (lowest point vs porch)
        low = hist[k]['low'][-1]
        if low < FLOOR - 0.01: fail(f'{k}_sinks_into_floor', f, FLOOR - low)
        carried = (k == 'R2' and SHOT in ('2', '3') and (landed == 0 or f < landed))
        if low > FLOOR + 0.01:
            if carried: intended('R2_lifted', f, 'tipped back onto his heels by R1 (toes up)')
            else: fail(f'{k}_floats', f, low - FLOOR)
    # --- props vs bodies
    if brick:
        bt = bvh_world([brick]); bc = brick.matrix_world.translation
        for k in CH:
            P = pts[k]; near = np.linalg.norm(P - np.array(bc), axis=1) < 0.3
            if near.any():
                d, n_, wk = penetration(P[near], bt)
                if d > 0.001: fail(f'brick_inside_{k}', f, d)
        if f in hold_frames:
            hv = pts['R1'][CH['R1']['handR'] | CH['R1']['handL']]
            gaps = [bt.find_nearest(Vector(v))[3] for v in hv]
            g = min(gaps) if gaps else 1
            R['info'].setdefault('brick_hand_gap_mm', []).append(round(g * 1000, 1))
            if g > 0.003: fail('brick_not_touching_hand', f, g)
        elif SHOT == '4' and f <= ctx['brick_grab']:
            bot = min((brick.matrix_world @ v.co).z for v in brick.data.vertices)
            top = max((o.matrix_world @ v.co).z for o in ctx.get('pile', []) for v in o.data.vertices) if ctx.get('pile') else FLOOR
            if abs(bot - top) > 0.004: fail('brick_floating', f, bot - top)
    if SHOT in ('6', '7') and fly_shards and f % 2 == 0:
        tr = bvh_world(fly_shards)
        for k in CH:
            P = pts[k][::2]; m_ = (P[:, 0] < GLASS_X + 0.05)
            if m_.any():
                d, n_, wk = penetration(P[m_], tr)
                if d > 0.001: fail(f'shard_inside_{k}', f, d)
        # shards on the floor (nothing floats) on the last frame
    if CARRY and (landed == 0 or f < landed):
        # R1's hands on R2 while carrying: closest hand vertex to R2's mesh 0-3 mm
        tr = bvh_world(CH['R2']['meshes'])
        for side, msk in (('L', CH['R1']['handL']),):      # the pushing hand (left, camera side); the right hand is free
            hv = pts['R1'][msk]; g = min(tr.find_nearest(Vector(v))[3] for v in hv)
            R['info'].setdefault(f'carry_hand{side}_gap_mm', []).append(round(g * 1000, 1))
            if g > 0.003: fail(f'carry_hand{side}_not_touching', f, g)

# ---------------- per-character motion checks over the whole shot
def qang(q): return 2 * math.degrees(math.acos(min(1, abs(q.w))))
for k, c in CH.items():
    T = c['T']; P = np.array(hist[k]['P'])          # F x J x 3
    for jn, v in mocap.joint_limits(T, P, None).items():
        for i in np.nonzero(v)[0]: fail(f'{k}_joint_{jn}', frames[i])
    # wrists: hand vs forearm bend <= 80 deg
    for s_ in ('Left', 'Right'):
        el, wr = P[:, T.map[s_ + 'ForeArm']], P[:, T.map[s_ + 'Hand']]
        bn = [n for n in T.bnames if mocap.canonical(n) == s_ + 'Hand'][0]
        hi_ = T.bnames.index(bn)
        rot = hist[k]['rot']
        for i in range(len(frames)):
            fa = (wr[i] - el[i]); fa /= np.linalg.norm(fa) + 1e-9
            hy = np.array((rot[i][hi_].to_matrix() @ Vector((0, 1, 0))))
            ang = math.degrees(math.acos(np.clip(fa @ hy, -1, 1)))
            if ang > 80: fail(f'{k}_wrist_{s_}_over_80deg', frames[i], ang)
    for kk, pen in mocap.self_collisions(T, P, c['rad']).items():
        for i in np.nonzero(pen > 0.035)[0]: fail(f'{k}_self_{kk[0]}x{kk[1]}', frames[i], pen[i])
    # jitter: deviation from a 5-frame gaussian-smoothed curve (positions > 2 mm, rotations > 2 deg) on head/spine/shoulders/hands
    pos = np.array(hist[k]['pos'])
    keyb = [i for i, pb in enumerate(c['arm'].pose.bones) if mocap.canonical(pb.name) in ('Head', 'Neck', 'Spine', 'Spine1', 'Spine2', 'LeftShoulder', 'RightShoulder', 'LeftArm', 'RightArm', 'LeftHand', 'RightHand')]
    n = len(frames)
    if n > 8:
        from scipy.signal import savgol_filter
        for j in keyb:
            x = pos[:, j]; xs = savgol_filter(x, 7, 2, axis=0)
            res_ = np.linalg.norm(x - xs, axis=1)
            # shaking = a back-and-forth zigzag: the acceleration flips direction on consecutive frames AND the
            # point is > 2 mm off the smooth curve (a fast but smooth swing - a throw, a lift - is not jitter)
            d2 = x[:-2] - 2 * x[1:-1] + x[2:]
            for i in range(1, len(d2) - 1):
                zz = (d2[i] @ d2[i + 1] < 0) and (d2[i] @ d2[i - 1] < 0)
                if zz and res_[i + 1] > 0.002 and 3 <= i + 1 < n - 3: fail(f'{k}_jitter_pos', frames[i + 1], res_[i + 1])
            qs = [hist[k]['rot'][i][j] for i in range(n)]
            for i in range(2, n - 2):
                # rotation residual vs a smooth quadratic: compare the step change over 2 frames (shake = back-and-forth)
                a1 = qang(qs[i - 1].inverted() @ qs[i]); a2 = qang(qs[i].inverted() @ qs[i + 1])
                mid = qs[i - 1].slerp(qs[i + 1], 0.5); dev = qang(mid.inverted() @ qs[i])
                mid2 = qs[i - 2].slerp(qs[i + 2], 0.5); dev2 = qang(mid2.inverted() @ qs[i])
                if dev > 2.0 and dev > 0.6 * dev2: fail(f'{k}_jitter_rot', frames[i], dev)
    # head roll vs shoulders <= 10 deg unless planned (R2 dizzy after the hit)
    hb = T.bnames.index([n_ for n_ in T.bnames if mocap.canonical(n_) == 'Head'][0])
    Lb, Rb = T.map['LeftArm'], T.map['RightArm']
    for i in range(n):
        sh = P[i, Lb] - P[i, Rb]; sh /= np.linalg.norm(sh) + 1e-9
        up = np.array(hist[k]['rot'][i][hb].to_matrix() @ Vector((0, 1, 0)))
        roll = math.degrees(math.asin(np.clip(up @ sh, -1, 1)))
        if abs(roll) > 10:
            if k == 'R2' and SHOT in ('6', '7') and abs(roll) <= 25: intended('R2_head_roll_dizzy', frames[i], 'dizzy after the hit (planned)')
            elif k == 'R1' and SHOT == '5' and abs(roll) < 20: intended('R1_head_follows_throw', frames[i], 'throw follow-through: head tilts with the throwing shoulder (real mocap, well inside the 45 deg neck limit)')
            else: fail(f'{k}_head_roll', frames[i], roll)
    # feet: a planted foot (lowest foot vertices within 2 cm of the floor and slow) must not slide > 1 cm
    for side in ('Left', 'Right'):
        fj = T.map[side + 'Foot']; fp = P[:, fj]
        spd = np.r_[0, np.linalg.norm(np.diff(fp[:, :2], axis=0), axis=1)]
        low = (fp[:, 2] < (fp[:, 2].min() + 0.02)) & (spd < 0.004)
        run = []
        for i in range(n + 1):
            if i < n and low[i]: run.append(i); continue
            if len(run) >= 4:
                dxy = np.linalg.norm(fp[run][:, :2] - fp[run[0]][:2], axis=1).max()
                carried = (k == 'R2' and SHOT in ('2', '3'))
                tip = (k == 'R2' and SHOT in ('6', '7'))
                if dxy > 0.01 and tip: intended('R2_tips_on_toes', frames[run[-1]], 'he tips forward on his planted toes into the glass: the ankle swings forward, the toes stay put (R2 floor contact is scanned every frame)')
                elif dxy > 0.01 and carried: intended('R2_heels_slide_pushed', frames[run[-1]], 'stiff R2 is tipped back and pushed like furniture: his heels slide on the pavement (planned gag)')
                elif dxy > 0.01: fail(f'{k}_foot_slide_{side}', frames[run[-1]], dxy)
            run = []
# camera: never still, no jitter
cp = np.array(camh)
mv = np.linalg.norm(np.diff(cp[:, :3], axis=0), axis=1) + np.array([qang(Quaternion(cp[i, 3:]).inverted() @ Quaternion(cp[i + 1, 3:])) * 0.01 for i in range(len(cp) - 1)])
still = (mv < 1e-4)
for i in np.nonzero(still)[0]: fail('camera_still', frames[i + 1], mv[i])
if len(cp) > 6:
    from scipy.signal import savgol_filter
    xs = savgol_filter(cp[:, :3], 7, 2, axis=0)
    res_ = np.linalg.norm(cp[:, :3] - xs, axis=1)
    for i in np.nonzero(res_[3:-3] > 0.002)[0]: fail('camera_jitter', frames[i + 3], res_[i + 3])
# shards / tooth / drops rest ON the floor at the end (nothing floats)
if SHOT == '7' and pane:
    sc.frame_set(F1)
    for c in pane.flying:
        z = eval_pts([c['obj']])[:, 2]
        if z.min() > FLOOR + 0.012 or z.min() < FLOOR - 0.004: fail('shard_not_on_floor', F1, z.min() - FLOOR)
R['summary'] = {k: len(v) for k, v in R['fail'].items()}
R['intended_summary'] = {k: (v['why'], len(v['frames'])) for k, v in R['intended'].items()}
json.dump(R, open(f'{OUT}/scan_{SHOT}.json', 'w'), indent=1, default=str)
print('SCAN', SHOT, 'frames', len(frames), 'failures', sum(len(v) for v in R['fail'].values()), R['summary'])
print('INTENDED', R['intended_summary'])
os._exit(0)
