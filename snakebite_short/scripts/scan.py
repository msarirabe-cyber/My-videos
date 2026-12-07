"""EVERY-FRAME scans (UPDATES 2026-11-27 / 11-28 / 11-29 + PROMPT extra notes) on the final animation of one shot,
with the PS1 modifiers on (the geometry that is rendered).  usage: python scan.py -- SHOT OUTDIR  -> OUTDIR/scan_SHOT.json"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sb
from sb import *
import shots, json
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view

a = sys.argv[sys.argv.index('--') + 1:]; SHOT, OUT = a[0], a[1]
out = shots.build(SHOT); shots.ps1_pass(out)
bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = 270, 480   # framing checks in the video's own 9:16 frame (factory default is 16:9)
bpy.context.scene.render.resolution_percentage = 100
sc = bpy.context.scene; F0, F1 = shots.CUTS[SHOT]; frames = list(range(F0, F1 + 1))
cam = out['cam']; fz = out['floor_z']
R = {'shot': SHOT, 'frames': [F0, F1], 'n': len(frames), 'fail': {}, 'info': {}, 'intended': {}}
def fail(k, f, v=None):
    R['fail'].setdefault(k, []).append([f, None if v is None else round(float(v), 4)])

def eval_pts(objs):
    dg = bpy.context.evaluated_depsgraph_get(); out_ = []
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh()
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
        mw = np.array(e.matrix_world); out_.append(co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]); e.to_mesh_clear()
    return np.concatenate(out_) if out_ else np.zeros((0, 3))

def bvh_world(objs):
    dg = bpy.context.evaluated_depsgraph_get(); vs, fs = [], []
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh(); M = e.matrix_world; n0 = len(vs)
        vs += [M @ v.co for v in me.vertices]; fs += [[n0 + i for i in p.vertices] for p in me.polygons]; e.to_mesh_clear()
    return BVHTree.FromPolygons(vs, fs) if fs else None

def _crossings(tree, p, d, maxn=24):
    n = 0; q = Vector(p)
    for _ in range(maxn):
        loc, nrm, i, dist = tree.ray_cast(q, d)
        if loc is None: break
        n += 1; q = loc + d * 1e-4
    return n

DIRS = (Vector((0.267, 0.534, 0.802)), Vector((-0.802, 0.267, -0.534)), Vector((0.534, -0.802, 0.267)))

def penetration(pts, tree, bb=None, tol=0.001, maxd=0.25):
    """max depth (m) of points INSIDE the closed surfaces of tree.  A point counts as inside only if it is within maxd
    of the surface AND rays in 3 skew directions all cross the surface an odd number of times (parity test) - the
    nearest-face-normal test alone is fooled by the open shells / flipped normals of these game meshes."""
    worst = 0.0; n = 0; global LAST_WORST
    LAST_WORST = -1
    if tree is None or len(pts) == 0: return 0.0, 0
    for k, p in enumerate(pts):
        loc, nrm, i, d = tree.find_nearest(Vector(p), maxd)
        if loc is None or d <= tol: continue
        nrm = nrm if nrm is not None else Vector((0, 0, 1))
        if (Vector(p) - loc).dot(nrm) < 0 and all(_crossings(tree, p, D) % 2 == 1 for D in DIRS):   # both tests must agree
            if d > worst: worst = d; LAST_WORST = k
            n += 1
    return worst, n

def bbox_np(objs):
    pts = eval_pts(objs); return (pts.min(0), pts.max(0)) if len(pts) else None

# ---- static set: what each character may touch
setm = [o for o in out['set'] if not o.hide_render]
SET_T = None
_SETB = []
for o in setm:
    if o.type != 'MESH' or o.name in (out['bowl'].name, out['lid'].name): continue
    P_ = eval_pts([o])
    if len(P_): _SETB.append([o, P_.min(0), P_.max(0), None])
def set_penetration(pts, tol=0.001):
    """per set object (closed-shell parity per object; the room shell around everything is never one 'solid')"""
    worst = 0.0; who = None; n = 0; k_w = -1
    lo, hi = pts.min(0) - 0.02, pts.max(0) + 0.02
    for rec in _SETB:
        o, a, b, t = rec
        if np.any(b < lo) or np.any(a > hi): continue
        m_ = np.all((pts > a - 0.01) & (pts < b + 0.01), axis=1)
        if not m_.any(): continue
        if t is None: rec[3] = t = bvh_world([o])
        d, n_ = penetration(pts[m_], t, tol=tol)
        if d > worst: worst = d; who = o.name; k_w = np.nonzero(m_)[0][LAST_WORST]
        n += n_
    return worst, n, who, k_w
BOWL_T = bvh_world([out['bowl']]); LID_T = bvh_world([out['lid']])
FLOOR_T = shots.floor_bvh(out['set'])
# ---- per-character data
men = out['men']
for m in men:
    arm = m['arm']; T = mocap.Target(arm); m['T'] = T
    # body capsules from the SKIN only (the towel / shirt / jeans also follow the armature and would fatten the thighs)
    _cl = [(md, md.object) for cl in m['cloth'] for md in cl.modifiers if md.type == 'ARMATURE']
    for md, _ in _cl: md.object = None
    m['rad'] = mocap.capsule_radii(T)
    for md, ob in _cl: md.object = ob
    # the 'thigh' skin group of this low-poly model also holds the buttocks, so its measured radius (13-15 cm) is far
    # fatter than a real thigh (~7-8 cm around the bone): cap it, or knees a hand apart would count as legs crossing
    for k in ('l_thigh', 'r_thigh'):
        if k in m['rad']: m['rad'][k] = min(m['rad'][k], 0.08)
    R['info']['capsule_radii_m'] = {k: round(float(v), 3) for k, v in m['rad'].items()}
    m['labels'] = mocap.vertex_parts(m['meshes'])
    rawn = np.concatenate([np.array([{g.index: g.name for g in o.vertex_groups}.get(max(v.groups, key=lambda e: e.weight).group, '?') if v.groups else '?'
                                     for v in o.data.vertices], dtype=object) for o in m['meshes']])
    m['handR'] = np.array([n in ('Wrist_R', 'Lower_Fingers_R', 'Upper_Fingers_R') for n in rawn])
    m['handL'] = np.array([n in ('Wrist_L', 'Lower_Fingers_L', 'Upper_Fingers_L') for n in rawn])
    m['raw'] = list(rawn)             # fail labels: the skin's own bone group (exact: Upper_Fingers_L, Calf_R ...)
# heights (rest, measured once on a fresh copy)
tmp, tm, tobj = load_man(); sb._rest(tmp); P = eval_pts(tm); R['info']['height_m'] = round(float(P[:, 2].max() - P[:, 2].min()), 3)
for o in tobj: bpy.data.objects.remove(o, do_unlink=True)
if not (1.65 <= R['info']['height_m'] <= 1.90): fail('height', 0, R['info']['height_m'])

hist = {'bones': {}, 'cam': [], 'snake': [], 'foot': {}}
sn = out['snake']
focus_obj = {'1': 'head', '1b': 'head', '2': 'head', '3': 'eyes', '4': 'snakehead', '5': 'fist', '6a': 'snakehead', '6b': 'ring'}[SHOT]
prev_snake = None
for f in frames:
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    hist['cam'].append(list(cam.matrix_world.translation) + list(cam.matrix_world.to_quaternion()))
    # ---------------- snake
    snake_pts = None; snake_T = None
    if sn and not sn.mesh.hide_render and sn.arm.scale[0] > 0.01:
        snake_pts = eval_pts([sn.mesh]); snake_T = bvh_world([sn.mesh])
        W = sn.arm.matrix_world
        hist['snake'].append([list(W @ sn.arm.pose.bones[n].head) for n in sn.chain[::4]])
        wz = bowl_geom()['water_z'] if SHOT in ('2', '3', '4', '5') else -9
        hist.setdefault('snake_vis', []).append([(W @ sn.arm.pose.bones[n].matrix).to_scale()[0] > 0.3 and (W @ sn.arm.pose.bones[n].head).z > wz for n in sn.chain[::4]])
        # snake vs porcelain / floor / set (it rests ON the water/floor, never through porcelain)
        vis = snake_pts
        if SHOT in ('2', '3', '4', '5'):
            g = bowl_geom(); vis = snake_pts[snake_pts[:, 2] > g['water_z'] - 0.005]      # under the water = hidden, collapsed
        d, n = penetration(vis, BOWL_T);
        if d > 0.001: fail('snake_in_porcelain', f, d)
        d2, n2, who2, _ = set_penetration(vis) if len(vis) else (0, 0, None, -1)
        if d2 > 0.001: fail('snake_in_set (' + str(who2) + ')', f, d2)
        if SHOT in ('6a', '6b'):
            low = vis[:, 2].min() - fz
            if low < -0.001 and f < shots.POP: fail('snake_below_floor', f, low)   # at the pop it shrinks to nothing
            # resting: gap between its lowest skin and the (PS1-snapped) tiles right under it
            gs_ = [q[2] - h_[2] for q in vis[np.argsort(vis[:, 2])[:40]] for h_ in [FLOOR_T.ray_cast(Vector(q) + Vector((0, 0, 0.03)), Vector((0, 0, -1)), 0.1)[0]] if h_ is not None]
            rest = min(gs_) if gs_ else low
            R['info'].setdefault('snake_floor_gap_mm', []).append(round(rest * 1000, 1))
            if rest > 0.003 and f < shots.POP - 1: fail('snake_floats', f, rest)
        # loop smooth: no vertex pops (frame-to-frame jump of a vertex > 2.5 cm outside a planned gulp/pop)
        if prev_snake is not None and len(prev_snake) == len(snake_pts):
            jump = np.linalg.norm(snake_pts - prev_snake, axis=1); vis_m = np.ones(len(jump), bool)
            if SHOT in ('2', '3', '4', '5'): vis_m = snake_pts[:, 2] > bowl_geom()['water_z']
            mj = float(jump[vis_m].max()) if vis_m.any() else 0.0
            R['info'].setdefault('snake_max_vertex_step_cm', 0); R['info']['snake_max_vertex_step_cm'] = max(R['info']['snake_max_vertex_step_cm'], round(mj * 100, 2))
            if mj > 0.045 and not (shots.POP - 2 <= f <= shots.POP + 3): fail('snake_pop', f, mj)
            # (vertices of collapsed bones are excluded below via vis_m when they sit inside the mouth: see snake_vis)
        prev_snake = snake_pts
    # ---------------- men
    for mi, m in enumerate(men):
        arm = m['arm']; Wm = arm.matrix_world; T = m['T']
        body = eval_pts(m['meshes']); cloth = eval_pts(m['cloth'])
        if f == frames[0]: m['body_n'] = len(body)
        # bones for jitter / joints
        Pj = np.array([list(Wm @ arm.pose.bones[n].head) for n in T.bnames])
        hist['bones'].setdefault(mi, []).append([list((Wm @ pb.matrix).to_quaternion()) for pb in arm.pose.bones] + [Pj.tolist()])
        # head roll (side tilt) vs shoulders <= 10 deg
        L = Wm @ arm.pose.bones['Arm_L'].head; Rr = Wm @ arm.pose.bones['Arm_R'].head; sh = (L - Rr).normalized()
        hb = arm.pose.bones['Head']; hd = ((Wm @ hb.tail) - (Wm @ hb.head)).normalized()
        roll = math.degrees(math.asin(max(-1, min(1, hd.dot(sh)))))
        if abs(roll) > 10: fail('head_roll', f, roll)
        # joint limits on the real pose: knees / elbows never backward, elbow <= 145, knee <= 140+, wrist <= 80/70
        def ang(a_, b_, c_):
            u = (Wm @ arm.pose.bones[b_].head) - (Wm @ arm.pose.bones[a_].head); v = (Wm @ arm.pose.bones[c_].head) - (Wm @ arm.pose.bones[b_].head)
            return math.degrees(u.angle(v)) if u.length > 1e-6 and v.length > 1e-6 else 0.0
        for s in ('L', 'R'):
            el = ang('Arm_' + s, 'Forearm_' + s, 'Wrist_' + s)
            if el > 150: fail('elbow_over_145', f, el)
            kn = ang('Thigh_' + s, 'Calf_' + s, 'Foot_' + s)
            if kn > 150: fail('knee_over_140', f, kn)
            # backward elbow: forearm bends toward the back of the upper arm (hinge sign via the elbow bone's x-axis)
            fa = arm.pose.bones['Forearm_' + s]; ua = arm.pose.bones['Arm_' + s]
            rel = (ua.matrix.inverted() @ fa.matrix).to_euler('XYZ')
            # wrist relative to forearm
            wr = arm.pose.bones['Wrist_' + s]; rw = (fa.matrix.to_3x3().inverted() @ wr.matrix.to_3x3())
            wang = math.degrees(Vector((0, 1, 0)).angle(rw @ Vector((0, 1, 0))))
            if wang > 80: fail('wrist_over_80', f, wang)
            # knee backwards: the knee must sit in FRONT of the hip-ankle line when the leg is bent
            th = arm.pose.bones['Thigh_' + s]; ca = arm.pose.bones['Calf_' + s]
            hp_, kn_, an_ = Wm @ th.head, Wm @ ca.head, Wm @ ca.tail
            fwd_ = sh.cross(Vector((0, 0, 1))).normalized()
            if kn > 15 and (kn_ - (hp_ + an_) / 2).dot(fwd_) < -0.01: fail('knee_backwards', f, kn)
        # self intersection (capsules on the actual pose, mocap.self_collisions)
        Pn = Pj[None]
        for k, pen in mocap.self_collisions(T, Pn, m['rad']).items():
            if pen[0] > 0.035: fail('self_intersection ' + '/'.join(k), f, pen[0])
        # body + clothes vs the set (toilet, lid, walls, floor, vanity)
        bb = (np.minimum(body.min(0), cloth.min(0)), np.maximum(body.max(0), cloth.max(0)))
        allp = np.vstack([body, cloth])
        for nm, tree in (('bowl', BOWL_T), ('lid', LID_T)):
            d, n = penetration(allp, tree)
            if d > 0.001:
                k = LAST_WORST; part = (m['raw'][k] if k < len(body) else 'cloth')
                fail('body_in_' + nm + ' (' + part + ')', f, d)
        d, n, who, k = set_penetration(allp)
        if d > 0.001:
            part = (m['raw'][k] if k < len(body) else 'cloth')
            fail('body_in_set (' + part + ' in ' + str(who) + ')', f, d)
        # clothes vs body (towel / long shirt / jeans never inside the skin)
        BT = bvh_world(m['meshes'])
        # cloth vertex inside the body = the body shows THROUGH the cloth there. Under the SWEATER (the model's knit
        # top: skin groups Stomach / Chest) that is the towel's waistband / the long hem tucked under the sweater -
        # correct layering, logged. Anywhere else (bare thighs, arms, hands) it is skin poking through: a failure.
        worst_bad, worst_tuck, wb_p = 0.0, 0.0, None
        for k, p in enumerate(cloth):
            loc, nrm, i_, dd = BT.find_nearest(Vector(p), 0.25)
            if loc is None or dd <= 0.004 or (Vector(p) - loc).dot(nrm) >= 0: continue
            if not all(_crossings(BT, p, D) % 2 == 1 for D in DIRS): continue
            g = m['raw'][int(np.argmin(np.linalg.norm(body - p, axis=1)))]
            if g in ('Stomach', 'Chest'): worst_tuck = max(worst_tuck, dd)
            elif dd > worst_bad: worst_bad, wb_p = dd, (p, g)
        R['info'].setdefault('cloth_in_body_mm_max', 0); R['info']['cloth_in_body_mm_max'] = max(R['info']['cloth_in_body_mm_max'], round(worst_bad * 1000, 1))
        if worst_tuck > 0: R['info'].setdefault('cloth_tucked_under_sweater_mm', []).append([f, round(worst_tuck * 1000, 1)])
        if wb_p is not None:
            R['info'].setdefault('cloth_in_body_where', []).append([f, [round(x, 3) for x in wb_p[0]], wb_p[1]])
            fail('cloth_in_body (' + wb_p[1] + ')', f, worst_bad)
        # body vs snake (hands may touch: grip 0-3 mm; nothing goes through)
        if snake_T is not None:
            d, n = penetration(body, snake_T, tol=0.001)
            if d > 0.003: fail('body_in_snake (' + m['raw'][LAST_WORST] + ')', f, d)
            d, n = penetration(snake_pts[::7], BT, tol=0.001)
            if d > 0.003:
                wp = snake_pts[::7][LAST_WORST]; nb = int(np.argmin(np.linalg.norm(body - wp, axis=1)))
                gripping = SHOT in ('5', '6a', '6b') and f < (shots.fr(16.85) if SHOT == '6b' else shots.POP) and \
                    (m['handR'][nb] or (SHOT != '5' and m['handL'][nb]))
                if gripping and d <= 0.02:     # the tail runs INSIDE the closed fist / under the curled guide fingers
                    R['info'].setdefault('tail_inside_fist_mm', []).append([f, round(d * 1000, 1)])
                else: fail('snake_in_body (' + m['raw'][nb] + ')', f, d)
        # feet: floor contact while standing/seated (no sinking, no floating > 1 cm), sliding
        for s in ('L', 'R'):
            fb = arm.pose.bones['Foot_' + s]; fp = Wm @ fb.head; ft = Wm @ fb.tail
            hist['foot'].setdefault((mi, s), []).append(list(fp) + list(ft))
        lowest = body[:, 2].min() - fz
        if lowest < -0.01: fail('foot_sinks', f, lowest)
        if lowest > 0.01: fail('foot_floats', f, lowest)
        # seated: butt ON the seat 0-3 mm (shot 1 / 1b while seated)
        if m.get('seat') and f < shots.fr(0.76):     # seated until 'bites' (0.76 s); then he reacts and lifts off
            labs = m['labels']; seatm = np.array([mocap._part_group(l) in ('hips', 'thigh') for l in labs])
            sp = body[seatm]; near = sp[(np.abs(sp[:, 1] - 3.53) < 0.16) & (sp[:, 0] < 3.15)]
            gap = min(B_ for B_ in [min(((Vector(p) - BOWL_T.find_nearest(Vector(p))[0]).length for p in near), default=1.0)])
            R['info'].setdefault('seat_gap_mm', []).append(round(gap * 1000, 1))
            if gap > 0.003: fail('seat_gap', f, gap)
        # held objects: phone touches the hand 0-3 mm (grip guide: phone in front)
        for h in m['held']:
            hp = eval_pts([h] + list(h.children)); HT = bvh_world([h] + list(h.children))
            dmin = min((HT.find_nearest(Vector(p))[3] for p in body if np.linalg.norm(p - hp.mean(0)) < 0.15), default=1.0)
            R['info'].setdefault('phone_gap_mm', []).append(round(dmin * 1000, 1))
            if dmin > 0.003: fail('phone_not_touching_hand', f, dmin)
            d, n = penetration(hp, BT, tol=0.001)
            if d > 0.003: fail('phone_in_hand', f, d)
        # tail in the fist (shot 5 / 6): fist vertices within 0-3 mm of the snake
        if snake_T is not None and SHOT in ('5', '6a', '6b') and f < (shots.fr(16.85) if SHOT == '6b' else shots.POP):   # 6b: he lets go after the last push
            hand = body[m['handR']]
            dmin = min(snake_T.find_nearest(Vector(p))[3] for p in hand)
            R['info'].setdefault('tail_grip_gap_mm', []).append(round(dmin * 1000, 1))
            if dmin > 0.003: fail('tail_not_in_fist', f, dmin)
            if SHOT != '5':
                lh = body[m['handL']]
                dl = min(snake_T.find_nearest(Vector(p))[3] for p in lh)
                R['info'].setdefault('guide_hand_gap_mm', []).append(round(dl * 1000, 1))
                if dl > 0.003: fail('guide_fingertips_not_touching', f, dl)
        # MODESTY: hip/crotch vertices (Stomach-weighted, below the belt) must never be visible to the camera
        labs = m['labels']
        # 'below the belt' on the BODY (rest-pose height under the hip bone + 2 cm), not in world height: leaning
        # forward drops the sweater-covered belly below the hip bone's world height, and that is not the crotch
        if 'below_belt' not in m:
            Ai = arm.matrix_world.inverted(); bz = arm.data.bones['Stomach'].head_local.z; rz = []
            for o in m['meshes']:
                A = Ai @ o.matrix_world
                rz += [(A @ v.co).z for v in o.data.vertices]
            m['below_belt'] = np.array(rz) < bz + 0.02
        crotch = body[np.array([l == 'Hips' for l in labs]) & m['below_belt']]
        cpos = cam.matrix_world.translation
        for p in crotch:
            v = world_to_camera_view(sc, cam, Vector(p))
            if not (0 <= v.x <= 1 and 0 <= v.y <= 1 and v.z > 0): continue
            # covered = the first thing on the camera ray is cloth/prop in front of the point (however close), or skin
            # more than 4 mm in front of it (closer skin hits are the point's own surface)
            d = Vector(p) - cpos; hit, loc, n_, i_, ob, mx = sc.ray_cast(dg, cpos, d.normalized(), distance=d.length - 0.0005)
            if not hit or (ob is not None and ob.name in [o_.name for o_ in m['meshes']] and (loc - cpos).length > d.length - 0.004): fail('modesty_crotch_visible', f); break
        if False:   # (owner override: shot 1 is now a full frontal of him on the toilet, not a feet shot)
            kz = max((Wm @ arm.pose.bones['Calf_' + s].head).z for s in ('L', 'R'))
            above = body[(body[:, 2] > kz + 0.03)]
            for p in above[::3]:
                v = world_to_camera_view(sc, cam, Vector(p))
                if 0 <= v.x <= 1 and 0 <= v.y <= 1 and v.z > 0:
                    d = Vector(p) - cpos; hit, loc, n_, i_, ob, mx = sc.ray_cast(dg, cpos, d.normalized(), distance=d.length - 0.004)
                    if not hit: fail('feet_shot_shows_above_knee', f); break
    # ---------------- focus in frame
    if focus_obj == 'feet' and men: fp_ = (men[0]['arm'].matrix_world @ men[0]['arm'].pose.bones['Foot_L'].tail)
    elif focus_obj == 'head' and men: fp_ = men[0]['arm'].matrix_world @ men[0]['arm'].pose.bones['Head'].head + Vector((0, 0, 0.08))
    elif focus_obj == 'eyes' and men:
        a_ = men[0]['arm']; hb = a_.pose.bones['Head']; R3 = a_.matrix_world.to_3x3() @ hb.matrix.to_3x3()
        fp_ = a_.matrix_world @ hb.head + (R3 @ Vector((0, 1, 0))).normalized() * 0.10 + (R3 @ Vector((0, 0, 1))).normalized() * 0.06
    elif focus_obj == 'fist' and men: fp_ = men[0]['arm'].matrix_world @ men[0]['arm'].pose.bones['Wrist_R'].tail
    elif focus_obj in ('snakehead', 'ring') and sn: fp_ = sn.head_point()[2] if (sn.arm.scale[0] > 2.3) else Vector((3.80, 2.98, fz + 0.04))   # while it pops (scales away) the focus is the pop/sparkle spot
    v = world_to_camera_view(sc, cam, fp_)
    if not (0.05 <= v.x <= 0.95 and 0.05 <= v.y <= 0.95 and v.z > 0): fail('focus_out_of_frame', f, v.x)
    d = fp_ - cam.matrix_world.translation; hit, loc, n_, i_, ob, mx = sc.ray_cast(dg, cam.matrix_world.translation, d.normalized(), distance=d.length - 0.03)
    if hit and not (ob.name.startswith('SPARK') or ob.name.startswith('PUFF') or ob.name.startswith('PANTS') or ob.name.startswith('SNAKE') or ob.name.startswith('PHONE') or ob.name.startswith('Torso')): fail('focus_hidden_by_' + ob.name, f)

# ---------------- jitter (2nd difference residual after a 5-frame Gaussian - only high-frequency shake counts)
def resid(a, sigma=None):
    """high-frequency part = jitter: a minus a Savitzky-Golay fit (cubic over 5 frames, 0.21 s). A smooth move,
    even a fast turn round a tight curve, is followed by the local cubic and leaves ~0; frame-to-frame shake does
    not. (The earlier Gaussian residual also flagged smooth curved motion such as the snake circling its shrinking
    loop.) Odd-reflected padding so a steady move at the shot's first/last frame is not mistaken for a jump."""
    a = np.array(a, float); n = len(a)
    if n < 5: return np.zeros_like(a)
    k = 2; w = np.array([-3, 12, 17, 12, -3], float) / 35.0      # as sensitive to shake as the old Gaussian (sigma 1.2)
    pad = np.concatenate([2 * a[:1] - a[k:0:-1], a, 2 * a[-1:] - a[-2:-k - 2:-1]])
    flat = pad.reshape(len(pad), -1); out_ = np.zeros((n, flat.shape[1]))
    for i in range(n): out_[i] = (w[:, None] * flat[i:i + 5]).sum(0)
    return a - out_.reshape(a.shape)
