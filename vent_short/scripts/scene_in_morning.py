# executed inside scene_in.py (same namespace): the store in the morning, frames 523-786 (17.4-26.2 s)
M0, M1 = 523, 786
sun = W.morning(0.9)
for x_, y_, r_ in W.STORE['fixtures']:
    l_ = light('AREA', (x_, y_, CZ - 0.08), 70, (1.0, 0.97, 0.92), size=0.6, name='fluo_l'); l_.rotation_euler = (math.pi, 0, 0)
# fire truck parked outside, seen through the windows
ftruck, _ = W.fire_truck((-1.0, -9.4, 0.19), rot_z=0)
# --- workers walk in along the west side aisle and stop under the jam when they hear him (19.2 s)
WX = -4.1
wm_root, wm_arm, _ = roles.worker_m('worker_m'); wf_root, wf_arm, _ = roles.worker_f('worker_f')
def walk_stop(arm, at, start_t, walk_s, face_deg, look_from):
    seq = mocap.Sequence(FPS)
    seq.add('walk', 0.4, 0.4 + walk_s)
    seq.add('surprised', 4.35, 5.0, blend=0.3, turn=face_deg)
    seq.add('idle_still', 2.0, 9.0, blend=0.4)
    anim.lift_to(arm, FZ)
    res = mocap.apply(arm, seq, start_frame=fr(start_t), at=at, heading=0, floor_z=FZ)
    anim.look_up(res, look_from, M1 + 10, -30)
    return res
res_wm = walk_stop(wm_arm, (WX, 3.4), 17.35, 1.55, 70, fr(19.45))
res_wf = walk_stop(wf_arm, (WX + 0.1, 4.2), 17.45, 1.4, 60, fr(19.55))
anim.add_joint_limits(wm_arm, res_wm); anim.add_joint_limits(wf_arm, res_wf)
for nm, a_, r_ in (('wm', wm_arm, res_wm), ('wf', wf_arm, res_wf)):
    print('check', nm, {k: str(v)[:140] for k, v in mocap.check(a_, r_, every=8, verbose=False).items()})
# --- ceiling: the tile under his belly thumps; tiles above the ladder are taken out before the cut
tiles = {(round(t.location.x, 1), round(t.location.y, 1)): t for t in W.STORE['ceiling_tiles']}
thump = tiles[(-3.6, 1.2)]
z0_ = thump.location.z
for k, (t_, dz) in enumerate(((19.35, 0), (19.45, 0.025), (19.55, 0), (19.75, 0.03), (19.85, 0), (20.1, 0.02), (20.2, 0))):
    thump.location.z = z0_ + dz; thump.keyframe_insert('location', index=2, frame=fr(t_))
