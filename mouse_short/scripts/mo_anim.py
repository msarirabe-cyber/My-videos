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

# ------------------------------------------------------------------ organs (X-ray only)
org = S.coll('organs')
eso_m = S.organ_mat('esophagus', (0.85, 0.35, 0.38), a=0.55); sto_m = S.organ_mat('stomach', (0.9, 0.42, 0.42), a=0.6)
THROAT = depth(MOUTH_IN + DN * 0.07, 0.45)
E_PTS = [MOUTH_IN, THROAT, depth(NECK + DN * 0.03, 0.5), depth(SP2, 0.5), depth(SP1 - DN * 0.06 + L * 0.03, 0.4)]
CARDIA = E_PTS[-1]
eso = S.tube_curve('esophagus', E_PTS, [0.016, 0.017, 0.017, 0.018, 0.02], org, eso_m)
sto = S.stomach(org, (CARDIA, DN, -L, FRONT), sto_m)
STO_C = CARDIA + DN * 0.09 + L * 0.045
# stomach heaves at "throw up" (pivot at the cardia) - scale pulses, then settles
piv_e = S.link(bpy.data.objects.new('sto_pivot', None), org); piv_e.location = CARDIA
sto.parent = piv_e; sto.matrix_parent_inverse = piv_e.matrix_world.inverted()
for t, s in ((2.55, 1.0), (2.8, 1.16), (3.0, 0.94), (3.2, 1.13), (3.42, 0.97), (3.65, 1.0)):
    piv_e.scale = (s, s, s); piv_e.keyframe_insert('scale', frame=fr(t))
for o in (eso, sto):           # organs only exist in the X-ray
    o.hide_render = True; o.keyframe_insert('hide_render', frame=1)
    for t0, t1 in ((1.15, 4.75), (8.3, 10.45)):
        o.hide_render = False; o.keyframe_insert('hide_render', frame=fr(t0))
        o.hide_render = True; o.keyframe_insert('hide_render', frame=fr(t1))

# ------------------------------------------------------------------ ER set, placed so the mattress top is the sofa seat under Jake
er, room, bed, bedm, (blo, bhi, btop) = S.er_room()
bc = (blo + bhi) / 2
# bed long axis = X; his hips go 0.18 m toward the foot from the middle
bed.location += Vector((BODY_X + 0.20 - bc.x, BODY_Y - bc.y, S.SEAT_Z - btop))
bpy.context.view_layer.update()
blo, bhi = S.bounds([bedm]); ER_FLOOR = blo.z
# room around the bed: centre it on the bed, floor level with the bed's wheels
klo, khi = S.bounds([o for o in room.children_recursive if o.type == 'MESH' and 'Main_5m' in o.name] or [o for o in room.children_recursive if o.type == 'MESH'][:1])
room.location += Vector((BODY_X + 0.4 - (klo.x + khi.x) / 2, BODY_Y + 0.1 - (klo.y + khi.y) / 2, ER_FLOOR - klo.z))
bpy.context.view_layer.update()
print('ER floor', ER_FLOOR, 'bed', blo, bhi, 'top', btop)

# ------------------------------------------------------------------ doctor (MJ in scrubs)
droot, darm, dms = load_cc.load(f'{S.ROOT}/assets/characters/cc_cast/mj/source/MJ.fbx', 1.68, (BODY_X - 0.95, BODY_Y - 0.72, ER_FLOOR))
for o in [darm] + list(darm.children_recursive):
    for uc in list(o.users_collection): uc.objects.unlink(o)
    er.objects.link(o)