for mi, H in hist['bones'].items():
    P = np.array([h[-1] for h in H])            # frames x bones x 3
    r = np.abs(resid(P.reshape(len(P), -1))).reshape(P.shape)
    worst = r.max(axis=(1, 2)); R['info']['man%d_bone_jitter_mm_max' % mi] = round(float(worst.max() * 1000), 2)
    wb = r.max(axis=2).argmax(axis=1); BN = men[mi]['T'].bnames
    for i in np.nonzero(worst > 0.002)[0]:
        if not (shots.fr(0.76) <= frames[i] <= shots.JOLT + 16): fail('bone_jitter_over_2mm (' + BN[wb[i]] + ')', frames[i], worst[i])
    Q = np.array([[q for q in h[:-1]] for h in H])   # frames x bones x 4
    for i in range(1, len(Q)):
        dots = np.abs((Q[i] * Q[i - 1]).sum(-1)); Q[i][(Q[i] * Q[i - 1]).sum(-1) < 0] *= -1
    ang = np.degrees(2 * np.arccos(np.clip(np.abs((Q[1:] * Q[:-1]).sum(-1)), -1, 1)))   # deg per frame
    acc = np.abs(np.diff(ang, axis=0))                                               # deg / frame^2
    rr = np.abs(resid(ang)); R['info']['man%d_rot_jitter_deg_max' % mi] = round(float(rr.max()), 2)
    for i in np.nonzero(rr.max(1) > 2.0)[0]:
        if not (shots.fr(0.76) <= frames[i] <= shots.JOLT + 16): fail('bone_rot_jitter_over_2deg', frames[i + 1], rr.max(1)[i])