CUT_T = 20.6; SWF = fr(CUT_T)          # soft dissolve (time jump): workers -> firefighters at work
OPEN_TILES = [tiles[key] for key in ((-4.2, 1.8), (-3.6, 1.8), (-4.2, 2.4), (-3.6, 2.4))]
vis(OPEN_TILES, [(M0, SWF - 1)])
# --- firefighter 1 on a step ladder cuts the duct bottom with the saw (20.6-21.8 s)
PLAT = 0.56
lad = P.step_ladder('step_ladder', PLAT); lad.location = (-4.1, 2.2, FZ); lad.rotation_euler.z = 0
f1_root, f1_arm, _ = roles.firefighter('ff1', 0)
seq1 = mocap.Sequence(FPS); seq1.add('push_high', 3.0, 8.0)
anim.lift_to(f1_arm, FZ + PLAT)
res_f1 = mocap.apply(f1_arm, seq1, start_frame=fr(20.25), at=(-4.1, 2.2), heading=0, floor_z=FZ + PLAT)
anim.add_joint_limits(f1_arm, res_f1)
rh = bone_pos(f1_arm, 'RightHand', fr(21.0)); lh = bone_pos(f1_arm, 'LeftHand', fr(21.0))
saw = P.cutoff_saw('saw')
# saw held in both hands, disc up against the duct bottom
mid = (rh + lh) / 2
saw.rotation_euler = (0, math.radians(-90), math.radians(90))
bpy.context.view_layer.update()
saw.location = mid + Vector((0.0, -0.02, 0.1))
from chars import attach, bone as _bone
attach(saw, f1_arm, _bone(f1_arm, 'RightHand').name)
CONTACT = Vector((mid.x, mid.y - 0.1, ZB))
print('hands mid', tuple(round(v, 2) for v in mid), 'contact', tuple(round(v, 2) for v in CONTACT))
spk = P.sparks('sparks', CONTACT, fr(20.75), fr(21.75), direction=(0.6, -0.8, -0.5))
# --- firefighter 2 leads the dusty idiot out by the arm (two-person CMU capture), the officer waves hello
f2_root, f2_arm, _ = roles.firefighter('ff2', 1)
g_root, g_arm, _ = roles.idiot('idiotG', dusty=True, pack=False)
T_PULL = 21.35
atF2 = (-1.9, -1.45); hF2 = 185.0
atG, hG = anim.pair_at('pull_by_elbow', 'pulled_by_elbow', 0.3, atF2, hF2, 0.0215)
print('pair', atF2, hF2, '->', atG, hG)
seqF2 = mocap.Sequence(FPS); seqF2.add('pull_by_elbow', 0.3, 3.4); seqF2.add('idle_still', 2.0, 8.0, blend=0.4)
seqG = mocap.Sequence(FPS); seqG.add('pulled_by_elbow', 0.3, 3.4); seqG.add('two_hand_work', 3.0, 6.5, blend=0.45)
anim.lift_to(f2_arm, FZ); anim.lift_to(g_arm, FZ)
res_f2 = mocap.apply(f2_arm, seqF2, start_frame=fr(T_PULL), at=atF2, heading=hF2, floor_z=FZ)
atG, hG = anim.pair_at('pull_by_elbow', 'pulled_by_elbow', 0.3, atF2, hF2, res_f2.info['scale'])
print('pair scale', res_f2.info['scale'], '->', atG, hG)
res_g = mocap.apply(g_arm, seqG, start_frame=fr(T_PULL), at=atG, heading=hG, floor_z=FZ)
# the firefighter's hand holds the idiot's arm just above the elbow (arm IK on top of the capture)
Tf, Tg = res_f2.T, res_g.T
Pf = mocap.target_fk(Tf, res_f2.M, res_f2.hips); Pg = mocap.target_fk(Tg, res_g.M, res_g.hips)
n_ = min(len(Pf), len(Pg))
best = None
for sf in ('Left', 'Right'):
    for sg in ('Left', 'Right'):
        dd = np.linalg.norm(Pf[:n_, Tf.map[sf + 'Hand']] - Pg[:n_, Tg.map[sg + 'ForeArm']], axis=1)
        sc = np.median(dd[int(0.9 * FPS):int(3.0 * FPS)])
        if best is None or sc < best[0]: best = (sc, sf, sg)
_, SF, SG = best
el = Pg[:n_, Tg.map[SG + 'ForeArm']]; sh_ = Pg[:n_, Tg.map[SG + 'Arm']]
grip = el + (sh_ - el) * 0.25                                     # just above the elbow
toward = Pf[:n_, Tf.map['Hips']] - grip; toward[:, 2] = 0
toward /= np.maximum(1e-6, np.linalg.norm(toward, axis=1, keepdims=True))
grip = grip + toward * 0.06                                       # on the sleeve surface, not inside the arm
wr = Pf[:n_, Tf.map[SF + 'Hand']]
t_idx = np.arange(n_) / FPS
w = np.clip(np.minimum((t_idx - 0.7) / 0.35, (3.15 - t_idx) / 0.35), 0, 1); w = w * w * (3 - 2 * w)
tgt = np.vstack([wr + (grip - wr) * w[:, None], Pf[n_:, Tf.map[SF + 'Hand']]]) if len(Pf) > n_ else wr + (grip - wr) * w[:, None]
res_f2.M = mocap.arm_ik(Tf, res_f2.M, res_f2.hips, SF, tgt)
mocap.write_action(Tf, res_f2.M, res_f2.hips, res_f2.frames[0], res_f2.action.name)
print('grip', SF, '->', SG)
anim.add_joint_limits(f2_arm, res_f2); anim.add_joint_limits(g_arm, res_g)
for t_ in (21.5, 22.2, 23.0, 23.8):
    a_ = bone_pos(f2_arm, 'RightHand', fr(t_)); b_ = bone_pos(f2_arm, 'LeftHand', fr(t_))
    ge = [bone_pos(g_arm, k, fr(t_)) for k in ('LeftForeArm', 'RightForeArm')]
    print('pairdist', t_, round((bone_pos(f2_arm, 'Hips', fr(t_)) - bone_pos(g_arm, 'Hips', fr(t_))).length, 2), 'hand-elbow', round(min((h - e).length for h in (a_, b_) for e in ge), 2))