SCRUB = (0.10, 0.42, 0.45)
for o in dms:
    for s in o.material_slots:
        m = s.material
        if not m or not m.use_nodes: continue
        n = m.name.lower()
        if not any(k in o.name for k in ('Top_', 'Skirt', 'Panties', 'Boot')): continue      # clothes only (her hair is 'model:Mesh')
        b = next((x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None)
        if not b: continue
        lk = b.inputs['Base Color'].links
        if lk: m.node_tree.links.remove(lk[0])
        sh = SCRUB if 'Boot' not in o.name else (0.85, 0.85, 0.85)
        b.inputs['Base Color'].default_value = (*sh, 1)
dseq = mocap.Sequence(fps=FPS)
dseq.add('idle_still', start=0.0, end=6.4)
dseq.add('look_at_device', start=1.0, end=5.6, blend=0.5)
dseq.add('idle_still', start=6.4, end=9.0, blend=0.5)
dres = mocap.apply(darm, dseq, start_frame=1, at=(BODY_X - 0.95, BODY_Y - 0.72), heading=180 - 25, floor_z=ER_FLOOR)
for fc in darm.animation_data.action.fcurves:           # 7-frame smoothing (steady hands)
    kp = fc.keyframe_points
    if len(kp) < 10: continue
    v = np.array([k.co[1] for k in kp]); K = np.array([1, 6, 15, 20, 15, 6, 1], float); K /= K.sum()
    sm = np.convolve(np.pad(v, 3, mode='edge'), K, mode='valid')
    for k, x in zip(kp, sm): k.co[1] = x; k.handle_left[1] = x; k.handle_right[1] = x
    fc.update()
def dpos(name, f): sc.frame_set(f); return darm.matrix_world @ darm.pose.bones[name].head
# she looks at his mouth
mt = S.link(bpy.data.objects.new('mouth_tgt', None), er); mt.location = MOUTH
def axis_toward(rig, bone, fwd):
    M_ = (rig.matrix_world @ rig.pose.bones[bone].matrix).to_3x3().normalized()
    ax = {'TRACK_X': M_.col[0], 'TRACK_NEGATIVE_X': -M_.col[0], 'TRACK_Y': M_.col[1], 'TRACK_NEGATIVE_Y': -M_.col[1], 'TRACK_Z': M_.col[2], 'TRACK_NEGATIVE_Z': -M_.col[2]}
    return max(ax, key=lambda k: ax[k].dot(fwd))
sc.frame_set(fr(7.5))
DFWD = (MOUTH - dpos('CC_Base_Head', fr(7.5))).normalized()
for e in ('CC_Base_L_Eye', 'CC_Base_R_Eye'):
    c = darm.pose.bones[e].constraints.new('DAMPED_TRACK'); c.target = mt; c.track_axis = axis_toward(darm, e, DFWD); c.influence = 0.8
dh = darm.pose.bones['CC_Base_Head']; c = dh.constraints.new('DAMPED_TRACK'); c.target = mt; c.track_axis = axis_toward(darm, 'CC_Base_Head', DFWD); c.influence = 0.3

# ------------------------------------------------------------------ endoscope tube: hand -> arc -> mouth -> throat -> stomach
HAND = 'CC_Base_R_Hand'
hand_e = S.link(bpy.data.objects.new('tube_hand', None), er)
cc = hand_e.constraints.new('CHILD_OF'); cc.target = darm; cc.subtarget = HAND
sc.frame_set(fr(7.0)); bpy.context.view_layer.update()
hm = darm.matrix_world @ darm.pose.bones[HAND].matrix
hand_e.location = (0, 0, 0)
cc.inverse_matrix = Matrix.Identity(4)
# palm centre: 8 cm along the hand bone
hand_e.location = (0, 0.08, 0)
HP = dpos(HAND, fr(7.0)) + (hm.to_3x3() @ Vector((0, 0.08, 0)))
ARC = (HP + MOUTH) / 2 + FRONT * 0.18
T_PTS = [HP, ARC, MOUTH + FRONT * 0.04, MOUTH_IN] + E_PTS[1:] + [STO_C]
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
tcu.bevel_factor_mapping_start = tcu.bevel_factor_mapping_end = 'SPLINE'
hk = tube.modifiers.new('hand', 'HOOK'); hk.object = hand_e
sc.frame_set(fr(7.0)); bpy.context.view_layer.update()
hk.matrix_inverse = hand_e.matrix_world.inverted(); hk.center = HP
hk.vertex_indices_set(list(range(0, 4))); hk.falloff_type = 'SMOOTH'; hk.falloff_radius = 0.0; hk.strength = 1.0
hk2 = tube.modifiers.new('hand2', 'HOOK'); hk2.object = hand_e; hk2.matrix_inverse = hand_e.matrix_world.inverted()
hk2.vertex_indices_set(list(range(4, 10))); hk2.strength = 0.5
# hook only the first 8 points (the part in her hand follows it)
tube_lens = np.cumsum([0] + [(TP[i + 1] - TP[i]).length for i in range(len(TP) - 1)]); TL = tube_lens[-1]
def frac_at(p):           # tube fraction of the point closest to p
    i = int(np.argmin([(q - p).length for q in TP])); return tube_lens[i] / TL
F_MOUTH, F_STO = frac_at(MOUTH), 1.0
key_t = [(6.6, 0.12), (7.6, 0.2), (8.45, F_MOUTH), (9.35, F_STO), (9.6, F_STO), (10.15, F_MOUTH - 0.01), (10.45, F_MOUTH - 0.05), (11.2, 0.14)]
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

# ------------------------------------------------------------------ mouse
mc = S.coll('mouse_c')
mctrl, marm, mms, macts = S.mouse(mc, length=0.075)
ad = marm.animation_data; ad.action = None
def strip(act, f0, f1, scale=1.0):
    tr = ad.nla_tracks.new(); s = tr.strips.new(act.name, int(f0), act)
    n = act.frame_range[1] - act.frame_range[0]; s.scale = scale
    s.repeat = max(1.0, (f1 - f0) / (n * scale)); s.blend_in = s.blend_out = 3; return s
strip(macts['run'], 1, fr(2.0), 0.9)                       # scurries in
strip(macts['idol'], fr(2.0), fr(9.6))                     # sits curled in the stomach
strip(macts['idol'], fr(9.6), END + 5)                     # clings to the tube, then sits on his chest
# every frame keyed from sampled paths (no constraints): path 1 = up his chest, over the chin, into the mouth,
# down the esophagus into the stomach; then it clings behind the tube tip on the way out; then hops onto his chest.
P1 = [surf(SP1 + DN * 0.02 - L * 0.06) + FRONT * 0.006, surf(SP2 - L * 0.02) + FRONT * 0.006, surf(NECK - DN * 0.02) + FRONT * 0.01,
      surf(MOUTH_IN + DN * 0.05) + FRONT * 0.01, MOUTH + FRONT * 0.01, MOUTH_IN] + E_PTS[1:] + [STO_C]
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
M1 = [(0.0, 0.0), (0.9, mfrac(P1[3])), (1.3, mfrac(MOUTH_IN)), (2.15, 1.0), (2.7, 1.0), (2.85, 0.955), (3.05, 0.995), (3.25, 0.96), (3.5, 1.0)]
TPc = tube_lens
M2 = [(t, v - 0.012) for t, v in key_t[3:7]]
CHEST = surf(SP2 + DN * 0.04) + FRONT * 0.004
def q_from(fwd, up):          # mouse nose = -Y along fwd, back = +Z along up
    fwd = fwd.normalized(); up = (up - fwd * up.dot(fwd)).normalized()
    x = (-fwd).cross(up); return Matrix((x, -fwd, up)).transposed().to_quaternion()
mctrl.rotation_mode = 'QUATERNION'
T_OUT = fr(10.45); T_SIT = fr(10.85)
for f in range(1, END + 1):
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
    mctrl.location = p; mctrl.rotation_quaternion = q
    mctrl.keyframe_insert('location', frame=f); mctrl.keyframe_insert('rotation_quaternion', frame=f)
for fc in mctrl.animation_data.action.fcurves:
    for k in fc.keyframe_points: k.interpolation = 'LINEAR'
strip(macts['jump'], T_OUT, T_SIT)

# ------------------------------------------------------------------ faces
keys = sorted({k.name for o in ms if o.data.shape_keys for k in o.data.shape_keys.key_blocks[1:]})
def face_at(t, vals): load_cc.face(ms, {k: vals.get(k, 0.0) for k in keys}, frame=fr(t))
# (expression sheet: mouse_short/stills/expressions.png - Eye_Blink + Blink_L/R at 0.6 each closes the eyes fully)
CLOSED = {'Eye_Blink': 0.6, 'Eye_Blink_L': 0.6, 'Eye_Blink_R': 0.6}
SLEEP = dict(CLOSED, Mouth_Open=0.5, Mouth_Lips_Part=0.3)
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
dtg = S.link(bpy.data.objects.new('doc_face', None), er)
dcc = dtg.constraints.new('CHILD_OF'); dcc.target = darm; dcc.subtarget = 'CC_Base_Head'; dcc.inverse_matrix = Matrix.Identity(4)
for e in ('CC_Base_L_Eye', 'CC_Base_R_Eye'):
    sc.frame_set(1); ax_ = axis_toward(arm, e, FRONT)
    c1 = arm.pose.bones[e].constraints.new('DAMPED_TRACK'); c1.target = dtg; c1.track_axis = ax_
    c2 = arm.pose.bones[e].constraints.new('DAMPED_TRACK'); c2.target = mctrl; c2.track_axis = ax_
    for c_, ks in ((c1, ((1, 0), (fr(5.0), 0), (fr(5.4), 0.5), (fr(10.4), 0.5), (fr(10.6), 0))), (c2, ((1, 0), (fr(10.4), 0), (fr(10.75), 0.6)))):
        for f, v in ks: c_.influence = v; c_.keyframe_insert('influence', frame=f)
hb = arm.pose.bones['CC_Base_Head']
Mh = (arm.matrix_world @ hb.matrix).to_3x3().normalized()
hax = {'TRACK_Y': Mh.col[1], 'TRACK_NEGATIVE_Y': -Mh.col[1], 'TRACK_Z': Mh.col[2], 'TRACK_NEGATIVE_Z': -Mh.col[2]}
hk_ = max(hax, key=lambda k: hax[k].dot(FRONT))
ch = hb.constraints.new('DAMPED_TRACK'); ch.target = mctrl; ch.track_axis = hk_
for f, v in ((1, 0), (fr(10.5), 0), (fr(11.0), 0.25)): ch.influence = v; ch.keyframe_insert('influence', frame=f)

# ------------------------------------------------------------------ X-ray + darkness keys
S.xray_setup(ms, ctl, 'xray')
key_prop(ctl, 'xray', [(1.05, 0.0), (1.45, 1.0), (4.7, 1.0), (5.05, 0.0), (8.25, 0.0), (8.6, 1.0), (10.05, 1.0), (10.4, 0.0)])
key_prop(ctl, 'dark', [(1.05, 0.0), (1.45, 1.0), (4.7, 1.0), (5.05, 0.0), (8.25, 0.0), (8.6, 1.0), (10.05, 1.0), (10.4, 0.0)])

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
for lt in LIV + ERL:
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
KEEP = {'tube', 'tube_tip', 'tip_cap', 'tube_hand', 'mouth_tgt', 'doc_face'}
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
            for k in fc.keyframe_points: k.interpolation = 'BEZIER'; k.easing = 'AUTO'
    return tgt
def mpos(t):
    sc.frame_set(fr(t)); bpy.context.view_layer.update(); return mctrl.matrix_world.translation.copy()
SIDE = Vector((0, -1, 0))                       # camera side (in front of the sofa)
DOC = dpos('CC_Base_Head', fr(7.2)); DHAND = dpos(HAND, fr(7.8))
CAMK = [
    (-8, MOUTH + FRONT * 0.24 + SIDE * 0.42 + DN * 0.16, (mpos(0) * 0.5 + MOUTH * 0.5), 24),
    (1, MOUTH + FRONT * 0.22 + SIDE * 0.38 + DN * 0.14, (mpos(0) * 0.5 + MOUTH * 0.5), 24),        # tight on his sleeping face, the mouse already running up his chest
    (fr(1.0), MOUTH + FRONT * 0.17 + SIDE * 0.27 + DN * 0.07, (mpos(1.0) + MOUTH) / 2, 26),          # push in as it reaches his mouth
    (fr(1.7), THROAT + FRONT * 0.30 + SIDE * 0.17, (MOUTH_IN + SP2) / 2, 26),                          # X-ray: follow it down the throat
    (fr(2.4), STO_C + FRONT * 0.34 + SIDE * 0.16 - DN * 0.04, STO_C, 28),                              # to the stomach
    (fr(3.6), STO_C + FRONT * 0.29 + SIDE * 0.10 + DN * 0.12 + L * 0.05, STO_C, 30),                   # slow orbit while it heaves
    (fr(4.4), STO_C + FRONT * 0.27 + DN * 0.15 + L * 0.08, STO_C, 30),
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
if os.environ.get('STILLS'):
    os.makedirs(OUT, exist_ok=True)
    def shot(name, f, loc=None, tgt=None, lens=None):
        sc.frame_set(f)
        if loc is not None:
            cam.constraints[0].mute = True; cam.animation_data_clear(); cam.data.animation_data_clear()
            S.link(cam) if cam.name not in sc.objects else None
            cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
        sc.render.filepath = f'{OUT}/{name}.png'; bpy.ops.render.render(write_still=True)
    for nm, t in (('a_open', 0.3), ('b_mouth', 1.1), ('c_throat', 1.8), ('d_stomach', 3.0), ('e_er', 6.4), ('f_doctor', 7.6), ('g_tube', 8.4), ('h_xray', 9.3), ('i_out', 10.2), ('j_pet', 11.6)):
        if os.environ.get('ONLY') and nm[0] not in os.environ['ONLY']: continue
        shot(nm, fr(t))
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