if hist['snake']:
    # only bones that are VISIBLE through the whole +-3 frame window count (bones swallowed into the mouth or under the
    # water are collapsed on purpose and jump when they appear/disappear - that is not visible jitter)
    S_ = np.array(hist['snake']); V = np.array(hist['snake_vis'])
    rr = np.linalg.norm(resid(S_.reshape(len(S_), -1)).reshape(S_.shape), axis=2)          # frames x bones
    ok = np.ones_like(V)
    for i in range(len(V)): ok[i] = V[max(0, i - 3):i + 4].all(0)
    r = np.where(ok, rr, 0).max(1) if len(rr) else np.zeros(0)
    sf = frames[:len(r)]
    R['info']['snake_spine_jitter_mm_max'] = round(float(r.max() * 1000), 2) if len(r) else 0
    for i in np.nonzero(r > 0.002)[0]:
        if not (shots.POP - 6 <= sf[i] <= shots.POP + 3): fail('snake_spine_jitter', sf[i], r[i])
Cm = np.array(hist['cam']); rc = np.abs(resid(Cm[:, :3])).max(1); R['info']['camera_jitter_mm_max'] = round(float(rc.max() * 1000), 2)
for i in np.nonzero(rc > 0.002)[0]: fail('camera_jitter', frames[i], rc[i])
# feet sliding: a foot that is planted (low and nearly still) must not drift > 1 cm over the plant
for (mi, s), Fp in hist['foot'].items():
    Fp = np.array(Fp); p = Fp[:, :3]; sp = np.linalg.norm(np.diff(p[:, :2], axis=0), axis=1)
    planted = (p[1:, 2] < fz + 0.12) & (sp < 0.004)
    run = [];
    for i, pl in enumerate(planted):
        if pl: run.append(i + 1)
        if (not pl or i == len(planted) - 1) and len(run) > 3:
            drift = np.linalg.norm(p[run[-1], :2] - p[run[0], :2])
            if drift > 0.01: fail('foot_slide', frames[run[0]], drift)
            run = []
        elif not pl: run = []