print('check G', {k: str(v)[:160] for k, v in mocap.check(g_arm, res_g, every=8, verbose=False).items()})
op_root, op_arm, _ = roles.police('officer')
seqO = mocap.Sequence(FPS); seqO.add('idle_still', 1.0, 2.6); seqO.add('wave_hello', 0.2, 2.5, blend=0.35); seqO.add('idle_still', 3.0, 7.0, blend=0.4)
anim.lift_to(op_arm, FZ)
gpos = bone_pos(g_arm, 'Hips', fr(23.0))
o_at = (gpos.x + 1.7, gpos.y - 0.45)
o_head = math.degrees(math.atan2(gpos.x - o_at[0], -(gpos.y - o_at[1])))
res_o = mocap.apply(op_arm, seqO, start_frame=fr(21.8), at=o_at, heading=o_head, floor_z=FZ)
anim.add_joint_limits(op_arm, res_o)
# --- handcuffs click on at 25.1 s (rings on each wrist, short chain)
cuffs_parts = []
wl = bone_pos(g_arm, 'LeftHand', fr(25.3)); wr = bone_pos(g_arm, 'RightHand', fr(25.3))
steel = mat('cuff_steel', (0.78, 0.78, 0.77), 0.2, 1.0)
for side, wpos, bn in (('L', wl, 'LeftHand'), ('R', wr, 'RightHand')):
    fa = bone_pos(g_arm, 'LeftForeArm' if side == 'L' else 'RightForeArm', fr(25.3))
    ring = P.cyl(f'cuff_{side}', 0.042, 0.022, 32, steel)
    hole = P.cyl(f'cuff_{side}_h', 0.032, 0.05, 32); hole.hide_render = hole.hide_viewport = True
    bo = ring.modifiers.new('h', 'BOOLEAN'); bo.object = hole; bo.operation = 'DIFFERENCE'
    d = (wpos - fa).normalized()
    ring.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); hole.parent = ring
    hd_ = bone_pos(g_arm, bn, fr(25.3), tail=True); dh = (hd_ - wpos).normalized()
    ring.rotation_euler = dh.to_track_quat('Z', 'Y').to_euler()
    ring.location = wpos + dh * 0.035
    attach(ring, g_arm, _bone(g_arm, bn).name); cuffs_parts.append(ring)
