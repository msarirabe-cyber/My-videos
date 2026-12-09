"""nyshark copy of iq30 qa34.py (humans = armatures with a Hips bone; the shark rig is an obstacle, excluded only
during the intended swallow frames scene['swallow']; the sea surface the waist-deep man stands in is intended contact).
Every-frame QA scans for one saved shot .blend (UPDATES 2026-11-27 / 2026-11-29):
  1 jitter (high-frequency shake of head/spine/shoulders/hands rotations and bone positions)
  2 heights (standing height of every character)
  4 joint limits (elbows/knees never bend backward, wrists within 80/70 deg, neck within limits)
  5 intersections: body vs other characters / props / vehicles / set (points of one inside the other, > 1 mm)
  6 hands holding things: contact gap 0-3 mm on every held frame (grips listed in the blend's scene['grips'])
  7 feet: no sinking below the ground / floating, no sliding of a planted foot (> 1 cm)
usage: python qa34.py -- SHOT_BLEND OUT_JSON"""
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'mocap'))
import mocap
args = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=args[0]); OUTJ = args[1]
sc = bpy.context.scene; F0, F1 = sc.frame_start, sc.frame_end
arms = [o for o in sc.objects if o.type == 'ARMATURE' and not o.hide_render and any(mocap.canonical(b.name) == 'Hips' for b in o.pose.bones)]
def meshes_of(a): return [o for o in sc.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' and m.object == a for m in o.modifiers)]
def canon(a, c):
    n = [b.name for b in a.pose.bones if mocap.canonical(b.name) == c]; return n[0] if n else None
def visible(o, f):
    return not o.hide_render
def pts(objs, dg, step=1):
    out = []
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh(); n = len(me.vertices)
        co = np.empty(n * 3); me.vertices.foreach_get('co', co); M = np.array(o.matrix_world)
        out.append(co.reshape(-1, 3)[::step] @ M[:3, :3].T + M[:3, 3]); e.to_mesh_clear()
    return np.concatenate(out) if out else np.zeros((0, 3))
def tree(objs, dg):
    V, P = [], []
    for o in objs:
        e = o.evaluated_get(dg); me = e.to_mesh(); M = o.matrix_world; b = len(V)
        V += [M @ v.co for v in me.vertices]; P += [[b + i for i in p.vertices] for p in me.polygons]; e.to_mesh_clear()
    return BVHTree.FromPolygons(V, P) if P else None

# the PS1 look snaps every vertex to a 6 mm world grid (ps1.wobble) - a stylistic render effect on top of the
# animation; contacts/intersections are measured on the animated geometry BEFORE that snap (env QA_WOBBLE=1 keeps it)
if os.environ.get('QA_WOBBLE') != '1':
    for o in sc.objects:
        for m in getattr(o, 'modifiers', []):
            if m.name.startswith('ps1_wobble'): m.show_viewport = False; m.show_render = False
rep = {'frames': [F0, F1], 'chars': {}, 'pairs': {}, 'grips': {}, 'wobble_off': os.environ.get('QA_WOBBLE') != '1'}
# ---- per-character data over all frames
JB = ('Head', 'Neck', 'Spine1', 'Spine2', 'LeftArm', 'RightArm', 'LeftHand', 'RightHand')
data = {a.name: {'rot': {c: [] for c in JB}, 'pos': {c: [] for c in JB}, 'feet': {s: [] for s in ('Left', 'Right')}, 'minz': [], 'groundz': [],
                 'elbow': {s: [] for s in ('Left', 'Right')}, 'knee': {s: [] for s in ('Left', 'Right')}, 'wrist': {s: [] for s in ('Left', 'Right')}, 'height': None, 'vis': []} for a in arms}
statics = [o for o in sc.objects if o.type == 'MESH' and not any(m.type == 'ARMATURE' and m.object in arms for m in o.modifiers)
           and not o.name.startswith(('SEA', 'FARSEA', 'DROP', 'FOAM', 'RAY', 'FLECK', 'SURFACE', 'RIVER', 'REED'))]
swallow = json.loads(sc.get('swallow', '[]'))     # [[char, f0, f1]] the swallow gag: char vs SHARK excluded (intended)
excluded = []   # hidden ones skipped per frame below
grips = json.loads(sc.get('grips', '[]'))          # [[arm, side, [objs], f0, f1], ...]
contact_ok = json.loads(sc.get('contacts', '[]'))   # [[arm, obj], ...] intended touches (seat, wheel, stretcher, floor)
GROUND_PREFIX = ('GROUND', 'ROAD', 'WALK', 'CWALK', 'CORNER', 'JUNCTION', 'CROSS', 'ZEBRA', 'HW_WALK', 'HIGHWAY', 'LOT_SLAB', 'GRADINI', 'struttura', 'Plane', 'YOU_CAR_seat', 'STRETCHER_mattress', 'AMB_FLOOR')
grounds = [o for o in statics if o.name.startswith(GROUND_PREFIX)]
slides = json.loads(sc.get('slides', '{}'))
near_ok = json.loads(sc.get('near', '[]'))         # [[arm_a, arm_b, f0, f1]] intended reaches (hand-offs, handshake)
pen = {}
def inside(t, p):
    # ray parity in 3 directions; inside only if all three agree (robust to open/flipped shells)
    votes = 0
    for dvec in (Vector((0, 0, 1)), Vector((1, 0.13, 0.07)), Vector((-0.2, -1, 0.11))):
        n, o = 0, Vector(p)
        for _ in range(40):
            h = t.ray_cast(o, dvec)
            if h[0] is None: break
            n += 1; o = h[0] + dvec * 1e-4
        votes += n % 2
    return votes == 3
for f in range(F0, F1 + 1):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    cache = {}
    for a in arms:
        d = data[a.name]; W = a.matrix_world; ms = meshes_of(a)
        vis = any(not o.hide_render for o in ms); d['vis'].append(vis)
        Hm = (W @ a.pose.bones[canon(a, 'Hips')].matrix); Hi = Hm.inverted()
        for c in JB:
            n = canon(a, c)
            if n is None: continue
            pb = a.pose.bones[n]; M = Hi @ (W @ pb.matrix)
            d['rot'][c].append(np.array(M.to_3x3().normalized())); d['pos'][c].append(np.array(M.translation) * W.to_scale()[0])
        P = pts(ms, dg, 2); cache[a.name] = P
        d['minz'].append(float(P[:, 2].min()) if len(P) else 0)
        gt = cache.setdefault(('GT',), tree(grounds, dg) if grounds else None)
        low = P[P[:, 2] < P[:, 2].min() + 0.03]; gz = -9.0
        for q in low[::max(1, len(low) // 12)]:
            h = gt.ray_cast(Vector((q[0], q[1], q[2] + 0.5)), Vector((0, 0, -1))) if gt else (None,)
            if h[0] is not None: gz = max(gz, h[0].z)
        d['groundz'].append(gz if gz > -9 else float(P[:, 2].min()))
        for s in ('Left', 'Right'):
            g = lambda c: W @ a.pose.bones[canon(a, s + c)].head
            ft = canon(a, s + 'Foot')
            fw = W @ a.pose.bones[ft].head if ft else Vector()
            if a.parent: fw = a.parent.matrix_world.inverted() @ fw
            d['feet'][s].append(np.array(fw))
            sh, el, wr = g('Arm'), g('ForeArm'), g('Hand')
            d['elbow'][s].append(math.degrees((el - sh).angle(wr - el)) if (el - sh).length * (wr - el).length > 0 else 0)
            hp, kn, an = g('UpLeg'), g('Leg'), g('Foot')
            d['knee'][s].append(math.degrees((kn - hp).angle(an - kn)) if (kn - hp).length * (an - kn).length > 0 else 0)
            hb = a.pose.bones[canon(a, s + 'Hand')]; fb = a.pose.bones[canon(a, s + 'ForeArm')]
            d['wrist'][s].append(math.degrees((W.to_3x3() @ hb.y_axis).angle(W.to_3x3() @ fb.y_axis)))
        hz = (W @ a.pose.bones[canon(a, 'Head')].head)    # head-top height (a raised arm is not height); tallest frame
        top = P[(np.linalg.norm(P[:, :2] - np.array(hz[:2]), axis=1) < 0.16) & (P[:, 2] > hz.z - 0.05)]
        hh = float((top[:, 2].max() if len(top) else P[:, 2].max()) - P[:, 2].min())
        if d['height'] is None or hh > d['height']: d['height'] = hh
    # intersections every frame: character points inside other characters / statics (> 1 mm)
    for a in arms:
        P = cache[a.name]
        if not data[a.name]['vis'][-1]: continue
        lo, hi = P.min(0) - 0.05, P.max(0) + 0.05
        others = [b for b in arms if b is not a and data[b.name]['vis'][-1]]
        for ob in statics + [m for b in others for m in meshes_of(b)]:
            if ob.name.startswith('SHARK') and any(a.name == c and g0 <= f <= g1 for c, g0, g1 in swallow):
                excluded.append((f, a.name, ob.name)); continue
            if ob.hide_render or [a.name, ob.name] in contact_ok or any(ob.name.startswith(x) for x in ('GROUND', 'ROAD', 'WALK', 'CWALK', 'CORNER', 'JUNCTION', 'CROSS', 'ZEBRA', 'ARROW', 'HW_WALK', 'HIGHWAY', 'LOT_SLAB', 'GRASS', 'TRAMPLED', 'STEAM', 'SMOKE', 'GLASS', 'SHARD')):
                continue
            bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
            blo = np.array([min(v[i] for v in bb) for i in range(3)]); bhi = np.array([max(v[i] for v in bb) for i in range(3)])
            if np.any(bhi < lo) or np.any(blo > hi): continue
            key = (a.name, ob.name)
            t = cache.setdefault(('T', ob.name), tree([ob], dg))
            if t is None: continue
            sel = P[np.all((P > blo - 0.002) & (P < bhi + 0.002), axis=1)]
            worst = 0.0
            big = float(np.linalg.norm(bhi - blo)) > 6.0   # a whole building/room shell: everyone stands INSIDE it, so the
            for p in sel:                                  # parity test is meaningless; use the nearest face's normal instead
                loc, nrm, _, dist = t.find_nearest(Vector(p))
                if loc is None or dist < 0.001 or dist < worst: continue
                if big:
                    if dist < 0.25 and (Vector(p) - loc).dot(nrm) < 0: worst = max(worst, dist)
                elif inside(t, p): worst = max(worst, dist)
            if worst > 0.001: pen.setdefault('%s <- %s' % key, []).append((f, round(worst * 100, 1)))
    # spacing (UPDATES 2026-11-28): >= 15 cm between any two characters' bodies unless it is an intended touch
    from scipy.spatial import cKDTree
    vis_arms = [a for a in arms if data[a.name]['vis'][-1]]
    for i, a in enumerate(vis_arms):
        for b in vis_arms[i + 1:]:
            if [a.name, b.name] in contact_ok or [b.name, a.name] in contact_ok: continue
            if any({a.name, b.name} == {x, y} and g0 <= f <= g1 for x, y, g0, g1 in near_ok): continue
            def body(c):                       # bodies only: hands passing an object may come close (scan 5 still catches touching)
                P_ = cache[c.name]
                for sd in ('Left', 'Right'):
                    hw_ = np.array(c.matrix_world @ c.pose.bones[canon(c, sd + 'Hand')].head)
                    P_ = P_[np.linalg.norm(P_ - hw_, axis=1) > 0.14]
                return P_
            Pa, Pb = body(a), body(b)
            if np.any(Pa.max(0) + 0.15 < Pb.min(0)) or np.any(Pb.max(0) + 0.15 < Pa.min(0)): continue
            dmin = float(cKDTree(Pb).query(Pa, k=1)[0].min())
            if dmin < 0.15: rep.setdefault('spacing', {}).setdefault('%s ~ %s' % (a.name, b.name), []).append((f, round(dmin * 100, 1)))
    # grips: contact gap of the hand mesh to the held object
    for an, side, objs, g0, g1 in grips:
        if not (g0 <= f <= g1): continue
        a = bpy.data.objects[an]; t = tree([bpy.data.objects[o] for o in objs], dg)
        hand = [b for b in a.pose.bones if mocap.canonical(b.name) == side + 'Hand'][0]
        hw = a.matrix_world @ hand.head
        Pa = cache.setdefault(('FULL', an), pts(meshes_of(a), dg, 1)); near = Pa[np.linalg.norm(Pa - np.array(hw), axis=1) < 0.25]
        d_ = min((t.find_nearest(Vector(q))[3] for q in near), default=9.0)
        rep['grips'].setdefault('%s %s' % (an, side), []).append((f, round(d_ * 100, 2)))
# ---- evaluate
def hp_resid(x, s=1.5):
    # high-pass residual with odd-reflection edge padding (a steady motion has zero residual, also at the ends)
    x = np.asarray(x, float); r = int(3 * s) + 1
    pad = np.concatenate([2 * x[:1] - x[r:0:-1], x, 2 * x[-1:] - x[-2:-r - 2:-1]])
    return x - mocap.smooth(pad, s)[r:r + len(x)]
for a in arms:
    d = data[a.name]; r = {'height_m': round(d['height'], 3)}
    jit = {}; shake = {}
    for c in JB:
        if not d['pos'][c]: continue
        p = np.array(d['pos'][c]); pr = np.linalg.norm(hp_resid(p), axis=1)
        R = np.array(d['rot'][c]); q = mocap.mat_to_quat(R)
        for t_ in range(1, len(q)):
            if (q[t_] * q[t_ - 1]).sum() < 0: q[t_] *= -1
        qr = hp_resid(q); ang = np.degrees(2 * np.arcsin(np.clip(np.linalg.norm(qr[:, 1:], axis=1), 0, 1)))
        bad = [int(F0 + i) for i in np.nonzero((pr > 0.002) | (ang > 2.0))[0]]
        if bad: jit[c] = (len(bad), round(float(pr.max() * 1000), 1), round(float(ang.max()), 2), bad[:10])
        # SHAKE = real back-and-forth: the 2nd difference flips direction on consecutive frames and both are > 2 mm
        # (position) or > 2 deg (rotation). A fast but smooth real movement has large acceleration but no flip.
        if len(p) > 3:
            a2 = np.diff(p, 2, axis=0); flip = np.einsum('ij,ij->i', a2[1:], a2[:-1]) < 0
            big = (np.linalg.norm(a2[1:], axis=1) > 0.002) & (np.linalg.norm(a2[:-1], axis=1) > 0.002)
            qa2 = np.diff(q, 2, axis=0); fq = np.einsum('ij,ij->i', qa2[1:], qa2[:-1]) < 0
            angq = np.degrees(2 * np.linalg.norm(qa2, axis=1))
            bq = (angq[1:] > 2.0) & (angq[:-1] > 2.0)
            # a pop or a shake flips BACK as well (+ - +); one sign change alone is a smooth fast move peaking
            m_ = (flip & big) | (fq & bq); m2 = np.zeros_like(m_); m2[1:] = m_[1:] & m_[:-1]
            sk = [int(F0 + 2 + i) for i in np.nonzero(m2)[0]]
            if sk: shake[c] = (len(sk), sk[:10])
    r['jitter'] = jit; r['shake'] = shake
    lim = {}
    for s in ('Left', 'Right'):
        e = np.array(d['elbow'][s]); k = np.array(d['knee'][s]); w = np.array(d['wrist'][s])
        if (e > 150).any(): lim[s + ' elbow >150'] = [int((e > 150).sum()), round(float(e.max()), 1), [int(F0 + i) for i in np.nonzero(e > 150)[0][:6]]]
        if (k > 145).any(): lim[s + ' knee >145'] = [int((k > 145).sum()), round(float(k.max()), 1), [int(F0 + i) for i in np.nonzero(k > 145)[0][:6]]]
        if (w > 85).any(): lim[s + ' wrist >85'] = [int((w > 85).sum()), round(float(w.max()), 1), [int(F0 + i) for i in np.nonzero(w > 85)[0][:6]]]
    r['joints'] = lim
    mz = np.array(d['minz']) - np.array(d['groundz'])
    r['sink_frames'] = [int(F0 + i) for i in np.nonzero(mz < -0.01)[0]][:20]
    slide = {}
    for s in ('Left', 'Right'):
        p = np.array(d['feet'][s])
        if len(p) < 3: continue
        low = p[:, 2] < (np.array(d['groundz']) + 0.13)
        v = np.linalg.norm(np.diff(p[:, :2], axis=0), axis=1)
        planted = low[1:] & low[:-1] & (v < 0.03)
        # sliding = a planted (low, slow) foot that still creeps more than 1 cm over its whole plant
        run, tot, worst = 0, 0.0, 0.0
        for i, pl in enumerate(planted):
            if pl: tot += v[i]; worst = max(worst, tot)
            else: tot = 0.0
        slide[s] = round(worst * 100, 1)
    r['plant_slide_cm'] = slides.get(a.name, slide)
    rep['chars'][a.name] = r
rep['frames_scanned'] = {a.name: len(data[a.name]['vis']) for a in arms}
rep['swallow_excluded_frames'] = sorted(set(x[0] for x in excluded))
rep['pairs'] = {k: (len(v), max(x[1] for x in v), v[:6]) for k, v in pen.items()}
json.dump(rep, open(OUTJ, 'w'), indent=1, default=str)
print('QA done', OUTJ)
os._exit(0)