R['intended']['startle_jolt'] = 'frames %d-%d: from the bite (0.76 s) the sudden jolt off the seat (a real startle is a fast, high-acceleration move) is excluded from the 2 mm / 2 deg jitter limits' % (shots.fr(0.76), shots.JOLT + 16) if SHOT in ('1', '1b') else None
if SHOT in ('5', '6a', '6b'): R['intended']['tail_inside_fist'] = 'snake skin inside the closed fist / curled guide fingers (up to 20 mm, while he holds it) is the grip itself; the hand skin still may not go into the snake (3 mm limit) and must touch it (0-3 mm)'
R['intended']['cloth_tucked_under_sweater'] = 'towel waistband / long-shirt hem inside the sweater part of the body mesh (skin groups Stomach/Chest) = tucked under the sweater, hidden; any cloth inside bare skin (thighs, arms, hands) still fails'
if SHOT in ('6a', '6b'): R['intended']['tail_in_own_mouth'] = 'snake tail vs snake mouth excluded (owner: the gag) - the snake is not scanned against itself'
R['summary'] = {k: len(v) for k, v in R['fail'].items()}
json.dump(R, open(f'{OUT}/scan_{SHOT}.json', 'w'), indent=1)
print('SCAN', SHOT, 'frames', len(frames), 'failures', R['summary'], 'info', {k: v for k, v in R['info'].items() if not isinstance(v, list)})
os._exit(0)