chain = P.cyl('cuff_chain', 0.004, (wl - wr).length * 0.8, 8, steel)
chain.location = (wl + wr) / 2; chain.rotation_euler = (wl - wr).to_track_quat('Z', 'Y').to_euler()
attach(chain, g_arm, _bone(g_arm, 'LeftHand').name); cuffs_parts.append(chain)
CUFF_F = fr(25.05)
vis(cuffs_parts, [(CUFF_F, M1)])
# --- who is visible when
vis(char_objs(wm_root), [(M0, SWF - 1)]); vis(char_objs(wf_root), [(M0, SWF - 1)])
FF_OBJS = char_objs(f1_root) + [lad] + list(lad.children) + char_objs(saw)
vis(FF_OBJS, [(SWF, M1)])
BEFORE = char_objs(wm_root) + char_objs(wf_root) + OPEN_TILES
vis(char_objs(f2_root), [(fr(T_PULL), M1)]); vis(char_objs(g_root), [(fr(T_PULL), M1)])
vis(char_objs(op_root), [(fr(21.8), M1)])
# --- camera: shots 9-12 (SHOTLIST.md)
cam = camera('Cam', 30); scn.camera = cam
def wpos_(arm, t, key='Spine1'): return bone_pos(arm, key, fr(t))
w1 = wpos_(wm_arm, 18.4); w2 = wpos_(wm_arm, 19.3)
gh = bone_pos(g_arm, 'Spine1', fr(22.6)); oh = bone_pos(op_arm, 'Head', fr(23.6))
wl2 = (bone_pos(g_arm, 'LeftHand', fr(25.6)) + bone_pos(g_arm, 'RightHand', fr(25.6))) / 2
gfw = (wl2 - bone_pos(g_arm, 'Hips', fr(25.6))); gfw.z = 0; gfw.normalize()
f2p = bone_pos(f2_arm, 'Hips', fr(22.6)); away = gh - f2p; away.z = 0; away.normalize()       # side of G away from firefighter 2
perp = Vector((-away.y, away.x, 0))
f2q = bone_pos(f2_arm, 'Hips', fr(25.6)); away2 = wl2 - f2q; away2.z = 0; away2.normalize()
mac = (gfw + away2 * 0.7); mac.z = 0; mac.normalize()
gsd = Vector((-gfw.y, gfw.x, 0))
opos = bone_pos(op_arm, 'Hips', fr(25.0))
if gsd.dot(opos - wl2) < 0: gsd = -gsd
keys = [
    # 9  FOCUS: the workers walking in, then the ceiling tile that thumps. Slow push toward them, gentle tilt up
    (17.4, Vector((WX + 0.05, -1.5, 1.5)), w1 + Vector((0, 0, 0.1)), 30, 0),
    (19.25, Vector((WX + 0.05, -0.95, 1.5)), w2 + Vector((0, 0, 0.15)), 30, 0, 'lin'),
    (19.95, Vector((WX - 0.1, -0.55, 1.45)), Vector((-3.65, 1.2, CZ)), 26, 0, 'soft'),
    (20.55, Vector((WX - 0.1, -0.4, 1.5)), Vector((-3.65, 1.2, CZ)), 26, 0, 'lin'),
    # 10 FOCUS: the saw cutting the duct, then him being pulled out by the arm. Slow push-in, glide down
    (21.2, CONTACT + Vector((0.25, -2.6, -0.85)), CONTACT + Vector((0, 0, -0.3)), 30, 0, 'soft'),
    (21.75, CONTACT + Vector((0.2, -2.25, -0.8)), CONTACT + Vector((0, 0, -0.28)), 30, 0, 'lin'),
    (22.5, Vector((-4.1, -1.3, 1.75)), bone_pos(g_arm, 'Spine1', fr(22.5)) + Vector((0, 0, 0.1)), 30, 0, 'soft'),
    (23.1, Vector((-4.05, -1.6, 1.72)), bone_pos(g_arm, 'Spine1', fr(23.1)) + Vector((0, 0, 0.1)), 30, 0, 'lin'),
    # 11 FOCUS: the officer waving hello. Slow slide from the dusty idiot to the officer (routed clear of firefighter 2)
    (23.65, Vector((-1.6, -3.4, 1.65)), oh + Vector((0, 0, -0.25)), 34, 0, 'inout'),
    (24.4, Vector((-1.45, -3.2, 1.65)), oh + Vector((0, 0, -0.25)), 34, 0, 'lin'),
    # 12 FOCUS: the handcuffs on his wrists. Glide round to his front, slow push-in (macro)
    (24.62, Vector((-2.3, -3.8, 1.8)), oh + Vector((-0.8, 0, -0.4)), 36, 0, 'soft'),
    (24.9, Vector((-3.6, -2.6, 1.85)), wl2, 40, 0, 'inout'),
    (25.2, wl2 + Vector((-0.35, -0.5, 0.18)), wl2, 45, 0, 'out'),
    (26.25, wl2 + Vector((-0.28, -0.4, 0.14)), wl2, 45, 0, 'lin'),
]
# keep the camera out of everybody (0.6 m bubble around each visible person) and under the drop ceiling
HIPS = []
for res_, a_, b_ in ((res_wm, M0, SWF - 1), (res_wf, M0, SWF - 1), (res_f1, SWF, M1), (res_f2, fr(T_PULL), M1), (res_g, fr(T_PULL), M1), (res_o, fr(21.8), M1)):
    PP = mocap.target_fk(res_.T, res_.M, res_.hips)
    HIPS.append((res_.frames[0], PP[:, res_.T.map['Hips']], PP[:, res_.T.map['Head']], a_, b_))
