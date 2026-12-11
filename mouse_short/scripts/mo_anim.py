"""Mouse short - whole scene, animation, camera, render.  24 fps, voice starts at frame 1.
usage:  python mo_anim.py -- FIRST LAST OUTDIR [W H TAA]          render frames (skips existing files)
        STILLS=1 python mo_anim.py -- 0 0 OUTDIR                    checkpoint stills
        SCAN=out.json python mo_anim.py -- FIRST LAST x             every-frame scan
Words (mouse_words.json): mouse 0.84 | sleep 1.32-1.7 | don't .. throw up 2.04-3.28 | It won't come out 3.62-4.42 |
Rather, go straight to the ER 4.86-6.56 | doctor 7.08 | slide a camera tube 7.54-8.5 | down your throat 8.5-9.22 |
pull it right out 9.46-10.4 | You can then keep it as a pet 10.8-11.92"""
import bpy, sys, os, math, json
sys.path[:0] = ['/home/user/My-videos/mocap', '/home/user/My-videos/assets/characters/cc_cast', '/home/user/My-videos/mouse_short/scripts']
import numpy as np
import mocap, load_cc, mo_set as S
from mathutils import Vector, Matrix, Quaternion

a = sys.argv[sys.argv.index('--') + 1:]
F0, F1, OUT = int(a[0]), int(a[1]), a[2]
W, H, TAA = (int(a[3]), int(a[4]), int(a[5])) if len(a) > 5 else (540, 960, 16)
FPS = 24
END = 318                                   # 13.2 s (voice ends 12.2 s)
def fr(t): return int(round(t * FPS)) + 1
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.render.resolution_x, sc.render.resolution_y = W, H
sc.eevee.taa_render_samples = TAA; sc.render.fps = FPS; sc.render.use_motion_blur = False
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.eevee.use_shadows = True
sc.frame_start, sc.frame_end = 1, END
cam = S.link(bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))); sc.camera = cam; cam.data.clip_start = 0.01
ctl = S.link(bpy.data.objects.new('CTL', None))            # holds the animated 'xray' (0..1) and 'dark' (0..1) values
ctl['xray'] = 0.0; ctl['dark'] = 0.0

T_SWAP = fr(4.55)                                          # sofa -> ER while the screen is the dark X-ray
C1, C2 = fr(2.0), fr(4.5)                                  # dips through black (post): sofa X-ray -> bathroom, bathroom X-ray -> ER X-ray
def key_prop(o, p, pairs):
    for t, v in pairs:
        o[p] = v; o.keyframe_insert(f'["{p}"]', frame=fr(t) if isinstance(t, float) else t)

# ------------------------------------------------------------------ world + sets
w = bpy.data.worlds.new('night'); w.use_nodes = True; sc.world = w
bg = w.node_tree.nodes['Background']; bg.inputs[0].default_value = (0.010, 0.016, 0.040, 1); bg.inputs[1].default_value = 1.0
living, apt, apt_objs = S.living_room()

# ------------------------------------------------------------------ Jake (lying)
chars = S.coll('chars')
root, arm, ms = load_cc.load(f'{S.ROOT}/assets/characters/cc_cast/jake/source/Jake.fbx', 1.78, (0, -3, 0))
for o in [arm] + ms:
    for uc in list(o.users_collection): uc.objects.unlink(o)
    chars.objects.link(o)
for o in arm.children_recursive:
    if o.name not in chars.objects:
        for uc in list(o.users_collection): uc.objects.unlink(o)
        chars.objects.link(o)
# shirtless (owner): the shirt is removed; the CC body is complete underneath
for o in ms:
    if 'Shirt' in o.name: o.hide_render = True; o.hide_viewport = True
ms = [o for o in ms if 'Shirt' not in o.name]
seq = mocap.Sequence(fps=FPS); seq.add('lay_down', start=12.3, end=13.3, speed=0.075)   # lying still (last second of CMU 111_12, slowed to ~13 s)
res = mocap.apply(arm, seq, start_frame=1, at=(0, -3), heading=0, plant_feet=False, fix_arm_collisions=False)
for fc in arm.animation_data.action.fcurves:          # smooth the slowed clip (no steps, no jitter)
    kp = fc.keyframe_points
    if len(kp) < 12: continue
    v = np.array([k.co[1] for k in kp]); K = np.ones(15) / 15
    sm = np.convolve(np.pad(v, 7, mode='edge'), K, mode='valid')
    for k, x in zip(kp, sm): k.co[1] = x; k.handle_left[1] = x; k.handle_right[1] = x
    fc.update()
sc.frame_set(1)
def bpos(name, f=None):
    if f is not None: sc.frame_set(f)
    return arm.matrix_world @ arm.pose.bones[name].head
