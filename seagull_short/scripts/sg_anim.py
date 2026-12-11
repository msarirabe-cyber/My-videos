"""Seagull short - animation + render.  usage:
  python sg_anim.py -- beach|jungle FIRST LAST OUTDIR [W H SAMPLES]
Timeline 24 fps, voice starts at frame 1.  beach = frames 1-180, jungle = frames 168-302 (dissolve 172-177 in post).
Words (seagull_words.json): seagull 0.3 | picnic/beach 1.2-2.3 | don't chase it away 2.5-3.5 | rather look it dead in the eye 3.6-5.6 |
this will scare it away 5.7-7.1 | because in the wild 7.3-8.2 | a stare down means one thing 8.3-9.9 | a predator 10.3-11.0"""
import bpy, sys, os, math
sys.path[:0] = ['/home/user/My-videos/mocap', '/home/user/My-videos/assets/characters/cc_cast', '/home/user/My-videos/seagull_short/scripts']
import mocap, load_cc, sg_set as S
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:]
MODE, F0, F1, OUT = a[0], int(a[1]), int(a[2]), a[3]
W, H, SAMP = (int(a[4]), int(a[5]), int(a[6])) if len(a) > 6 else (720, 1280, 24)
FPS = 24
def fr(t): return int(round(t * FPS)) + 1
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
cam, sun = S.render_setup(W, H, SAMP)
sc.frame_start, sc.frame_end = F0, F1

def key_cam(keys):
    """keys: (frame, loc, target, lens) - camera location/rotation keyed, Bezier eased (lands soft)"""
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

def key_path(obj, keys):
    for f, loc in keys:
        obj.location = loc; obj.keyframe_insert('location', frame=f)