def avoid(f, L):
    L = L.copy()
    for k in range(3):
        for f0_, hp_, hd_, a_, b_ in HIPS:
            if not (a_ <= f <= b_): continue
            i = min(max(f - f0_, 0), len(hp_) - 1)
            c = Vector(hp_[i]); top = hd_[i][2] + 0.3
            if L.z > top: continue
            d = Vector((L.x - c.x, L.y - c.y, 0))
            R = 0.62
            if d.length < R:
                d = d.normalized() if d.length > 1e-4 else Vector((0, -1, 0))
                L.x, L.y = c.x + d.x * R, c.y + d.y * R
    L.z = min(L.z, CZ - 0.12)
    return L
bake(cam, keys, M0, M1, FPS, avoid=avoid)
json.dump({'morning': {'cut_t': CUT_T, 'swap_f': SWF, 'cuff_f': CUFF_F, 'thump': [19.45, 19.75, 20.1],
           'walk_wm': {s: [int(x) + fr(17.35) for x in np.nonzero(np.diff(np.r_[0, res_wm.info['contacts'][s].astype(int)]) == 1)[0]] for s in ('Left', 'Right')},
           'walk_wf': {s: [int(x) + fr(17.45) for x in np.nonzero(np.diff(np.r_[0, res_wf.info['contacts'][s].astype(int)]) == 1)[0]] for s in ('Left', 'Right')},
           'walk_g': {s: [int(x) + fr(T_PULL) for x in np.nonzero(np.diff(np.r_[0, res_g.info['contacts'][s].astype(int)]) == 1)[0]] for s in ('Left', 'Right')},
           'walk_f2': {s: [int(x) + fr(T_PULL) for x in np.nonzero(np.diff(np.r_[0, res_f2.info['contacts'][s].astype(int)]) == 1)[0]] for s in ('Left', 'Right')}}},
          open(REPO + '/vent_short/build/morning_events.json', 'w'))
if '--debugpos' in args:
    for t_ in (21.4, 22.0, 22.6, 23.2, 23.8, 24.4, 25.0, 25.6, 26.2):
        g_ = bone_pos(g_arm, 'Hips', fr(t_)); f2_ = bone_pos(f2_arm, 'Hips', fr(t_)); o_ = bone_pos(op_arm, 'Hips', fr(t_))
        lh_ = bone_pos(g_arm, 'LeftHand', fr(t_)); rh_ = bone_pos(g_arm, 'RightHand', fr(t_))
        print('pos', t_, 'G', tuple(round(v, 2) for v in g_), 'F2', tuple(round(v, 2) for v in f2_), 'O', tuple(round(v, 2) for v in o_), 'hands', tuple(round(v, 2) for v in lh_), tuple(round(v, 2) for v in rh_), 'd', round((lh_ - rh_).length, 2))
    for t_ in (20.4, 20.8, 21.2, 21.6):
        print('ff1', t_, 'hips', tuple(round(v, 2) for v in bone_pos(f1_arm, 'Hips', fr(t_))), 'head', tuple(round(v, 2) for v in bone_pos(f1_arm, 'Head', fr(t_))), 'RH', tuple(round(v, 2) for v in bone_pos(f1_arm, 'RightHand', fr(t_))), 'LH', tuple(round(v, 2) for v in bone_pos(f1_arm, 'LeftHand', fr(t_))))
    import sys as _s; _s.exit(0)