# turn him so his head points to -X (the sofa armrest) and lay him on the seat
hd, pv = bpos('CC_Base_Head'), bpos('CC_Base_Hip')
yaw = math.atan2(-(hd - pv).y, -(hd - pv).x)            # rotate (hd-pv) onto -X
rig_root = arm
while rig_root.parent: rig_root = rig_root.parent
piv = Matrix.Translation(pv)
rig_root.matrix_world = piv @ Matrix.Rotation(-yaw, 4, 'Z') @ piv.inverted() @ rig_root.matrix_world
bpy.context.view_layer.update()
lo, hi = S.bounds(ms); pv = bpos('CC_Base_Hip')
BODY_X, BODY_Y = -0.28, 1.04                                  # hips over the middle of the sofa seat
rig_root.location += Vector((BODY_X - pv.x, BODY_Y - pv.y, S.SEAT_Z + 0.004 - lo.z))
bpy.context.view_layer.update()
sc.frame_set(1)
HEAD = bpos('CC_Base_Head')
dg = bpy.context.evaluated_depsgraph_get()
def mesh_center(o):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); c = sum((oe.matrix_world @ v.co for v in me.vertices), Vector()) / len(me.vertices); oe.to_mesh_clear(); return c
teeth = next(o for o in ms if 'Teeth' in o.name)
MOUTH_IN = mesh_center(teeth)
L = (bpos('CC_Base_L_Upperarm') - bpos('CC_Base_R_Upperarm')).normalized()
DN = (bpos('CC_Base_Hip') - bpos('CC_Base_NeckTwist01')).normalized()
FRONT = DN.cross(L).normalized()                             # out of his chest (up, he lies on his back)
MOUTH = MOUTH_IN + FRONT * 0.045                             # between the lips
NECK = bpos('CC_Base_NeckTwist01'); SP2 = bpos('CC_Base_Spine02'); SP1 = bpos('CC_Base_Spine01')
from mathutils.bvhtree import BVHTree
def _bvh(objs):
    V, Fc = [], []
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); n = len(V)
        V += [oe.matrix_world @ v.co for v in me.vertices]; Fc += [[n + i for i in pl.vertices] for pl in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(V, Fc)
JB = _bvh([o for o in ms if 'Body' in o.name or 'Shirt' in o.name or 'Pants' in o.name])
def surf(p):      # front (top) surface of his body above p
    h = JB.ray_cast(p + FRONT * 0.6, -FRONT); return h[0] if h[0] else p
def depth(p, frac):   # point inside the body, frac of the way from the front surface to the back surface
    f = JB.ray_cast(p + FRONT * 0.6, -FRONT)[0]; b = JB.ray_cast(p - FRONT * 0.6, FRONT)[0]
    if f is None or b is None: return p
    return f + (b - f) * frac
print('FRONT', FRONT, 'HEAD', HEAD, 'MOUTH', MOUTH)
# blanket over him from the upper chest to past his feet (sofa scene only)
sofa_objs = [o for o in apt_objs if o.type == 'MESH' and not o.hide_render and o.name in ('Material2', 'Material3.010')]
BLK = S.blanket(living, [o for o in ms if 'Body' in o.name or 'Pants' in o.name or 'shoes' in o.name] + sofa_objs,
                SP2.x + 0.03, BODY_X + 1.05, 0.66, 1.30)
dg = bpy.context.evaluated_depsgraph_get()
JBB = _bvh([o for o in ms if 'Body' in o.name] + [BLK])
def surfb(p):     # top surface (body or blanket) above p
    h = JBB.ray_cast(p + FRONT * 0.6, -FRONT); return h[0] if h[0] else p

# ------------------------------------------------------------------ organs (X-ray only)
org = S.coll('organs')
eso_m = S.organ_mat('esophagus', (0.85, 0.35, 0.38), a=0.45); sto_m = S.organ_mat('stomach', (0.9, 0.42, 0.42), a=0.22)
THROAT = depth(MOUTH_IN + DN * 0.07, 0.45)
E_PTS = [MOUTH_IN, THROAT, depth(NECK + DN * 0.03, 0.5), depth(SP2, 0.5), depth(SP1 - DN * 0.06 + L * 0.03, 0.4)]
CARDIA = E_PTS[-1]
eso = S.tube_curve('esophagus', E_PTS, [0.016, 0.017, 0.017, 0.018, 0.02], org, eso_m)
sto = S.stomach(org, (CARDIA, DN, -L, FRONT), sto_m)
STO_C = CARDIA + DN * 0.09 + L * 0.045
# stomach heaves at "throw up" (pivot at the cardia) - scale pulses, then settles
piv_e = S.link(bpy.data.objects.new('sto_pivot', None), org); piv_e.location = CARDIA
bpy.context.view_layer.update(); sto.parent = piv_e; sto.matrix_parent_inverse = piv_e.matrix_world.inverted()

for o in (eso, sto):           # organs only exist in the X-ray
    o.hide_render = True; o.keyframe_insert('hide_render', frame=1)
    for f0_, f1_ in ((fr(1.15), C1), (C2, fr(4.75)), (fr(8.3), fr(10.45))):
        o.hide_render = False; o.keyframe_insert('hide_render', frame=f0_)
        o.hide_render = True; o.keyframe_insert('hide_render', frame=f1_)

# ------------------------------------------------------------------ ER set, placed so the mattress top is the sofa seat under Jake
er, room, bed, bedm, (blo, bhi, btop) = S.er_room()
bc = (blo + bhi) / 2
# bed long axis = X; his hips go 0.18 m toward the foot from the middle
bed.location += Vector((BODY_X + 0.20 - bc.x, BODY_Y - bc.y, S.SEAT_Z - btop))
bpy.context.view_layer.update()
blo, bhi = S.bounds([bedm]); ER_FLOOR = blo.z
# room around the bed; its floor (Main_4m_0) level with the bed's wheels
klo, khi = S.bounds([o for o in room.children_recursive if o.type == 'MESH' and 'Main_5m' in o.name])
flo, fhi = S.bounds([o for o in room.children_recursive if o.type == 'MESH' and 'Main_4m_0' in o.name])
room.location += Vector((BODY_X + 0.4 - (klo.x + khi.x) / 2, BODY_Y + 0.1 - (klo.y + khi.y) / 2, ER_FLOOR - fhi.z))
bpy.context.view_layer.update()
print('ER floor', ER_FLOOR, 'bed', blo, bhi, 'top', btop)
# the doctor stands on the floor at the head end of his bed, 30 cm from its side, facing his face
DOC_AT = Vector((HEAD.x + 0.12, blo.y - 0.32, ER_FLOOR))
def wbb(o):
    ws = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return Vector([min(w[i] for w in ws) for i in range(3)]), Vector([max(w[i] for w in ws) for i in range(3)])
for o in room.children_recursive:               # small furniture where she stands is moved out (hidden)
    if o.type != 'MESH' or o.hide_render: continue
    lo_, hi_ = wbb(o)
    if (hi_ - lo_).length < 2.6 and lo_.x < DOC_AT.x + 0.5 and hi_.x > DOC_AT.x - 0.5 and lo_.y < DOC_AT.y + 0.5 and hi_.y > DOC_AT.y - 0.5 and lo_.z < ER_FLOOR + 1.7:
        o.hide_render = True; print('hid furniture', o.name)

# ------------------------------------------------------------------ doctor: a second, re-dressed copy of Jake (owner's choice after MJ's
# rig failed the human-look review): teal scrubs (shirt + trousers), white shoes, dark hair
droot, darm, dms = load_cc.load(f'{S.ROOT}/assets/characters/cc_cast/jake/source/Jake.fbx', 1.80, tuple(DOC_AT))
for o in [darm] + list(darm.children_recursive):
    for uc in list(o.users_collection): uc.objects.unlink(o)
    er.objects.link(o)
SCRUB = (0.07, 0.36, 0.40)
for o in dms:
    for s_ in o.material_slots:
        m = s_.material
        if not m or not m.use_nodes: continue
        if m.users > 1:
            m = m.copy(); s_.material = m
        b_ = next((x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None)
        if not b_: continue
        bc = b_.inputs['Base Color']
        if any(k in o.name for k in ('Shirt', 'Pants', 'shoes')):
            col = SCRUB if 'shoes' not in o.name else (0.85, 0.86, 0.88)
            src = bc.links[0].from_socket if (bc.links and 'Shirt' in o.name) else None
            if bc.links and src is None: m.node_tree.links.remove(bc.links[0])
            if src is not None:        # keep the shirt texture's folds, change its colour
                bw = m.node_tree.nodes.new('ShaderNodeRGBToBW'); m.node_tree.links.new(src, bw.inputs[0])
                mx = m.node_tree.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
                m.node_tree.links.new(bw.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (*[c * 1.15 for c in col], 1)
                m.node_tree.links.new(mx.outputs[2], bc)
            else: bc.default_value = (*col, 1)
        elif 'Hair' in o.name and bc.links:
            src = bc.links[0].from_socket
            mx = m.node_tree.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1
            m.node_tree.links.new(src, mx.inputs[6]); mx.inputs[7].default_value = (0.22, 0.16, 0.12, 1)
            m.node_tree.links.new(mx.outputs[2], bc)
# body: calm standing idle the whole time (CMU 113_21), feet planted on the floor
dseq = mocap.Sequence(fps=FPS)
IDLE = os.environ.get('IDLE', 'idle_still')
dseq.add(IDLE, start=0.0, end=8.0)
dseq.add(IDLE, start=1.0, end=7.0, blend=0.5)
dres = mocap.apply(darm, dseq, start_frame=1, at=(DOC_AT.x, DOC_AT.y), heading=190, floor_z=ER_FLOOR)
# arms: two-bone IK from the idle so both hands hold the tube (R hand 10-15 cm off the bed edge toward his mouth,
# L hand behind it on the tube), feeding it in, then pulling it back out; blended in/out over 0.6 s
def _desc0(T, ib):
    d = {ib}
    for i in T.order:
        if T.parent[i] in d: d.add(i)
    return d
T_, M_, H_ = dres.T, dres.M.copy(), dres.hips.copy()
NF = len(M_)
# the 'standing still' clips shuffle the feet: legs + hip position are held at the first pose (feet planted);
# the upper body keeps the clip's calm idle (breathing, small sway)
H_[:] = H_[0]; M_[:, T_.map['Hips']] = M_[0, T_.map['Hips']]
if 'CC_Base_Pelvis' in T_.bnames:                 # the legs hang off CC_Base_Pelvis, which the clip also turns
    ip_ = T_.bnames.index('CC_Base_Pelvis'); M_[:, ip_] = M_[0, ip_]
for side in ('Left', 'Right'):
    for i in _desc0(T_, T_.map[side + 'UpLeg']): M_[:, i] = M_[0, i]
dres.hips = H_
if os.environ.get('DBG'):
    Pq = mocap.target_fk(T_, M_, H_)
    for side in ('Left', 'Right'):
        ia_ = T_.map[side + 'Foot']; print('IKDBG', side, np.round(Pq[[0, 113, 128], ia_], 4).tolist(), 'hips', np.round(H_[[0, 113, 128]], 3).tolist(), 'len', len(H_), 'frames', dres.frames)
EDGE = blo.y + 0.10
R0 = Vector((HEAD.x + 0.04, EDGE + 0.10, S.SEAT_Z + 0.46))
dirm = (MOUTH - R0).normalized()
def sstep(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def rgrip(f):
    t = (f - 1) / FPS
    feed = sstep((t - 7.6) / 1.7) * 0.08
    pull = sstep((t - 9.5) / 0.9)
    return R0 + dirm * feed * (1 - pull) - dirm * 0.12 * pull + Vector((0, 0, 0.05)) * pull
def lgrip(f): return rgrip(f) + Vector((0.07, -0.17, -0.03))
def wgt(f):
    t = (f - 1) / FPS; return sstep((t - 6.2) / 0.8) * (1 - sstep((t - 10.6) / 0.8))
j_ = lambda n: T_.j(n)
def palm(P, side):
    h, i1, p1 = P[:, j_(side + 'Hand')], P[:, j_(side + 'HandIndex1')], P[:, j_(side + 'HandPinky1')]
    d = (i1 + p1) / 2 - h; d /= np.linalg.norm(d, axis=1, keepdims=True)
    n = (1 if side == 'Left' else -1) * np.cross(i1 - h, p1 - h); n /= np.linalg.norm(n, axis=1, keepdims=True)
    return d * 0.065 + n * 0.022, n
for side, gfun in (('Right', rgrip), ('Left', lgrip)):
    P = mocap.target_fk(T_, M_, H_)
    off, _ = palm(P, side)
    wr = P[:, j_(side + 'Hand')]
    tgt = np.array([np.array(gfun(dres.frames[0] + i)) for i in range(NF)]) - off
    w = np.array([wgt(dres.frames[0] + i) for i in range(NF)])[:, None]
    M_ = mocap.arm_ik(T_, M_, H_, side, wr * (1 - w) + tgt * w, P)
# fingers wrap the tube (2-joint fingers: ~65/70 deg, thumb opposed)
def _desc(T, ib):
    d = {ib}
    for i in T.order:
        if T.parent[i] in d: d.add(i)
    return d
for side in ('Right', 'Left'):
    sgn = 1 if side == 'Left' else -1
    h = j_(side + 'Hand'); i1 = j_(side + 'HandIndex1'); p1 = j_(side + 'HandPinky1')
    if None in (h, i1, p1): print('no finger bones'); break
    for k, (ang, tang) in enumerate(((65, 20), (70, 35), (50, 30)), start=1):
        P = mocap.target_fk(T_, M_, H_)
        n = sgn * np.cross(P[:, i1] - P[:, h], P[:, p1] - P[:, h]); n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
        for fg in ('Index', 'Middle', 'Ring', 'Pinky', 'Thumb'):
            b1 = j_(f'{side}Hand{fg}{k}'); c1 = j_(f'{side}Hand{fg}{k + 1}')
            if b1 is None or c1 is None: continue
            ax_ = np.cross(n, P[:, c1] - P[:, b1])
            R = mocap.rot_axis(ax_, np.radians(tang if fg == 'Thumb' else ang))
            for i in _desc(T_, b1): M_[:, i] = R @ M_[:, i]
dres.M = M_
mocap.write_action(T_, M_, H_, dres.frames[0], dres.action.name)
if os.environ.get('DBG'):
    Pq = mocap.target_fk(T_, M_, H_); print('IKDBG2', np.round(Pq[[0, 113, 128], T_.map['LeftFoot']], 4).tolist(), 'T.W', np.round(np.array(T_.W), 3).tolist())
for fc in ([] if os.environ.get('NOSM') else darm.animation_data.action.fcurves):           # 7-frame smoothing (steady hands, no jerks)
    kp = fc.keyframe_points
    if len(kp) < 10: continue
    v = np.array([k.co[1] for k in kp]); K = np.array([1, 6, 15, 20, 15, 6, 1], float); K /= K.sum()
    sm = np.convolve(np.pad(v, 3, mode='edge'), K, mode='valid')
    for k, x in zip(kp, sm): k.co[1] = x; k.handle_left[1] = x; k.handle_right[1] = x
    fc.update()
# posture: head, neck and spine upright - no sideways lean, head nod limited to +/-8 deg (UPDATES 2026-11-27 A1)
def upright_cc(rig, names=('CC_Base_Waist', 'CC_Base_Spine01', 'CC_Base_Spine02', 'CC_Base_NeckTwist01', 'CC_Base_NeckTwist02', 'CC_Base_Head'), nod=8.0):
    bones = rig.data.bones
    up = (bones['CC_Base_Head'].head_local - bones['CC_Base_Hip'].head_local).normalized()
    lat = (bones['CC_Base_L_Upperarm'].head_local - bones['CC_Base_R_Upperarm'].head_local).normalized()
    fwd = up.cross(lat).normalized()
    act = rig.animation_data.action
    for nm in names:
        if nm not in bones: continue
        R = bones[nm].matrix_local.to_3x3()
        f_l = R.transposed() @ fwd; l_l = R.transposed() @ lat
        dp = f'pose.bones["{nm}"].rotation_quaternion'
        fc = [act.fcurves.find(dp, index=i) for i in range(4)]
        if any(x is None for x in fc): continue
        for k in range(len(fc[0].keyframe_points)):
            q = Quaternion([x.keyframe_points[k].co[1] for x in fc])
            ax, ang = q.to_axis_angle(); rv = ax * ang
            rv = rv - f_l * rv.dot(f_l)                                    # no sideways lean
            c = rv.dot(l_l); lim = math.radians(nod)
            rv = rv - l_l * (c - max(-lim, min(lim, c)))                   # nod clamped
            q2 = Quaternion(rv.normalized(), rv.length) if rv.length > 1e-8 else Quaternion()
            for i, x in enumerate(fc): x.keyframe_points[k].co[1] = q2[i]; x.keyframe_points[k].handle_left[1] = q2[i]; x.keyframe_points[k].handle_right[1] = q2[i]
        for x in fc: x.update()
if not os.environ.get('NOUP'): upright_cc(darm)
def dpos(name, f): sc.frame_set(f); return darm.matrix_world @ darm.pose.bones[name].head
def axis_toward(rig, bone, fwd):
    M2 = (rig.matrix_world @ rig.pose.bones[bone].matrix).to_3x3().normalized()
    ax = {'TRACK_X': M2.col[0], 'TRACK_NEGATIVE_X': -M2.col[0], 'TRACK_Y': M2.col[1], 'TRACK_NEGATIVE_Y': -M2.col[1], 'TRACK_Z': M2.col[2], 'TRACK_NEGATIVE_Z': -M2.col[2]}
    return max(ax, key=lambda k: ax[k].dot(fwd))
def eye_limit(rig, e, deg=25):
    c = rig.pose.bones[e].constraints.new('LIMIT_ROTATION'); c.owner_space = 'LOCAL'
    for a_ in 'xyz':
        setattr(c, f'use_limit_{a_}', True); setattr(c, f'min_{a_}', math.radians(-deg)); setattr(c, f'max_{a_}', math.radians(deg))
# she looks at his mouth with her eyes (head stays upright, no extra head track)
mt = S.link(bpy.data.objects.new('mouth_tgt', None), er); mt.location = MOUTH
sc.frame_set(fr(7.5))
DFWD = (MOUTH - dpos('CC_Base_Head', fr(7.5))).normalized()
for e in ('CC_Base_L_Eye', 'CC_Base_R_Eye'):
    c = darm.pose.bones[e].constraints.new('DAMPED_TRACK'); c.target = mt; c.track_axis = axis_toward(darm, e, DFWD); c.influence = 0.6
    eye_limit(darm, e)
# head turns (yaw only, locked to the head's up axis) toward his face
hb_ = darm.pose.bones['CC_Base_Head']
Mh_ = (darm.matrix_world @ hb_.matrix).to_3x3().normalized()
upk = max(('LOCK_X', 0), ('LOCK_Y', 1), ('LOCK_Z', 2), key=lambda k: abs(Mh_.col[k[1]].dot(Vector((0, 0, 1)))))
lt_ = hb_.constraints.new('LOCKED_TRACK'); lt_.target = mt; lt_.lock_axis = upk[0]
DH_ = DFWD.copy(); DH_.z = 0; DH_.normalize()
sc.frame_set(1); bpy.context.view_layer.update()
FWD0 = (darm.matrix_world @ darm.pose.bones['CC_Base_Head'].tail - darm.matrix_world @ darm.pose.bones['CC_Base_Head'].head)
# the head's face direction at rest = the doctor's heading (190 deg: facing +Y, a little toward -X)
FACE0 = Vector((math.sin(math.radians(190)) * -1, -math.cos(math.radians(190)), 0)).normalized()
lt_.track_axis = axis_toward(darm, 'CC_Base_Head', FACE0)
for f, v in ((1, 0.0), (fr(4.8), 0.0), (fr(5.6), 0.7), (END, 0.7)): lt_.influence = v; lt_.keyframe_insert('influence', frame=f)

# ------------------------------------------------------------------ endoscope tube: L hand -> R hand -> arc -> mouth -> throat -> stomach
GF = fr(7.0); sc.frame_set(GF); bpy.context.view_layer.update()
LG, RG = lgrip(GF), rgrip(GF)
hands_e = {}
for side, bone, gp in (('L', 'CC_Base_L_Hand', LG), ('R', 'CC_Base_R_Hand', RG)):
    he = S.link(bpy.data.objects.new(f'tube_hand_{side}', None), er)
    cc = he.constraints.new('CHILD_OF'); cc.target = darm; cc.subtarget = bone; cc.inverse_matrix = Matrix.Identity(4)
    bm_ = darm.matrix_world @ darm.pose.bones[bone].matrix
    he.location = bm_.inverted() @ gp
    hands_e[side] = he
bpy.context.view_layer.update()
HP = RG
ARC = (RG + MOUTH) / 2 + FRONT * 0.12
T_PTS = [LG, RG, ARC, MOUTH + FRONT * 0.04, MOUTH_IN] + E_PTS[1:] + [STO_C]
tube_m = S.simple('tube', (0.03, 0.03, 0.035), rough=0.35)
tcu = bpy.data.curves.new('tube', 'CURVE'); tcu.dimensions = '3D'; tcu.bevel_depth = 0.0045; tcu.bevel_resolution = 4; tcu.resolution_u = 24
sp = tcu.splines.new('POLY'); sp.points.add(len(T_PTS) - 1)
# smooth polyline through the points (Catmull-Rom, 12 samples per span)
def catmull(P, n=12):
    P = [P[0]] + P + [P[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2]); return out
TP = catmull([Vector(p) for p in T_PTS])
sp = tcu.splines[0]; sp.points.add(len(TP) - len(sp.points))
for p, v in zip(sp.points, TP): p.co = (*v, 1)
tube = S.link(bpy.data.objects.new('tube', tcu), er); tube.data.materials.append(tube_m)
# in the X-ray the tube glows a soft white so it reads inside the throat
tb_ = tube_m.node_tree.nodes['Principled BSDF']; tb_.inputs['Emission Color'].default_value = (0.85, 0.9, 1.0, 1)
fc_ = tb_.inputs['Emission Strength'].driver_add('default_value'); d_ = fc_.driver; d_.type = 'SCRIPTED'
v_ = d_.variables.new(); v_.name = 'k'; v_.type = 'SINGLE_PROP'; v_.targets[0].id_type = 'OBJECT'; v_.targets[0].id = ctl; v_.targets[0].data_path = '["xray"]'
d_.expression = '1.5*k'
tcu.bevel_factor_mapping_start = tcu.bevel_factor_mapping_end = 'SPLINE'
sc.frame_set(GF); bpy.context.view_layer.update()
for side, idx in (('L', range(0, 5)), ('R', range(9, 16))):
    hk = tube.modifiers.new(f'hand_{side}', 'HOOK'); hk.object = hands_e[side]
    hk.matrix_inverse = hands_e[side].matrix_world.inverted(); hk.vertex_indices_set(list(idx))
# hook only the first 8 points (the part in her hand follows it)
tube_lens = np.cumsum([0] + [(TP[i + 1] - TP[i]).length for i in range(len(TP) - 1)]); TL = tube_lens[-1]
def frac_at(p):           # tube fraction of the point closest to p
    i = int(np.argmin([(q - p).length for q in TP])); return tube_lens[i] / TL
F_MOUTH, F_STO = frac_at(MOUTH), 1.0
F_R = frac_at(RG)
key_t = [(6.6, F_R + 0.06), (7.6, F_R + 0.10), (8.45, F_MOUTH), (9.35, F_STO), (9.6, F_STO), (10.15, F_MOUTH - 0.01), (10.45, F_MOUTH - 0.05), (11.2, F_R + 0.08)]
for t, v in key_t:
    tcu.bevel_factor_end = v; tcu.keyframe_insert('bevel_factor_end', frame=fr(t))
tip = S.simple('lens', (0.02, 0.02, 0.02), rough=0.05, emit=(0.6, 0.85, 1.0), es=4.0)
# the camera tip: a small bevelled metal capsule with a glowing lens, following the tube end
tipo = S.link(bpy.data.objects.new('tube_tip', None), er)
bpy.ops.mesh.primitive_cylinder_add(radius=0.0055, depth=0.022, vertices=24)
tcap = bpy.context.object; tcap.name = 'tip_cap'; tcap.data.materials.append(S.simple('steel', (0.7, 0.72, 0.75), rough=0.2, metal=1.0))
bv = tcap.modifiers.new('b', 'BEVEL'); bv.width = 0.002; bv.segments = 3
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0035, location=(0, 0, 0.011)); lens = bpy.context.object; lens.data.materials.append(tip)
for o in (tcap, lens):
    for uc in list(o.users_collection): uc.objects.unlink(o)
    er.objects.link(o); o.parent = tipo
fp = tipo.constraints.new('FOLLOW_PATH'); fp.target = tube; fp.use_curve_follow = True; fp.use_fixed_location = True
fp.forward_axis = 'FORWARD_Z'; fp.up_axis = 'UP_Y'
for t, v in key_t:
    fp.offset_factor = v; fp.keyframe_insert('offset_factor', frame=fr(t))

# ------------------------------------------------------------------ bathroom: he tries to throw up over the toilet ("don't make yourself throw up")
BOFF = Vector((30.0, 0.0, 0.0))
bath, broot, bnew = S.bathroom(tuple(BOFF))
BOWL = BOFF + Vector((2.88, 3.53, 0.58))                   # wall-hung toilet: bowl centre, rim height
# the model's toilet is closed on top: cut the open bowl into it (egg-shaped hollow) and hide the lid plate
def _bb(o):
    ws = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return Vector([min(w[i] for w in ws) for i in range(3)]) - BOFF, Vector([max(w[i] for w in ws) for i in range(3)]) - BOFF
TOILET = LID = None
for o in bnew:
    if o.type != 'MESH': continue
    lo_, hi_ = _bb(o)
    if abs(lo_.x - 2.563) < 0.01 and abs(hi_.x - 3.193) < 0.01 and abs(lo_.z - 0.18) < 0.01: TOILET = o
    if abs(lo_.x - 2.715) < 0.01 and abs(hi_.z - 0.596) < 0.005: LID = o
print('TOILET', TOILET and TOILET.name, 'LID', LID and LID.name)
if LID: LID.hide_render = True
bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1.0, location=tuple(BOWL + Vector((0.02, 0, 0.03))))
cav = bpy.context.object; cav.name = 'bowl_cavity'; cav.scale = (0.17, 0.135, 0.17); cav.hide_render = True; cav.hide_viewport = True
for uc in list(cav.users_collection): uc.objects.unlink(cav)
bath.objects.link(cav)

# a little water at the bottom of the bowl
bpy.ops.mesh.primitive_circle_add(vertices=48, radius=1.0, fill_type='NGON', location=tuple(BOWL + Vector((0.02, 0, -0.075))))
wat = bpy.context.object; wat.name = 'bowl_water'; wat.scale = (0.10, 0.08, 1)
for uc in list(wat.users_collection): uc.objects.unlink(wat)
bath.objects.link(wat); wat.data.materials.append(S.simple('water', (0.55, 0.7, 0.75), rough=0.05))
kroot, karm, kms = load_cc.load(f'{S.ROOT}/assets/characters/cc_cast/jake/source/Jake.fbx', 1.78, tuple(BOFF + Vector((3.45, 3.53, 0))))
for o in [karm] + list(karm.children_recursive):
    for uc in list(o.users_collection): uc.objects.unlink(o)
    bath.objects.link(o)
for o in kms:
    if 'Shirt' in o.name: o.hide_render = True; o.hide_viewport = True
kms = [o for o in kms if 'Shirt' not in o.name]
kseq = mocap.Sequence(fps=FPS); kseq.add('place_object', start=2.6, end=3.8, speed=0.45)     # CMU 69_72: bends down over the bowl and back up (slowed)
kres = mocap.apply(karm, kseq, start_frame=C1 - 2)                    # default facing (a given heading mis-places CC rigs)
Pk_ = mocap.target_fk(kres.T, kres.M, kres.hips); iLow = int(np.argmin(Pk_[:, kres.T.map['Head'], 2]))
fwd_ = Pk_[iLow, kres.T.map['Head'], :2] - kres.hips[iLow, :2]
ang_ = math.atan2(fwd_[1], fwd_[0])                                  # his facing at the lowest point
karm.rotation_euler[2] += math.pi - ang_                             # turn him to face -X (the toilet wall)
bpy.context.view_layer.update()
LOW_F = kres.frames[0] + iLow
for fc in karm.animation_data.action.fcurves:
    kp = fc.keyframe_points
    if len(kp) < 10: continue
    v = np.array([k.co[1] for k in kp]); K = np.array([1, 6, 15, 20, 15, 6, 1], float); K /= K.sum()
    sm = np.convolve(np.pad(v, 3, mode='edge'), K, mode='valid')
    for k, x in zip(kp, sm): k.co[1] = x; k.handle_left[1] = x; k.handle_right[1] = x
    fc.update()
# place him (measured in the scene) so his head is right over the bowl when he is bent lowest
sc.frame_set(LOW_F); bpy.context.view_layer.update()
hh = karm.matrix_world @ karm.pose.bones['CC_Base_Head'].head
karm.location += Vector((BOWL.x + 0.06 - hh.x, BOWL.y - hh.y, 0)); bpy.context.view_layer.update()
print('KLOW', LOW_F, (LOW_F - 1) / FPS, karm.matrix_world @ karm.pose.bones['CC_Base_Head'].head)
# hands flat on the toilet seat either side of the bowl: IK on the forearms (scene space)
RIM_L, RIM_R = BOWL + Vector((0.17, -0.14, 0.08)), BOWL + Vector((0.17, 0.14, 0.08))
for sd, rim in (('L', RIM_L), ('R', RIM_R)):
    re_ = S.link(bpy.data.objects.new(f'rim_{sd}', None), bath); re_.location = rim
    ik = karm.pose.bones[f'CC_Base_{sd}_Forearm'].constraints.new('IK'); ik.target = re_; ik.chain_count = 2; ik.use_tail = True; ik.use_stretch = False
    pe_ = S.link(bpy.data.objects.new(f'elbow_pole_{sd}', None), bath)       # elbows bend out to the side and up, never over his head
    pe_.location = rim + Vector((0.35, -0.45 if sd == 'L' else 0.45, 0.35)); ik.pole_target = pe_; ik.pole_angle = math.radians(float(os.environ.get('POLEANG', '-90')))
    for f_, v_ in ((1, 0.0), (C1 - 2, 0.6), (C1 + 4, 1.0), (C2, 1.0)): ik.influence = v_; ik.keyframe_insert('influence', frame=f_)
# his X-ray organs, built on his pose and carried by his chest bone
KB = LOW_F; sc.frame_set(KB); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
def kpos(n): return karm.matrix_world @ karm.pose.bones[n].head
kL = (kpos('CC_Base_L_Upperarm') - kpos('CC_Base_R_Upperarm')).normalized()
kDN = (kpos('CC_Base_Hip') - kpos('CC_Base_NeckTwist01')).normalized()
kFR = kDN.cross(kL).normalized()
kteeth = next(o for o in kms if 'Teeth' in o.name); kMOUTH_IN = mesh_center(kteeth)
KJB = _bvh([o for o in kms if 'Body' in o.name])
def kdepth(p, frac):
    f_ = KJB.ray_cast(p + kFR * 0.6, -kFR)[0]; b_ = KJB.ray_cast(p - kFR * 0.6, kFR)[0]
    return p if (f_ is None or b_ is None) else f_ + (b_ - f_) * frac
kE = [kMOUTH_IN, kdepth(kMOUTH_IN + kDN * 0.07, 0.45), kdepth(kpos('CC_Base_NeckTwist01') + kDN * 0.03, 0.5), kdepth(kpos('CC_Base_Spine02'), 0.5),
      kdepth(kpos('CC_Base_Spine01') - kDN * 0.06 + kL * 0.03, 0.4)]
kCARDIA = kE[-1]; KSTO = kCARDIA + kDN * 0.09 + kL * 0.045
k_org = S.link(bpy.data.objects.new('k_org', None), bath)
kc = k_org.constraints.new('CHILD_OF'); kc.target = karm; kc.subtarget = 'CC_Base_Spine02'
kc.inverse_matrix = (karm.matrix_world @ karm.pose.bones['CC_Base_Spine02'].matrix).inverted()
bpy.context.view_layer.update()
keso = S.tube_curve('k_esophagus', kE, [0.016, 0.017, 0.017, 0.018, 0.02], bath, eso_m)
ksto = S.stomach(bath, (kCARDIA, kDN, -kL, kFR), sto_m)
kpiv = S.link(bpy.data.objects.new('k_sto_pivot', None), bath); kpiv.location = kCARDIA
bpy.context.view_layer.update()
kpiv.parent = k_org; kpiv.matrix_parent_inverse = k_org.matrix_world.inverted()
ksto.parent = kpiv; ksto.matrix_parent_inverse = kpiv.matrix_world.inverted()
keso.parent = k_org; keso.matrix_parent_inverse = k_org.matrix_world.inverted()
for t, s_ in ((3.6, 1.0), (3.78, 1.16), (3.95, 0.94), (4.12, 1.13), (4.3, 0.97), (4.45, 1.0)):   # "It won't come out": two heaves
    kpiv.scale = (s_, s_, s_); kpiv.keyframe_insert('scale', frame=fr(t))
bpy.context.view_layer.update()
KSTO_L = k_org.matrix_world.inverted() @ KSTO; KCARD_L = k_org.matrix_world.inverted() @ kCARDIA; KFR_L = k_org.matrix_world.inverted().to_3x3() @ kFR
KHEAD = kpos('CC_Base_Head')
def kworld(local, t):
    sc.frame_set(fr(t)); bpy.context.view_layer.update(); return k_org.matrix_world @ local
KSTO_A, KSTO_B = kworld(KSTO_L, 3.65), kworld(KSTO_L, 4.45)
# retching face (no vomit shown: he only gags) - eyes squeezed, brows down, mouth open
kkeys = sorted({k.name for o in kms if o.data.shape_keys for k in o.data.shape_keys.key_blocks[1:]})
GAG = {'Mouth_Open': 0.6, 'Mouth_Lips_Part': 0.4, 'Eye_Squint_L': 0.7, 'Eye_Squint_R': 0.7, 'Brow_Drop_L': 0.6, 'Brow_Drop_R': 0.6, 'Nose_Scrunch': 0.5, 'Tongue_Out': 0.25}
EASE = {'Mouth_Open': 0.25, 'Eye_Squint_L': 0.35, 'Eye_Squint_R': 0.35, 'Brow_Drop_L': 0.3, 'Brow_Drop_R': 0.3}
for t, v in ((1.9, EASE), (2.4, EASE), (2.62, GAG), (2.85, EASE), (3.02, GAG), (3.25, EASE), (3.8, GAG), (4.1, EASE), (4.4, GAG)):
    load_cc.face(kms, {k: v.get(k, 0.0) for k in kkeys}, frame=fr(t))

# ------------------------------------------------------------------ mouse
mc = S.coll('mouse_c')
mctrl, marm, mms, macts = S.mouse(mc, length=0.075)
ad = marm.animation_data; ad.action = None
def strip(act, f0, f1, scale=1.0):
    tr = ad.nla_tracks.new(); s = tr.strips.new(act.name, int(f0), act)
    n = act.frame_range[1] - act.frame_range[0]; s.scale = scale
    s.repeat = max(1.0, (f1 - f0) / (n * scale)); s.blend_in = s.blend_out = 3; return s
strip(macts['run'], 1, fr(1.9), 1.4)                       # scurries in
strip(macts['idol'], fr(1.9), fr(9.6))                     # sits curled in the stomach
strip(macts['idol'], fr(9.6), END + 5)                     # clings to the tube, then sits on his chest
# every frame keyed from sampled paths (no constraints): path 1 = up his chest, over the chin, into the mouth,
# down the esophagus into the stomach; then it clings behind the tube tip on the way out; then hops onto his chest.
P1 = [surfb(SP2 + DN * 0.10 - L * 0.05) + FRONT * 0.02, surfb(SP2 - L * 0.02) + FRONT * 0.02, surf(NECK - DN * 0.02) + FRONT * 0.02,
      surf(MOUTH_IN + DN * 0.05) + FRONT * 0.015, MOUTH + FRONT * 0.01, MOUTH_IN] + E_PTS[1:] + [STO_C]
MP = catmull([Vector(p) for p in P1])
ml = np.cumsum([0] + [(MP[i + 1] - MP[i]).length for i in range(len(MP) - 1)]); ML = ml[-1]
def mfrac(p): i = int(np.argmin([(q - p).length for q in MP])); return ml[i] / ML
def along(P, cum, u):          # point + tangent at fraction u of a polyline
    d = max(0.0, min(1.0, u)) * cum[-1]; i = int(np.clip(np.searchsorted(cum, d) - 1, 0, len(P) - 2))
    k = (d - cum[i]) / max(1e-9, cum[i + 1] - cum[i]); return P[i].lerp(P[i + 1], k), (P[i + 1] - P[i]).normalized()
def interp(keys, f):
    ts = [fr(t) for t, _ in keys]; vs = [v for _, v in keys]
    if f <= ts[0]: return vs[0]
    for i in range(len(ts) - 1):
        if f <= ts[i + 1]:
            u = (f - ts[i]) / (ts[i + 1] - ts[i]); u = u * u * (3 - 2 * u); return vs[i] + (vs[i + 1] - vs[i]) * u
    return vs[-1]
M1 = [(0.0, 0.0), (0.9, mfrac(P1[3])), (1.25, mfrac(MOUTH_IN)), (1.92, 1.0)]
TPc = tube_lens
M2 = [(t, v - 0.012) for t, v in key_t[3:7]]
CHEST = surf(SP2 + DN * 0.04) + FRONT * 0.037       # mouse belly resting on his skin (scan: was 16 mm in)
def q_from(fwd, up):          # mouse nose = -Y along fwd, back = +Z along up
    fwd = fwd.normalized(); up = (up - fwd * up.dot(fwd)).normalized()
    x = (-fwd).cross(up); return Matrix((x, -fwd, up)).transposed().to_quaternion()
mctrl.rotation_mode = 'QUATERNION'
T_OUT = fr(10.45); T_SIT = fr(10.85)
PS, QS = [], []
def kbounce(t):     # the heaves push it up toward his throat a little, it falls back
    return sum(0.035 * max(0.0, math.sin(math.pi * (t - t0) / 0.3)) for t0 in (3.62, 3.98) if t0 <= t <= t0 + 0.3)
for f in range(1, END + 1):
    if C1 <= f < C2:
        sc.frame_set(f); km_ = k_org.matrix_world
        t = (f - 1) / FPS; sto_w = km_ @ KSTO_L; card_w = km_ @ KCARD_L
        p = sto_w + (card_w - sto_w).normalized() * kbounce(t); q = q_from(sto_w - card_w, km_.to_3x3() @ KFR_L)
        PS.append(p); QS.append(q); continue
    if f < fr(9.45):
        p, tg = along(MP, ml, interp(M1, f)); up = FRONT if f < fr(1.25) else FRONT
        if interp(M1, f) >= 0.999: tg = (STO_C - E_PTS[-1]).normalized()
        q = q_from(tg, up)
    elif f <= T_OUT:
        p, tg = along(TP, TPc, interp(M2, f)); q = q_from(-tg, FRONT)        # pulled out tail-first behind the tip, nose down the tube
    else:
        p0, tg0 = along(TP, TPc, M2[-1][1]); q0 = q_from(-tg0, FRONT)
        fd = (HEAD - CHEST); fd = (fd - FRONT * fd.dot(FRONT)).normalized(); q1 = q_from(fd, FRONT)
        u = min(1.0, (f - T_OUT) / (T_SIT - T_OUT)); us = u * u * (3 - 2 * u)
        p = p0.lerp(CHEST, us) + FRONT * (0.07 * 4 * u * (1 - u)); q = q0.slerp(q1, us)
    PS.append(p); QS.append(q)
# no one-frame flips: quaternion sign continuity + 7-frame smoothing of the heading
QA = np.array([tuple(q) for q in QS])
for i in range(1, len(QA)):
    if np.dot(QA[i], QA[i - 1]) < 0: QA[i] = -QA[i]
KQ = np.array([1, 6, 15, 20, 15, 6, 1], float); KQ /= KQ.sum()
QA = np.array([np.convolve(np.pad(QA[:, c], 3, mode='edge'), KQ, mode='valid') for c in range(4)]).T
for f, p, q in zip(range(1, END + 1), PS, QA):
    mctrl.location = p; mctrl.rotation_quaternion = Quaternion(q).normalized()
    mctrl.keyframe_insert('location', frame=f); mctrl.keyframe_insert('rotation_quaternion', frame=f)
for fc in mctrl.animation_data.action.fcurves:
    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
strip(macts['jump'], T_OUT, T_SIT)

# ------------------------------------------------------------------ faces
keys = sorted({k.name for o in ms if o.data.shape_keys for k in o.data.shape_keys.key_blocks[1:]})
def face_at(t, vals): load_cc.face(ms, {k: vals.get(k, 0.0) for k in keys}, frame=fr(t))
# (expression sheet: mouse_short/stills/expressions.png - Eye_Blink + Blink_L/R at 0.6 each closes the eyes fully)
CLOSED = {'Eye_Blink': 0.6, 'Eye_Blink_L': 0.6, 'Eye_Blink_R': 0.6}
SLEEP = dict(CLOSED, Mouth_Open=0.9, Mouth_Lips_Part=0.5)
WORRY = {'Brow_Raise_Inner_L': 0.35, 'Brow_Raise_Inner_R': 0.35, 'Mouth_Frown_L': 0.15, 'Mouth_Frown_R': 0.15}
AWAKE_OPEN = {'Mouth_Open': 0.7, 'Mouth_Lips_Part': 0.4, 'Brow_Raise_Inner_L': 0.3, 'Brow_Raise_Inner_R': 0.3}
SMILE = {'Mouth_Smile_L': 0.8, 'Mouth_Smile_R': 0.8, 'Mouth_Smile': 0.3, 'Cheek_Raise_L': 0.5, 'Cheek_Raise_R': 0.5, 'Eye_Squint_L': 0.2, 'Eye_Squint_R': 0.2}
for t, v in ((0.0, SLEEP), (4.55, SLEEP), (4.85, WORRY), (7.5, WORRY), (7.85, AWAKE_OPEN), (10.2, AWAKE_OPEN), (10.5, {}), (10.85, SMILE), (END / 24, SMILE)):
    face_at(t, v)
def blink(meshes, t, base):
    for dt, v in ((0, 0.0), (2, 0.6), (4, 0.0)):
        load_cc.face(meshes, {k: max(v, base.get(k, 0.0)) for k in CLOSED}, frame=fr(t) + dt)
for t in (5.7, 7.2, 12.0):                   # blinks while awake (2-6 s apart, 4 frames each)
    blink(ms, t, {})
# doctor: calm and focused while she works, a small smile when he gets his pet; blinks
dkeys = sorted({k.name for o in dms if o.data.shape_keys for k in o.data.shape_keys.key_blocks[1:]})
FOCUS = {'Brow_Drop_L': 0.25, 'Brow_Drop_R': 0.25, 'Eye_Squint_L': 0.15, 'Eye_Squint_R': 0.15, 'Mouth_Lips_Tight': 0.15}
DSMILE = {'Mouth_Smile_L': 0.5, 'Mouth_Smile_R': 0.5, 'Cheek_Raise_L': 0.3, 'Cheek_Raise_R': 0.3}
for t, v in ((0.0, {}), (6.8, {}), (7.2, FOCUS), (10.3, FOCUS), (10.8, DSMILE), (END / 24, DSMILE)):
    load_cc.face(dms, {k: v.get(k, 0.0) for k in dkeys}, frame=fr(t))
for t in (5.3, 8.6, 11.3):
    for dt, v in ((0, 0.0), (2, 0.6), (4, 0.0)):
        load_cc.face(dms, {k: v for k in CLOSED}, frame=fr(t) + dt)
# eyes: closed asleep; awake he watches the doctor, then the mouse on his chest
hb = arm.pose.bones['CC_Base_Head']
Mh = (arm.matrix_world @ hb.matrix).to_3x3().normalized()
hax = {'TRACK_Y': Mh.col[1], 'TRACK_NEGATIVE_Y': -Mh.col[1], 'TRACK_Z': Mh.col[2], 'TRACK_NEGATIVE_Z': -Mh.col[2]}
hk_ = max(hax, key=lambda k: hax[k].dot(FRONT))
ch = hb.constraints.new('DAMPED_TRACK'); ch.target = mctrl; ch.track_axis = hk_
for f, v in ((1, 0), (fr(10.5), 0), (fr(11.0), 0.3)): ch.influence = v; ch.keyframe_insert('influence', frame=f)

# ------------------------------------------------------------------ X-ray + darkness keys
S.xray_setup(ms, ctl, 'xray')
XK = [(1.05, 0.0), (1.4, 1.0), (C1 - 1, 1.0), (C1, 0.0), (3.3, 0.0), (3.55, 1.0), (4.7, 1.0), (5.05, 0.0), (8.25, 0.0), (8.6, 1.0), (10.05, 1.0), (10.4, 0.0)]
key_prop(ctl, 'xray', XK); key_prop(ctl, 'dark', XK)
S.xray_setup(kms, ctl, 'xray')

# ------------------------------------------------------------------ lights (night: blue moonlight + one warm practical; rim behind him)
def light(name, kind, energy, col, loc, tgt=None, size=1.0, c=None, spot=None):
    L_ = bpy.data.lights.new(name, kind); L_.energy = energy; L_.color = col
    if kind == 'AREA': L_.size = size
    if kind == 'SPOT' and spot: L_.spot_size = math.radians(spot); L_.spot_blend = 0.5
    o = S.link(bpy.data.objects.new(name, L_), c); o.location = loc
    if tgt is not None: o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o
LIV = [light('moon', 'AREA', 260, (0.55, 0.68, 1.0), HEAD + Vector((1.2, -2.2, 2.0)), HEAD, 2.5, living),
       light('lamp', 'POINT', 45, (1.0, 0.62, 0.32), HEAD + Vector((-0.55, -0.55, 0.75)), None, 0.1, living),
       light('rim_l', 'SPOT', 220, (0.7, 0.8, 1.0), HEAD + Vector((0.5, 1.4, 1.2)), (HEAD + Vector((0.5, 0, 0))), 1.0, living, 50)]
ERL = [light('er_top', 'AREA', 320, (0.85, 0.92, 1.0), Vector((BODY_X, BODY_Y - 0.3, ER_FLOOR + 2.8)), Vector((BODY_X, BODY_Y, ER_FLOOR)), 2.0, er),
       light('er_warm', 'POINT', 60, (1.0, 0.7, 0.45), Vector((BODY_X + 1.6, BODY_Y - 1.0, ER_FLOOR + 1.7)), None, 0.2, er),
       light('rim_e', 'SPOT', 260, (0.75, 0.85, 1.0), HEAD + Vector((0.3, 1.4, 1.3)), (HEAD + Vector((0.2, -0.4, 0))), 1.0, er, 55)]
XR = light('xray_key', 'AREA', 0, (0.8, 0.9, 1.0), CHEST + FRONT * 1.0, CHEST, 1.0, org)
XRK = light('xray_key_k', 'AREA', 0, (0.8, 0.9, 1.0), KSTO + kFR * 1.0, KSTO, 1.0, bath)
# bathroom at night: warm ceiling light, cool fill, rim from behind him
BTL = [light('b_top', 'AREA', 180, (1.0, 0.82, 0.62), BOFF + Vector((3.5, 3.4, 2.6)), BOFF + Vector((3.2, 3.5, 0.4)), 1.2, bath),
       light('b_fill', 'AREA', 60, (0.7, 0.8, 1.0), BOFF + Vector((3.4, 2.3, 1.4)), KHEAD, 1.0, bath),
       light('b_rim', 'SPOT', 160, (0.8, 0.88, 1.0), BOFF + Vector((4.4, 4.6, 1.8)), KHEAD, 1.0, bath, 50)]
fc = XRK.data.driver_add('energy'); d = fc.driver; d.type = 'SCRIPTED'
v = d.variables.new(); v.name = 'k'; v.type = 'SINGLE_PROP'; v.targets[0].id_type = 'OBJECT'; v.targets[0].id = ctl; v.targets[0].data_path = '["dark"]'
d.expression = '25*k'
for lt in LIV + ERL + BTL:
    e0 = lt.data.energy
    fc = lt.data.driver_add('energy'); d = fc.driver; d.type = 'SCRIPTED'
    v = d.variables.new(); v.name = 'k'; v.type = 'SINGLE_PROP'; v.targets[0].id_type = 'OBJECT'; v.targets[0].id = ctl; v.targets[0].data_path = '["dark"]'
    d.expression = f'{e0}*(1-0.93*k)'
fc = bg.inputs[1].driver_add('default_value'); d = fc.driver; d.type = 'SCRIPTED'
v = d.variables.new(); v.name = 'k'; v.type = 'SINGLE_PROP'; v.targets[0].id_type = 'OBJECT'; v.targets[0].id = ctl; v.targets[0].data_path = '["dark"]'
d.expression = '1-0.9*k'
fc = XR.data.driver_add('energy'); d = fc.driver; d.type = 'SCRIPTED'
v = d.variables.new(); v.name = 'k'; v.type = 'SINGLE_PROP'; v.targets[0].id_type = 'OBJECT'; v.targets[0].id = ctl; v.targets[0].data_path = '["dark"]'
d.expression = '25*k'

# ------------------------------------------------------------------ set swap (living room -> ER) hidden in the dark X-ray
KEEP = {'tube', 'tube_tip', 'tip_cap', 'tube_hand_L', 'tube_hand_R', 'mouth_tgt'}
def vis_keys(o, spans):
    o.hide_render = True; o.keyframe_insert('hide_render', frame=1)
    for f0, f1 in spans:
        o.hide_render = False; o.keyframe_insert('hide_render', frame=f0)
        o.hide_render = True; o.keyframe_insert('hide_render', frame=f1)
for o in list(living.all_objects):
    if o.hide_render: continue
    vis_keys(o, [(1, fr(1.42))])
for o in list(er.all_objects):
    if o.hide_render: continue
    if o.name in KEEP or (o.parent and o.parent.name == 'tube_tip') or o.name == 'tube': vis_keys(o, [(fr(4.6), END + 10)])
    else: vis_keys(o, [(fr(4.75), fr(8.58)), (fr(10.08), END + 10)])
for lt in LIV: vis_keys(lt, [(1, fr(1.42))])
KOBJ = {karm.name} | {o.name for o in karm.children_recursive}
for o in list(bath.all_objects):
    if o in BTL or o.name == 'xray_key_k' or o.hide_viewport: continue
    if o.name in KOBJ or o.name in ('k_org', 'k_sto_pivot'): vis_keys(o, [(C1, C2)])
    elif o.name in ('k_esophagus', 'stomach') or o == ksto or o == keso: vis_keys(o, [(fr(3.3), C2)])
    elif not o.hide_render: vis_keys(o, [(C1, fr(3.5))])
for lt in BTL: vis_keys(lt, [(C1, fr(3.5))])
vis_keys(XRK, [(C1, C2)])
for lt in ERL: vis_keys(lt, [(fr(4.75), fr(8.58)), (fr(10.08), END + 10)])
# ------------------------------------------------------------------ camera
def key_cam(keys):
    tgt = S.link(bpy.data.objects.new('cam_tgt', None))
    tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
    for f, loc, t, lens in keys:
        cam.location = loc; cam.keyframe_insert('location', frame=f)
        tgt.location = t; tgt.keyframe_insert('location', frame=f)
        cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=f)
    for o in (cam, tgt, cam.data):
        for fc in o.animation_data.action.fcurves:
            for k in fc.keyframe_points:
                k.interpolation = 'CONSTANT' if int(k.co[0]) in (C1 - 1, C2 - 1) else 'BEZIER'
                k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'
            fc.update()
    return tgt
def mpos(t):
    sc.frame_set(fr(t)); bpy.context.view_layer.update(); return mctrl.matrix_world.translation.copy()
SIDE = Vector((0, -1, 0))                       # camera side (in front of the sofa)
DOC = dpos('CC_Base_Head', fr(7.2)); DHAND = rgrip(fr(7.8))
CAMK = [
    (-8, (mpos(0) * 0.5 + HEAD * 0.5) + FRONT * 0.62 + SIDE * 0.46 + DN * 0.04, (mpos(0) * 0.5 + HEAD * 0.5) + DN * 0.04, 24),
    (1, (mpos(0) * 0.5 + HEAD * 0.5) + FRONT * 0.58 + SIDE * 0.43 + DN * 0.04, (mpos(0) * 0.5 + HEAD * 0.5) + DN * 0.04, 24),        # his sleeping face under the blanket, the mouse already on him
    (fr(0.75), MOUTH + FRONT * 0.24 + SIDE * 0.22 + DN * 0.06, (mpos(0.75) + MOUTH) / 2, 26),                  # follow it up to his chin
    (fr(1.2), MOUTH + FRONT * 0.12 + SIDE * 0.09 + DN * 0.02, MOUTH, 30),                                      # zoom in on it going into his wide-open mouth
    (fr(1.6), THROAT + FRONT * 0.30 + SIDE * 0.17, (MOUTH_IN + SP2) / 2, 26),                                  # X-ray: down the throat
    (C1 - 1, STO_C + FRONT * 0.32 + SIDE * 0.14 - DN * 0.03, STO_C, 28),                                      # into the stomach  [dip to black]
    (C1, BOFF + Vector((2.70, 2.95, 1.10)), (KHEAD + BOWL) / 2 + Vector((0.1, 0, 0)), 22),                   # bathroom: him on his knees over the toilet, face to us
    (fr(3.25), KHEAD + Vector((-0.38, -0.40, 0.12)), KHEAD + Vector((0.0, 0.0, -0.10)), 26),               # push in on him gagging over the bowl
    (fr(3.65), KSTO_A + Vector((0.0, -0.45, 0.30)), KSTO_A, 28),                                              # X-ray: his stomach heaves, the mouse stays
    (C2 - 1, KSTO_B + Vector((0.10, -0.38, 0.28)), KSTO_B, 30),                                               # [dip to black]
    (C2, STO_C + FRONT * 0.27 + DN * 0.15 + L * 0.08, STO_C, 30),                                             # the same stomach, now in the ER
    (fr(5.3), CHEST + FRONT * 0.85 + SIDE * 0.85 + DN * 0.5, CHEST + DN * 0.05, 24),                   # pull back: he's in the ER
    (fr(6.5), CHEST + FRONT * 0.95 + SIDE * 1.35 + DN * 1.7, (CHEST + DOC) / 2, 24),                   # wide: bed + doctor
    (fr(7.3), HEAD + L * 0.95 + FRONT * 0.75 + DN * 0.25, (DOC + MOUTH) / 2, 28),                      # glide round onto the doctor
    (fr(8.3), (DHAND + MOUTH) / 2 + L * 0.48 + FRONT * 0.36, (DHAND * 0.4 + MOUTH * 0.6), 30),          # her hands feed the tube into his mouth
    (fr(9.0), THROAT + FRONT * 0.32 + L * 0.12 + DN * 0.05, (THROAT + SP2) / 2, 28),                    # X-ray: down the throat with it
    (fr(9.5), STO_C + FRONT * 0.34 + L * 0.10, STO_C, 28),
    (fr(10.2), MOUTH + FRONT * 0.36 + L * 0.14 + DN * 0.12, MOUTH + FRONT * 0.06, 28),                 # pulls it right out
    (fr(11.0), CHEST + FRONT * 0.55 + DN * 0.45 + SIDE * 0.15, (CHEST * 0.5 + HEAD * 0.5), 28),        # pet on his chest, him smiling
    (END, CHEST + FRONT * 0.40 + DN * 0.30 + SIDE * 0.10, (CHEST * 0.45 + HEAD * 0.55), 30),           # slow push-in to the end
]
key_cam(CAMK)
sc.frame_set(1)

# ------------------------------------------------------------------ modes
if os.environ.get('SAVE'):
    bpy.ops.wm.save_as_mainfile(filepath=os.environ['SAVE'])
if os.environ.get('DBG'):
    act_ = darm.animation_data.action; print('ACT', act_.name, len(act_.fcurves), darm.animation_data.nla_tracks[:] if darm.animation_data else None)
    for fc in act_.fcurves:
        if 'L_Thigh' in fc.data_path or 'L_Calf' in fc.data_path or 'Pelvis' in fc.data_path or 'BoneRoot' in fc.data_path:
            print('FC', fc.data_path, fc.array_index, round(fc.evaluate(114), 4), round(fc.evaluate(129), 4))
    print('CONS', [(pb.name, [c.type for c in pb.constraints]) for pb in darm.pose.bones if pb.constraints])
    for f in range(114, 130):
        sc.frame_set(f)
        print('DBG', f, [round(x, 4) for x in darm.matrix_world @ darm.pose.bones['CC_Base_L_Foot'].head], [round(x, 4) for x in darm.matrix_world @ darm.pose.bones['CC_Base_R_Foot'].head], [round(x, 4) for x in darm.matrix_world @ darm.pose.bones['CC_Base_Hip'].head], [round(x, 3) for x in darm.matrix_world.translation])
    os._exit(0)
if os.environ.get('SCAN'):
    from mathutils.bvhtree import BVHTree
    rep = {'frames': 0, 'flagged': [], 'checks': {}, 'notes': []}; cnt = rep['checks']
    def flag(f, msg, key): rep['flagged'].append([f, msg]); cnt[key] = cnt.get(key, 0) + 1
    ER0 = fr(4.75)
    # 1) mocap.check: joint limits, self-intersection, floor, props (doctor vs the bed; Jake lying)
    for nm, rig, rr, obs in (('doctor', darm, dres, [bedm]), ('jake', arm, res, [])):
        try:
            r = mocap.check(rig, rr, obstacles=obs, every=2, verbose=False)
            rep[f'check_{nm}'] = {k: (v if isinstance(v, (int, float, str)) else str(v)[:400]) for k, v in r.items()} if isinstance(r, dict) else str(r)[:800]
        except Exception as ex:
            rep[f'check_{nm}'] = f'error {ex}'
    # 2) heights (standing doctor at frame 1, before any action)
    sc.frame_set(1); lo_, hi_ = S.bounds(dms); rep['doctor_height_m'] = round(hi_.z - lo_.z, 3)
    rep['jake_length_m'] = round((S.bounds(ms)[1] - S.bounds(ms)[0]).length, 3)
    # 3) per frame: feet on the floor / no slide (doctor), camera not inside a body, mouse resting on the chest, jitter
    prev = {}; acc = {}
    dfeet = [o for o in dms if 'shoes' in o.name]
    def low_pts(objs):
        dg_ = bpy.context.evaluated_depsgraph_get(); pts = []
        for o in objs:
            oe = o.evaluated_get(dg_); me = oe.to_mesh(); pts += [oe.matrix_world @ v.co for v in me.vertices]; oe.to_mesh_clear()
        return pts
    track = {'cam': lambda: cam.matrix_world.translation.copy(), 'doc_head': lambda: darm.matrix_world @ darm.pose.bones['CC_Base_Head'].head,
             'doc_Rhand': lambda: darm.matrix_world @ darm.pose.bones['CC_Base_R_Hand'].head, 'doc_Lhand': lambda: darm.matrix_world @ darm.pose.bones['CC_Base_L_Hand'].head,
             'jake_head': lambda: arm.matrix_world @ arm.pose.bones['CC_Base_Head'].head}
    hist = {k: [] for k in track}; foot_hist = []
    for f in range(F0, F1 + 1):
        sc.frame_set(f); rep['frames'] += 1
        for k, fn in track.items(): hist[k].append(fn())
        if f >= ER0:
            P_ = low_pts(dfeet); zmin = min(p.z for p in P_)
            if zmin < ER_FLOOR - 0.01: flag(f, f'doctor shoe {1000*(zmin-ER_FLOOR):.0f} mm into the floor', 'feet_floor')
            if zmin > ER_FLOOR + 0.01: flag(f, f'doctor shoes float {1000*(zmin-ER_FLOOR):.0f} mm', 'feet_floor')
            for sd in ('L', 'R'):
                fp = darm.matrix_world @ darm.pose.bones[f'CC_Base_{sd}_Foot'].head
                foot_hist.append((f, sd, fp))
        cp = cam.matrix_world.translation
        for nm, objs in (('jake', [o for o in ms if 'Body' in o.name or 'Shirt' in o.name]), ('doctor', [o for o in dms if 'Body' in o.name or 'Shirt' in o.name])):
            if nm == 'doctor' and f < ER0: continue
            dg_ = bpy.context.evaluated_depsgraph_get()
            for o in objs:
                bv = BVHTree.FromObject(o, dg_); n_ = bv.find_nearest(o.matrix_world.inverted() @ cp)
                if n_[0] is not None and n_[3] < 0.02: flag(f, f'camera within 2 cm of {nm} {o.name}', 'camera_inside')
        if f >= fr(10.9):
            dg = bpy.context.evaluated_depsgraph_get()
            bv = _bvh([o for o in ms if 'Body' in o.name])            # world space
            mp = low_pts(mms); worst_in = 0.0; gap = 1e9
            for p in mp[::7]:
                loc, nrm, _, d = bv.find_nearest(p)
                if loc is None or d > 0.3: continue
                sd = d if (p - loc).dot(nrm) >= 0 else -d
                worst_in = min(worst_in, sd); gap = min(gap, sd)
            if worst_in < -0.003: flag(f, f'mouse {1000*worst_in:.0f} mm into his shirt', 'mouse_contact')
            if gap > 0.01: flag(f, f'mouse floats {1000*gap:.0f} mm over his chest', 'mouse_contact')
    for sd in ('L', 'R'):              # sliding: planted foot (low, slow) moving > 1 cm
        fh = [(f, p) for f, s_, p in foot_hist if s_ == sd]
        for (f1, p1), (f2, p2) in zip(fh, fh[1:]):
            if p2.z < ER_FLOOR + 0.12 and p1.z < ER_FLOOR + 0.12:
                d = ((p2 - p1).to_2d()).length
                if d > 0.01: flag(f2, f'doctor {sd} foot slides {1000*d:.0f} mm', 'foot_slide')
    for k, h in hist.items():          # jitter: 2nd difference of position > 2 mm (the camera may accelerate on purpose: limit 6 mm)
        lim = 0.006 if k == 'cam' else 0.002; worst = 0
        for i in range(1, len(h) - 1):
            if k == 'cam' and any(abs(F0 + i - c) <= 1 for c in (C1, C2)): continue      # the two intended jumps (dip through black)
            a_ = (h[i + 1] - 2 * h[i] + h[i - 1]).length; worst = max(worst, a_)
            if a_ > lim: flag(F0 + i, f'jitter {k} {1000*a_:.1f} mm', 'jitter')
        rep.setdefault('jitter_max_mm', {})[k] = round(1000 * worst, 2)
    rep['notes'].append('mouse inside his body 1.25-10.4 s is intended (X-ray story)')
    json.dump(rep, open(os.environ['SCAN'], 'w'), indent=1, default=str)
    print('SCAN frames', rep['frames'], 'flagged', len(rep['flagged']), cnt)
    os._exit(0)
if os.environ.get('STILLS'):
    os.makedirs(OUT, exist_ok=True)
    def shot(name, f, loc=None, tgt=None, lens=None):
        sc.frame_set(f)
        if loc is not None:
            cam.constraints[0].mute = True; cam.animation_data_clear(); cam.data.animation_data_clear()
            S.link(cam) if cam.name not in sc.objects else None
            cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
        sc.render.filepath = f'{OUT}/{name}.png'; bpy.ops.render.render(write_still=True)
    for nm, t in (('a_open', 0.3), ('b_mouth', 1.15), ('c_throat', 1.8), ('d_bath', 2.3), ('d_retch', 3.05), ('d_xray', 3.9), ('e_er', 6.4), ('f_doctor', 7.6), ('g_tube', 8.4), ('h_xray', 9.3), ('i_out', 10.2), ('j_pet', 11.6)):
        if os.environ.get('ONLY') and nm[0] not in os.environ['ONLY']: continue
        shot(nm, fr(t))
    if os.environ.get('HEADCHK'):
        for t in (6.0, 7.2, 8.0):
            f = fr(t); sc.frame_set(f); hd_ = darm.matrix_world @ darm.pose.bones['CC_Base_Head'].head
            shot(f'hc_{f}', f, hd_ + Vector((0.9, 1.6, 0.3)), hd_ + Vector((0.2, 0.3, -0.3)), 28)
    if os.environ.get('DOC'):
        for f in (fr(6.0), fr(7.5), fr(10.2)):
            sc.frame_set(f); bpy.context.view_layer.update()
            rh = rgrip(f); hd_ = darm.matrix_world @ darm.pose.bones['CC_Base_Head'].head
            shot(f'doc_hands_{f}', f, rh + Vector((0.15, 0.55, 0.25)), rh + Vector((0, -0.1, 0)), 30)
            shot(f'doc_body_{f}', f, DOC_AT + Vector((1.9, 0.5, 1.2)), DOC_AT + Vector((0, 0.2, 0.9)), 24)
            shot(f'doc_feet_{f}', f, DOC_AT + Vector((0.9, -1.0, 0.25)), DOC_AT + Vector((0, 0, 0.1)), 30)
    if os.environ.get('BLK'):
        shot('a_blanket', fr(0.4), Vector((BODY_X + 0.3, BODY_Y - 1.6, 1.6)), Vector((BODY_X - 0.1, BODY_Y, 0.6)), 24)
    if os.environ.get('HANDS'):
        for t in (2.55, 2.85, 3.1, 3.6, 4.2):
            shot(f'h_{t}', fr(t), BOWL + Vector((0.9, -0.9, 0.9)), BOWL + Vector((0.25, 0, 0.25)), 22)
            shot(f'h2_{t}', fr(t), BOWL + Vector((0.9, 0.9, 0.9)), BOWL + Vector((0.25, 0, 0.25)), 22)
    if os.environ.get('KMO'):
        sc.frame_set(fr(3.9)); bpy.context.view_layer.update(); print('KMO head@3.0', (sc.frame_set(fr(3.0)), karm.matrix_world @ karm.pose.bones['CC_Base_Head'].head)[1]); sc.frame_set(fr(3.9)); print('KMO mouse', mctrl.matrix_world.translation, 'KSTO', k_org.matrix_world @ KSTO_L, 'head', karm.matrix_world @ karm.pose.bones['CC_Base_Head'].head, 'bowl', BOWL)
    if os.environ.get('MO'):
        sc.frame_set(fr(0.3)); bpy.context.view_layer.update(); print('MOUSE', mctrl.matrix_world.translation, 'P1_0', P1[0], 'surfacegap', (mctrl.matrix_world.translation - surf(mctrl.matrix_world.translation)).dot(FRONT))
        shot('m_top', fr(0.3), mctrl.matrix_world.translation + FRONT * 0.6 + SIDE * 0.15, mctrl.matrix_world.translation, 30)
    if os.environ.get('STO'):
        sc.frame_set(fr(3.0)); print('STO', [round(x, 3) for x in S.bounds([sto])[0]], [round(x, 3) for x in S.bounds([sto])[1]], 'STO_C', STO_C, 'hide', sto.hide_render, sto.hide_viewport, 'CARDIA', CARDIA)
        shot('s_wide', fr(3.0), STO_C + FRONT * 0.7 + SIDE * 0.2, STO_C, 30)
    if os.environ.get('TOP'):
        c0 = Vector((BODY_X, BODY_Y, ER_FLOOR))
        shot('k_er_top', fr(7.0), c0 + Vector((0.01, 0, 6)), c0, 16)
        shot('l_er_side', fr(7.0), c0 + Vector((0.4, -2.0, 1.5)), c0 + Vector((-0.5, 0, 0.8)), 18)
        c1 = Vector((BODY_X, BODY_Y, 0))
        shot('m_liv_side', fr(0.5), c1 + Vector((0.3, -2.6, 1.5)), c1 + Vector((0, 0, 0.6)), 20)
    os._exit(0)
os.makedirs(OUT, exist_ok=True)
for f in range(F0, F1 + 1, int(os.environ.get('STEP', '1'))):
    p = f'{OUT}/f{f:04d}.png'
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
os._exit(0)