if MODE == 'beach':
    S.world('secluded_beach', 1.0, rot=4.71); S.ground('coast_sand_01', tint=(1.0, 0.95, 0.85), shore=6); S.sea()
    sun.rotation_euler = (math.radians(55), 0, math.radians(160))
    fill = S.link(bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'AREA'))); fill.data.energy = 250; fill.data.size = 3
    fill.location = (1.5, -3.5, 2.0); fill.rotation_euler = (Vector((0, 0.3, 0.7)) - fill.location).to_track_quat('-Z', 'Y').to_euler()
    S.blanket((0, 0)); S.basket((-0.95, 0.6), rot=0.3)
    box, fries = S.fries((0.25, -0.3), rot=-0.2)
    gull, garm = S.gull(at=(3.0, -3.0, 2.6), heading=-10)
    # Jake, shirtless in board shorts, sitting on the blanket (CMU 82_05 sitting on the ground, slowed to a calm idle)
    root, arm, ms = load_cc.load(f'{S.ROOT}/assets/characters/cc_cast/jake/source/Jake.fbx', 1.78, (0, 0.45, 0))
    load_cc.swimwear(arm, ms)
    seq = mocap.Sequence(fps=FPS); seq.add('sit_ground', start=0.0, end=1.6, speed=0.2)
    res = mocap.apply(arm, seq, start_frame=1, at=(0, 0.45), heading=0, floor_z=0.02)
    slab = mocap._cube('sand_slab', (0, 0.4, -0.146), (3.0, 3.0, 0.3), 0.0)   # top at 4 mm (blanket/sand): the leaning right hand stays ON it
    sol = [m for o in arm.children_recursive if o.type == 'MESH' for m in o.modifiers if m.type == 'SOLIDIFY']
    for m in sol: m.show_viewport = False                  # vertex counts must match the rest mesh while fixing
    mocap.fix_hands(arm, res, [slab], passes=3); bpy.data.objects.remove(slab)
    for m in sol: m.show_viewport = True
    import numpy as np                       # the slowed clip steps every 4 frames: smooth every curve (9-frame window)
    for fc in arm.animation_data.action.fcurves:
        kp = fc.keyframe_points
        if len(kp) < 10: continue
        v = np.array([k.co[1] for k in kp]); w = np.ones(9) / 9
        sm = np.convolve(np.pad(v, 4, mode='edge'), w, mode='valid')
        for k, x in zip(kp, sm): k.co[1] = x; k.handle_left[1] = x; k.handle_right[1] = x
        fc.update()
    # "don't chase it away": he shoos the gull - CMU 143_25 (waving, both arms up wide) on the ARM bones only, blended over the sitting clip
    tmp = arm.copy(); tmp.data = arm.data.copy(); sc.collection.objects.link(tmp); tmp.animation_data_clear()
    wseq = mocap.Sequence(fps=FPS); wseq.add('wave', start=2.9, end=4.1, speed=1.0)
    wres = mocap.apply(tmp, wseq, start_frame=fr(2.45), at=(0, 0.45), heading=0, plant_feet=False)
    ARMB = ('Clavicle', 'Upperarm', 'Forearm', 'Hand')
    S0, S1 = fr(2.45), wres.frames[1]
    from mathutils import Quaternion
    BL = {}
    for f in range(S0, S1 + 1):
        u = min(1.0, (f - S0) / 14.0, (S1 - f) / 12.0); w = u * u * (3 - 2 * u)      # ease in 0.6 s, out 0.5 s
        sc.frame_set(f)
        for pb in arm.pose.bones:
            if not any(k in pb.name for k in ARMB) or 'Twist' in pb.name: continue
            qa = pb.rotation_quaternion.copy(); qb = tmp.pose.bones[pb.name].rotation_quaternion.copy()
            if qa.dot(qb) < 0: qb.negate()                                   # same hemisphere, no flip
            BL.setdefault(pb.name, []).append(qa.slerp(qb, w))
    K = np.array([1, 6, 15, 20, 15, 6, 1], float); K /= K.sum()                       # 7-frame smoothing of the clip's hand flicks
    for nm, qs in BL.items():
        A = np.array([tuple(q) for q in qs])
        for i in range(1, len(A)):
            if np.dot(A[i], A[i - 1]) < 0: A[i] = -A[i]
        Sm = np.array([np.convolve(np.pad(A[:, c], 3, mode='edge'), K, mode='valid') for c in range(4)]).T
        pb = arm.pose.bones[nm]
        for i, q in enumerate(Sm):
            pb.rotation_quaternion = Quaternion(q).normalized(); pb.keyframe_insert('rotation_quaternion', frame=S0 + i)
    bpy.data.objects.remove(tmp)
    sc.frame_set(1)
    head0 = arm.matrix_world @ arm.pose.bones['CC_Base_Head'].head
    # gull flight: glides in from high right, hovers over the fries facing Jake, flinches at "scare", flies off up-left
    HOV = Vector((-0.1, -1.25, 0.85))
    key_path(gull, [(1, (1.7, -2.3, 1.9)), (fr(0.9), (0.9, -1.4, 1.25)), (fr(1.6), (0.45, -0.7, 0.85)),     # flies straight at him
                    (fr(2.1), (0.05, -0.55, 0.8)), (fr(2.5), (-0.3, -0.8, 0.85)),                          # circles over the fries
                    (fr(3.0), (-0.55, -1.25, 1.3)), (fr(3.5), (-0.2, -1.55, 1.05)),                        # darts back from his arms, comes round
                    (fr(4.0), HOV + Vector((0.1, 0, 0.03))), (fr(4.6), HOV + Vector((-0.1, -0.03, -0.03))),
                    (fr(5.2), HOV + Vector((0.08, 0.02, 0.04))), (fr(5.9), HOV),
                    (fr(6.25), HOV + Vector((0.15, -0.45, 0.25))),                                         # flinches back
                    (fr(7.0), (1.4, -2.6, 2.4)), (fr(7.6), (2.6, -4.2, 3.6))])
    jt = S.link(bpy.data.objects.new('jake_head_tgt', None)); jt.location = (0, 0.4, 0.8)
    lt = gull.constraints.new('LOCKED_TRACK'); lt.target = jt; lt.track_axis = 'TRACK_NEGATIVE_Y'; lt.lock_axis = 'LOCK_Z'   # beak (-Y of the control) toward him
    lt.influence = 1.0; lt.keyframe_insert('influence', frame=fr(6.05)); lt.influence = 0.0; lt.keyframe_insert('influence', frame=fr(6.5))
    gull.rotation_euler[2] = math.radians(45); gull.keyframe_insert('rotation_euler', index=2, frame=1)
    gull.rotation_euler[2] = math.radians(45); gull.keyframe_insert('rotation_euler', index=2, frame=fr(6.5))   # beak along its flight away
    gh = S.link(bpy.data.objects.new('gull_head', None)); gh.parent = gull; gh.location = (0, 1.0, 0.1)   # look-at target on the gull's head
    # eyes on the gull the whole time (the stare), head pose stays mocap
    hb = arm.pose.bones['CC_Base_Head']; Mh = (arm.matrix_world @ hb.matrix).to_3x3().normalized()
    hax = {'TRACK_Y': Mh.col[1], 'TRACK_NEGATIVE_Y': -Mh.col[1], 'TRACK_Z': Mh.col[2], 'TRACK_NEGATIVE_Z': -Mh.col[2]}
    hk = max(hax, key=lambda k: hax[k].dot(Vector((0, -1, 0))))
    c = hb.constraints.new('DAMPED_TRACK'); c.target = gh; c.track_axis = hk; c.influence = 0.3   # small head turn toward the gull
    for e in ('CC_Base_L_Eye', 'CC_Base_R_Eye'):
        c = arm.pose.bones[e].constraints.new('DAMPED_TRACK'); c.target = gh; c.track_axis = 'TRACK_NEGATIVE_Y'
        c.influence = 1.0; c.keyframe_insert('influence', frame=fr(6.6)); c.influence = 0.7; c.keyframe_insert('influence', frame=fr(7.1))   # eyes stay inside limits as it flies far off
    # face: neutral -> annoyed (gull arrives) -> hard stare (no blinking) -> small satisfied smile
    keys = sorted({k.name for o in ms if o.data.shape_keys for k in o.data.shape_keys.key_blocks[1:]})
    ANN = {'Brow_Drop_L': 0.8, 'Brow_Drop_R': 0.8, 'Mouth_Frown_L': 0.8, 'Mouth_Frown_R': 0.8, 'Nose_Scrunch': 0.4}
    STARE = {'Brow_Drop_L': 1.0, 'Brow_Drop_R': 1.0, 'Eye_Squint_L': 0.8, 'Eye_Squint_R': 0.8, 'Mouth_Lips_Tight': 0.8}
    SMILE = {'Mouth_Smile_L': 0.6, 'Mouth_Smile_R': 0.6, 'Cheek_Raise_L': 0.3, 'Cheek_Raise_R': 0.3}
    def face_at(t, vals):
        load_cc.face(ms, {k: vals.get(k, 0.0) for k in keys}, frame=fr(t))
    for t, v in ((0, {}), (1.3, {}), (1.8, ANN), (3.5, ANN), (4.0, STARE), (6.3, STARE), (6.8, SMILE), (8.0, SMILE)):
        face_at(t, v)
    for t in (0.7, 2.9):                                     # blinks (none during the stare)
        for dt, v in ((0, 0.0), (2, 1.0), (4, 0.0)):
            load_cc.face(ms, {'Eye_Blink': v}, frame=fr(t) + dt)
    def gpos(t):
        f = fr(t); return Vector([next(fc for fc in gull.animation_data.action.fcurves if fc.data_path == 'location' and fc.array_index == i).evaluate(f) for i in range(3)])
    hd = head0
    EM = (Vector((0, 0.24, 0.776)) + HOV) / 2                 # between his eyes and the gull's eyes
    key_cam([
        (-10, gpos(0) + Vector((1.5, -2.6, 2.5)), (gpos(0) * 0.6 + hd * 0.4), 22),               # (before frame 1: already moving at frame 1)
        (1, gpos(0) + Vector((0.9, -1.7, 1.7)), (gpos(0) * 0.6 + hd * 0.4), 24),               # high over the beach, looking down on the gull
        (fr(0.6), gpos(0.6) + Vector((0.25, -0.85, 0.45)), (gpos(0.6) + hd) / 2, 26),          # dives in behind it, chasing it at him
        (fr(1.15), gpos(1.15) + Vector((1.15, -0.55, 0.25)), (gpos(1.15) + hd) / 2, 28),       # swings round its right side
        (fr(1.6), gpos(1.6) + Vector((1.45, -1.25, 0.3)), (gpos(1.6) + hd) / 2, 28),           # and out, gull + him in profile
        (fr(2.0), Vector((1.9, -3.0, 1.1)), Vector((0.1, -0.3, 0.6)), 28),                      # pull back: picnic on the beach
        (fr(2.7), Vector((1.9, -3.2, 1.15)), Vector((-0.1, -0.6, 0.9)), 28),                  # he shoos it: him + gull
        (fr(3.6), Vector((2.9, -2.5, 1.1)), Vector((0.0, -0.6, 0.85)), 26),                      # orbit round to the right as it comes back
        (fr(3.95), EM + Vector((2.8, -0.45, 0.2)), EM + Vector((0, 0.1, 0)), 24),                                    # round to the side: his face and the gull's face
        (fr(5.4), EM + Vector((2.45, 0.05, 0.08)), EM + Vector((0, 0.14, 0)), 26),             # creep in on the stare-down (dotted eyeline added in post)
        (fr(6.1), hd + Vector((0.5, 0.1, 0.3)), HOV, 38),                                    # his eyeline onto the gull (scare)
        (fr(6.9), hd + Vector((0.6, 0.1, 0.4)), gpos(6.9), 32),                                 # follow it away
        (fr(7.5), hd + Vector((0.9, 0.0, 0.7)), gpos(7.5), 30),
    ])
    sc.frame_set(1)
else:
    S.world('mossy_forest', 1.0); S.ground('forest_leaves_02', scale=10)
    sun.data.energy = 1.5
    pan, parm, pms = S.panther(at=(0, 0, 0), heading=0)
    # panther clip from its frame 150: walks -> crouches into a stalk; it faces -Y (the camera side)
    act = parm.animation_data.action
    OFF = 10                  # clip frame = timeline + 10: the jaw opens on "predator" (f248)
    for o in [parm] + pms:
        if o.animation_data and o.animation_data.action:
            for fc in o.animation_data.action.fcurves:
                for k in fc.keyframe_points: k.co[0] -= OFF; k.handle_left[0] -= OFF; k.handle_right[0] -= OFF
    # keep the lowest paw on the ground every frame (the clip's root drifts a few cm up/down)
    import numpy as np
    dg = bpy.context.evaluated_depsgraph_get(); zs = []
    for f in range(160, 311):
        sc.frame_set(f); pc = parm.matrix_world @ parm.pose.bones['Bip001 Pelvis'].head; z = 1e9
        for o in pms:
            oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = oe.matrix_world
            z = min([z] + [(mw @ v.co).z for v in me.vertices if ((mw @ v.co) - pc).length < 3.0]); oe.to_mesh_clear()
        zs.append(z)
    zs = np.convolve(np.pad(np.array(zs), 1, mode='edge'), np.ones(3) / 3, mode='valid')
    for i, f in enumerate(range(160, 311)):
        pan.location.z = -zs[i]; pan.keyframe_insert('location', index=2, frame=f)
    def phead(f):
        sc.frame_set(f); return parm.matrix_world @ parm.pose.bones['Bip001 Head'].head
    def ppel(f):
        sc.frame_set(f); return parm.matrix_world @ parm.pose.bones['Bip001 Pelvis'].head
    h1, h2, h3, h4 = phead(168), phead(fr(8.4)), phead(fr(10.3)), phead(302)
    p1 = ppel(168)
    key_cam([
        (168, (p1 + h1) / 2 + Vector((3.2, -1.2, 0.35)), (p1 + h1) / 2, 35),                    # in the wild: side tracking, low
        (fr(7.8), (p1 + h1) / 2 + Vector((2.6, -2.0, 0.3)), (ppel(fr(7.8)) + phead(fr(7.8))) / 2, 35),
        (fr(8.6), h2 + Vector((0.35, -1.6, 0.0)), h2, 42),                                      # glide round to its face: the stare
        (fr(9.8), h2 + Vector((0.2, -1.2, -0.05)), h2, 45),
        (fr(10.5), h3 + Vector((0.12, -0.75, -0.08)), h3 + Vector((0, 0, 0.02)), 55),           # predator: push in, low angle
        (302, h4 + Vector((0.05, -0.55, -0.06)), h4 + Vector((0, 0, 0.02)), 60),                # ending creep-in
    ])

if os.environ.get('EYES') and MODE == 'beach':
    import json
    from bpy_extras.object_utils import world_to_camera_view
    ga = [o for o in gull.children_recursive if o.type == 'ARMATURE'][0]; out = {}
    for f in range(F0, F1 + 1):
        sc.frame_set(f)
        je = sum((arm.matrix_world @ arm.pose.bones[e].head for e in ('CC_Base_L_Eye', 'CC_Base_R_Eye')), Vector()) / 2
        fw = -(gull.matrix_world.to_3x3() @ Vector((0, 1, 0))).normalized()   # beak direction
        ge = ga.matrix_world @ ga.pose.bones['Bone.011_4'].head - fw * 0.045 + Vector((0, 0, 0.03))   # its eye, just behind the beak
        out[f] = [list(world_to_camera_view(sc, cam, p))[:3] for p in (je, ge)]
    json.dump(out, open(os.environ['EYES'], 'w')); os._exit(0)
if os.environ.get('SCAN'):
    import json, numpy as np
    from mathutils.bvhtree import BVHTree
    rep = {'mode': MODE, 'frames': 0, 'flagged': [], 'checks': {}}
    cnt = rep['checks']
    def flag(f, msg, key): rep['flagged'].append([f, msg]); cnt[key] = cnt.get(key, 0) + 1
    def bvh_of(objs):
        dg = bpy.context.evaluated_depsgraph_get(); vs, ps = [], []
        for o in objs:
            oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = oe.matrix_world; n = len(vs)
            vs += [mw @ v.co for v in me.vertices]; ps += [tuple(n + i for i in p.vertices) for p in me.polygons]; oe.to_mesh_clear()
        return BVHTree.FromPolygons(vs, ps), vs
    if MODE == 'beach':
        props = [o for o in bpy.data.objects if o.type == 'MESH' and (o.name.startswith(('blanket', 'basket', 'fries_box')))]
        mc = mocap.check(arm, res, obstacles=props, every=1, verbose=False)
        rep['mocap'] = {'self': {k: len(v) for k, v in mc['self'].items()}, 'joints': {k: len(v) for k, v in mc['joints'].items()},
                        'floor': len(mc['floor']), 'floor_list': mc['floor'], 'props': {k: len(v) for k, v in mc['props'].items()}, 'slide_cm': mc['slide_cm']}
        for k, v in mc['joints'].items():
            if len(v): flag(v[0], f'joint limit {k}', 'joints')
        for k, v in mc['self'].items():
            if len(v): flag(v[0], f'self intersection {k}', 'self')
        if len(mc['floor']): flag(mc['floor'][0], 'floor', 'floor')
        for k, v in mc['props'].items():
            if len(v): flag(v[0], f'body through {k}', 'props')
        gms = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and o.find_armature() == garm]
        body = [o for o in ms if not o.hide_render]
        P = {b: [] for b in ('CC_Base_Head', 'CC_Base_L_Hand', 'CC_Base_R_Hand', 'CC_Base_Spine02')}
        for f in range(F0, F1 + 1):
            sc.frame_set(f)
            tb, _ = bvh_of(body); tg, gv = bvh_of(gms); tp, _ = bvh_of(props)
            if tb.overlap(tg): flag(f, 'gull touches Jake', 'gull_jake')
            if tg.overlap(tp): flag(f, 'gull touches props', 'gull_props')
            if min(v.z for v in gv) < 0.02: flag(f, 'gull below/at sand', 'gull_floor')
            cl = cam.matrix_world.translation
            for nm, tr in (('Jake', tb), ('gull', tg), ('props', tp)):
                n = tr.find_nearest(cl)
                if n[0] is not None and n[3] < 0.03: flag(f, f'camera inside {nm}', 'camera_inside')
            for e in ('CC_Base_L_Eye', 'CC_Base_R_Eye'):
                pb = arm.pose.bones[e]; rest = (arm.matrix_world @ pb.bone.matrix_local).to_3x3() if False else None
                ang = math.degrees(pb.matrix.to_quaternion().rotation_difference((arm.pose.bones[e].parent.matrix @ (pb.parent.bone.matrix_local.inverted() @ pb.bone.matrix_local)).to_quaternion()).angle)
                if ang > 35: flag(f, f'{e} turned {ang:.0f} deg', 'eye_limit')
            for b in P: P[b].append(np.array(arm.matrix_world @ arm.pose.bones[b].head))
            rep['frames'] += 1
        for b, xs in P.items():
            a = np.linalg.norm(np.diff(np.array(xs), 2, axis=0), axis=1) * 1000
            win = set(range(S0 - F0 - 2, S1 - F0 + 1)) if 'Hand' in b else set()
            # inside the intentional fast shoo the hands really accelerate; frame-to-frame jitter there shows as the
            # acceleration flipping direction every frame - count only those frames
            D2 = np.diff(np.array(xs), 2, axis=0)
            flip = [i for i in win if 0 < i < len(D2) - 1 and np.dot(D2[i], D2[i - 1]) < 0 and np.dot(D2[i], D2[i + 1]) < 0 and a[i] > 20]
            if win: rep.setdefault('shoo_flip_frames', {})[b] = [F0 + i + 1 for i in flip]
            a = np.array([(a[i] if i in flip else 0.0) if i in win else a[i] for i in range(len(a))])
            bad = np.nonzero(a > 2.0)[0]
            rep.setdefault('jitter_mm_max', {})[b] = round(float(a.max()), 2)
            for i in bad: flag(F0 + i + 1, f'jitter {b} {a[i]:.1f} mm', 'jitter')
        lo, hi = S.bounds(body); rep['jake_seated_height_m'] = round(hi.z - lo.z, 3)
    else:
        for f in range(F0, F1 + 1):
            sc.frame_set(f)
            tp, pv = bvh_of(pms); pc = parm.matrix_world @ parm.pose.bones['Bip001 Pelvis'].head
            zmin = min(v.z for v in pv if (v - pc).length < 3.0)   # the model has a few stray far-off vertices (not visible)
            if zmin < -0.03: flag(f, f'panther sinks {zmin:.3f}', 'panther_floor')
            if zmin > 0.03: flag(f, f'panther floats {zmin:.3f}', 'panther_floor')
            n = tp.find_nearest(cam.matrix_world.translation)
            if n[0] is not None and n[3] < 0.05: flag(f, 'camera inside panther', 'camera_inside')
            rep['frames'] += 1
    json.dump(rep, open(os.environ['SCAN'], 'w'), indent=1, default=float)
    print('SCAN', MODE, 'frames', rep['frames'], 'flagged', len(rep['flagged']), cnt)
    os._exit(0)
os.makedirs(OUT, exist_ok=True)
for f in range(F0, F1 + 1, int(os.environ.get("STEP", "1"))):
    p = f'{OUT}/f{f:04d}.png'
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
os._exit(0)
