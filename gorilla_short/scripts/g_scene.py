"""Gorilla short - builds the animated scene (24 fps, voice starts at frame 1, LAST = 372 = 15.5 s).
Word times: gorilla_words.json (align_words.py). Beats:
 gorilla charges 0.0-1.49 | don't run 1.65-2.44 | rather 2.80 | crouch down low 3.43-4.33 | look at the ground 4.52-5.33 |
 stay still 5.44-6.35 | then make a deep burp sound 6.81-8.68 | in gorilla, that means I'm calm, I'm no threat 9.18-10.99 |
 and if it burps back 11.35-12.22 | congratulations, you're friends now 12.39-13.78
usage: import g_scene; S = g_scene.build(W, H, SAMPLES)"""
import bpy, sys, os, math
sys.path[:0] = ['/home/user/My-videos/mocap', '/home/user/My-videos/assets/characters/cc_cast',
                '/home/user/My-videos/seagull_short/scripts', '/home/user/My-videos/panther_short/scripts',
                '/home/user/My-videos/gorilla_short/scripts']
import numpy as np
import mocap, load_cc, sg_set as SG, g_set as G
from mathutils import Vector, Euler

FPS = 24; LAST = 372
WAVE_CLIP = os.environ.get('WAVE_CLIP', 'wave_hello'); WAVE_T = (float(os.environ.get('WAVE_T0', 0.0)),)
GORILLA_AIRBORNE = range(1, 47)   # the charge (0-1.9 s): a real run has moments with both feet off the ground
def fr(t): return int(round(t * FPS)) + 1
CC = '/home/user/My-videos/assets/characters/cc_cast'
TURN = (25.0, 12.0, 0.0)           # heading corrections (deg, + = left) so he keeps facing the gorilla
GOR_STOP = Vector((0.0, -2.3, 0.0))     # where the gorilla skids to a stop, facing +Y (toward Jake)

def smooth_action(arm, win=5):
    K = np.ones(win) / win; h = win // 2
    for fc in arm.animation_data.action.fcurves:
        kp = fc.keyframe_points
        if len(kp) < win * 2 or 'location' in fc.data_path and 'Hip' in fc.data_path: continue
        v = np.array([k.co[1] for k in kp]); sm = np.convolve(np.pad(v, h, mode='edge'), K, mode='valid')
        for k, x in zip(kp, sm): k.co[1] = x; k.handle_left[1] = x; k.handle_right[1] = x
        fc.update()

def head_track(arm, target, keys):
    """small head turn / nod toward a target (allowed by hand): DAMPED_TRACK on the head bone"""
    bpy.context.scene.frame_set(1)
    hb = arm.pose.bones['CC_Base_Head']; Mh = (arm.matrix_world @ hb.matrix).to_3x3().normalized()
    pb = arm.pose.bones
    eyes = (arm.matrix_world @ pb['CC_Base_L_Eye'].head + arm.matrix_world @ pb['CC_Base_R_Eye'].head) / 2
    d = eyes - arm.matrix_world @ hb.head; d.z = 0; d.normalize()
    hax = {'TRACK_X': Mh.col[0], 'TRACK_NEGATIVE_X': -Mh.col[0], 'TRACK_Y': Mh.col[1], 'TRACK_NEGATIVE_Y': -Mh.col[1],
           'TRACK_Z': Mh.col[2], 'TRACK_NEGATIVE_Z': -Mh.col[2]}
    hk = max(hax, key=lambda k: hax[k].dot(d))
    c = hb.constraints.new('DAMPED_TRACK'); c.target = target; c.track_axis = hk
    for t, v in keys:
        c.influence = v; c.keyframe_insert('influence', frame=fr(t))
    return c


def hide_under_clothes(ms, out_reach=0.05, in_reach=0.015, margin=0.06, push=0.007):
    """CLAUDE.md 5 / UPDATES 2026-11-24: skin must never poke through the shirt or trousers (owner saw it at the collar and
    the shoulder). Skin a cloth covers (a ray along the skin normal hits the cloth within 5 cm, or the skin already sticks
    out past it by up to 1.5 cm) is masked out when it is well inside the cloth (6+ cm from any cloth edge), and pushed
    7 mm inward near the edges (collar, cuffs, hem) and on the neck, so no hole can ever show."""
    from mathutils.bvhtree import BVHTree
    from mathutils.kdtree import KDTree
    body = next(o for o in ms if o.name.startswith('CC_Base_Body'))
    cloths = [o for o in ms if o.name.startswith(('TrendyLongSleevesShirt', 'Pants_', 'hnsshoes'))]
    dg = bpy.context.evaluated_depsgraph_get(); trees = []; edge_pts = []
    for c in cloths:
        ce = c.evaluated_get(dg); me = ce.to_mesh(); mw = ce.matrix_world
        trees.append(BVHTree.FromPolygons([mw @ v.co for v in me.vertices], [tuple(p.vertices) for p in me.polygons]))
        cnt = {}
        for pl in me.polygons:
            for ek in pl.edge_keys: cnt[ek] = cnt.get(ek, 0) + 1
        for (a, b), k in cnt.items():
            if k == 1:
                pa, pb = mw @ me.vertices[a].co, mw @ me.vertices[b].co
                edge_pts += [pa, (pa + pb) / 2]
        ce.to_mesh_clear()
    kd = KDTree(len(edge_pts))
    for k, p in enumerate(edge_pts): kd.insert(p, k)
    kd.balance()
    be = body.evaluated_get(dg); bm = be.to_mesh(); bw = be.matrix_world; nw = bw.to_3x3().inverted().transposed()
    hide, near = [], {}
    ys = [(bw @ v.co).y for v in bm.vertices if (bw @ v.co).z > 1.5]; neck_y = sum(ys) / len(ys)
    for v in bm.vertices:
        p = bw @ v.co; n = (nw @ v.normal).normalized()
        if any(t.ray_cast(p, n, out_reach)[0] is not None or t.ray_cast(p, -n, in_reach)[0] is not None for t in trees):
            d = kd.find(p)[2]
            neck = p.z > 1.38 and (p.x ** 2 + (p.y - neck_y) ** 2) ** 0.5 < 0.11   # the neck turns a lot: never cut holes there
            if d > margin and not neck: hide.append(v.index)
            else: near[v.index] = d / margin
    be.to_mesh_clear()
    vg = body.vertex_groups.new(name='under_clothes'); vg.add(hide, 1.0, 'REPLACE')
    pg = body.vertex_groups.new(name='under_cloth_edge')
    for i, u in near.items(): pg.add([i], 1.0, 'REPLACE')
    d = body.modifiers.new('tuck_under_cloth_edge', 'DISPLACE'); d.direction = 'NORMAL'; d.strength = -push; d.mid_level = 0
    d.vertex_group = pg.name; body.modifiers.move(len(body.modifiers) - 1, 0)
    m = body.modifiers.new('hide_under_clothes', 'MASK'); m.vertex_group = vg.name; m.invert_vertex_group = True
    body.modifiers.move(len(body.modifiers) - 1, 0)   # both before the armature
    print('JAKE skin hidden under clothes', len(hide), 'tucked near cloth edges', len(near), 'of', len(body.data.vertices))
    return len(hide)


def build_jake(out):
    """Jake (Canino3d, CC BY) - all body motion from CMU mocap (ACTIONS.md)"""
    _, arm, ms = load_cc.load(f'{CC}/jake/source/Jake.fbx', 1.78, (0, 0, 0), name='Jake')
    hide_under_clothes(ms)
    # Two sequences with the SAME timing (mixseq.py): A drives the whole body, B only the arms where noted.
    # Owner rejected (Dec 13): floating cross-legged burp squat and a tiptoe / leaning-back / stiff-arm wave.
    # Fix: the burp keeps the duck clip's real low crouch on flat feet (legs + body), arms come down to the ground
    # from a real CMU squat-and-reach (115_06); the wave keeps a planted standing idle for the legs and body, and
    # only the arms come from the CMU wave.
    def seqs():
        A = mocap.Sequence(fps=FPS); B = mocap.Sequence(fps=FPS)
        def both(*a, **k): A.add(*a, **k); B.add(*a, **k)
        both('idle_still', start=0.0, end=0.35)                                # 0.00-0.35 standing, already facing the charge
        both('surprised', start=3.45, end=4.0, blend=0.2, speed=0.9)           # 0.15-0.8  startled flinch, shoulders up, head back
        both('scared', start=2.0, end=3.39, blend=0.3, turn=TURN[0])           # 0.5-1.85  crouched, hands up, frozen by the roar
        both('run_start', start=1.05, end=1.45, blend=0.25, speed=0.75)         # 1.6-2.1   starts to bolt ("don't run")
        both('idle_still', start=1.0, end=2.77, blend=0.35)                     # 1.8-3.55  catches himself, stops
        both('duck', start=5.0, end=5.55, blend=0.3, speed=0.85, turn=TURN[1])  # 3.25-3.9  crouches down low ("crouch down low" 3.43)
        # owner Dec 14: the burp covered his face -> hands come off his face ~0.47 s sooner (before the burp at 7.1); the rise keeps its time
        both('duck', start=5.55, end=6.03, blend=0.2, speed=0.15)               # 3.7-6.75  stays low and still (the clip's real low hold, slowed)
        MID = 4.0 + (6.1 - 6.03) / 0.15
        A.add('duck', start=6.1, end=6.5, blend=0.35, speed=0.4 / MID)         # 6.75-11.0 still low on flat feet (body + legs)
        B.add('pick_up_floor', start=0.72, end=0.92, blend=0.35, speed=0.2 / MID)   #       arms: hands come down off his face to the ground (CMU 115_06 squat)
        both('duck', start=6.75, end=7.65, blend=0.25, speed=0.85)              # 11.1-12.0 rises ("burps back")
        A.add('idle_still', start=2.0, end=4.2, blend=0.35, turn=TURN[2])       # 11.8-14.0 legs planted, standing
        B.add(WAVE_CLIP, start=WAVE_T[0], end=WAVE_T[0] + 2.2, blend=0.35, turn=TURN[2])   # arms: one-hand wave back at the gorilla
        both('idle_still', start=0.3, end=2.3, blend=0.4)                       # 13.6-     stands, smiling (4.2-6.2 of this take cocks the head right over)
        return A, B
    import mixseq
    A, B = seqs(); seq = mixseq.MixSeq(A, B, mixseq.ARMS)
    res = mocap.apply(arm, seq, start_frame=1, at=(0, 0), heading=0)           # faces -Y, toward the gorilla
    mocap.fix_floor(arm, res, tol=0.008); mocap.fix_floor(arm, res, tol=0.008)
    settle(arm, res, 1, LAST)   # some CMU takes (the duck hold, the squat) float above the floor on Jake: lower him onto it
    smooth_action(arm, 7)
    floor_pass(arm, res)        # smoothing the joints moves the feet a little: put him back on the floor
    out.update(arm=arm, ms=ms, res=res, seq_marks=getattr(res, 'marks', None))

    keys = sorted({k.name for o in ms if o.data.shape_keys for k in o.data.shape_keys.key_blocks[1:]})
    out['face_keys'] = keys
    SCARED = {'Brow_Raise_Inner_L': 0.6, 'Brow_Raise_Inner_R': 0.6, 'Eye_Wide_L': 0.45, 'Eye_Wide_R': 0.45, 'Mouth_Frown_L': 0.3, 'Mouth_Frown_R': 0.3, 'Mouth_Open': 0.15}
    FOCUS = {'Brow_Raise_Inner_L': 0.3, 'Brow_Raise_Inner_R': 0.3, 'Mouth_Lips_Tight': 0.35}
    BURP = {'Mouth_Open': 0.35, 'Brow_Drop_L': 0.25, 'Brow_Drop_R': 0.25, 'Eye_Squint_L': 0.15, 'Eye_Squint_R': 0.15}
    UNSURE = {'Brow_Raise_Inner_L': 0.45, 'Brow_Raise_Inner_R': 0.45, 'Mouth_Lips_Tight': 0.2}
    BROWS_UP = {'Brow_Raise_Inner_L': 0.95, 'Brow_Raise_Inner_R': 0.95, 'Brow_Raise_Outer_L': 0.95, 'Brow_Raise_Outer_R': 0.95, 'Eye_Wide_L': 0.55, 'Eye_Wide_R': 0.55, 'Mouth_Open': 0.12, 'Mouth_Smile_L': 0.15, 'Mouth_Smile_R': 0.15}
    HAPPY = {'Mouth_Smile_L': 0.55, 'Mouth_Smile_R': 0.55, 'Cheek_Raise_L': 0.3, 'Cheek_Raise_R': 0.3, 'Brow_Raise_Inner_L': 0.2, 'Brow_Raise_Inner_R': 0.2}
    def face_at(t, vals): load_cc.face(ms, {k: vals.get(k, 0.0) for k in keys}, frame=fr(t))
    for t, v in ((0, SCARED), (2.6, SCARED), (3.1, FOCUS), (6.75, FOCUS), (6.95, BURP), (8.6, BURP), (8.85, UNSURE),
                 (11.3, UNSURE), (11.6, BROWS_UP), (12.3, BROWS_UP), (12.7, HAPPY), (LAST / FPS, HAPPY)):
        face_at(t, v)
    for t in (2.95, 6.4, 9.0, 13.4):        # blinks (4 frames)
        for dt, v in ((0, 0.0), (2, 1.0), (4, 0.0)):
            load_cc.face(ms, {'Eye_Blink': v}, frame=fr(t) + dt)
    # jaw (face bone, by hand - allowed): mouth OPEN on his burp (owner), ~2 cm, eased; small open when scared
    jb = arm.pose.bones['CC_Base_JawRoot']; jb.rotation_mode = 'QUATERNION'
    for fc in list(arm.animation_data.action.fcurves):
        if 'CC_Base_JawRoot' in fc.data_path: arm.animation_data.action.fcurves.remove(fc)
    for t, deg in ((0, 5), (1.6, 5), (2.2, 0), (6.8, 0), (7.0, 15), (7.75, 16), (8.55, 14), (8.8, 0), (LAST / FPS, 0)):
        jb.rotation_quaternion = Euler((0, 0, math.radians(deg))).to_quaternion(); jb.keyframe_insert('rotation_quaternion', frame=fr(t))
    # eyes/head: on the gorilla's face; DOWN at the ground for "look at the ground" (4.5-9.2); peeks up at it from 9.3
    look = SG.link(bpy.data.objects.new('jake_look', None))
    for t, p in ((0, (0, -6.0, 1.3)), (1.5, (0, -2.8, 1.2)), (4.4, (0, -2.6, 1.0)), (4.8, (0, -1.0, 0.0)), (6.6, (0, -1.0, 0.0)), (6.95, (0, -2.4, 0.1)), (8.7, (0, -2.4, 0.1)),
                 (9.7, (0, -2.4, 0.9)), (LAST / FPS, (0, -2.3, 1.2))):
        look.location = p; look.keyframe_insert('location', frame=fr(t))
    out['look'] = look
    for e in ('CC_Base_L_Eye', 'CC_Base_R_Eye'):
        c = arm.pose.bones[e].constraints.new('DAMPED_TRACK'); c.target = look; c.track_axis = 'TRACK_NEGATIVE_Y'
        c.influence = 0.6; c.keyframe_insert('influence', frame=1)
    # the head turn is let go after the wave: on the end idle it rolled his head over sideways (seen Dec 13)
    head_track(arm, look, ((0, 0.0), (3.0, 0.0), (3.5, 0.6), (13.4, 0.6), (13.9, 0.0), (LAST / FPS, 0.0)))

def settle(arm, res, f0, f1, tol=0.006):
    """lower the hips on frames f0..f1 where the whole body floats above the floor (never below it)"""
    import numpy as np
    scn = bpy.context.scene; meshes = mocap.body_meshes(arm); a0, a1 = res.frames
    drop = np.zeros(a1 - a0 + 1)
    for f in range(max(f0, a0), min(f1, a1) + 1):
        scn.frame_set(f); pts = mocap._eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=2)
        gap = pts[:, 2].min() - res.floor_z
        drop[f - a0] = gap - tol if gap > tol else (gap if gap < -0.008 else 0.0)   # float comes down, sink comes up
    if not np.any(drop): return 0.0
    res.hips = res.hips - np.stack([0 * drop, 0 * drop, drop], 1)
    mocap.write_action(res.T, res.M, res.hips, a0, res.action.name)
    print('SETTLE max drop', round(float(drop.max()), 3), 'max lift', round(float(-drop.min()), 3)); return float(drop.max())


def floor_pass(arm, res, tol=0.006, bone=None):
    """after any joint smoothing: shift the hips key on each frame so the lowest point of the body sits on the floor
    (a float comes down, a sink comes up). Changes the hips height only."""
    import numpy as np, mathutils
    scn = bpy.context.scene; meshes = mocap.body_meshes(arm); a0, a1 = res.frames
    hb = bone or next(b for b in arm.pose.bones if b.name.endswith('Hips') or b.name.endswith('Hip'))
    act = arm.animation_data.action
    fcs = [act.fcurves.find(f'pose.bones["{hb.name}"].location', index=i) for i in range(3)]
    W = (hb.bone.matrix_local.to_3x3().inverted() @ arm.matrix_world.to_3x3().inverted())
    moved = []
    for f in range(a0, a1 + 1):
        scn.frame_set(f); pts = mocap._eval_points(meshes, bpy.context.evaluated_depsgraph_get(), step=2)
        gap = pts[:, 2].min() - res.floor_z
        d = gap - tol if gap > tol else (gap if gap < -0.008 else 0.0)
        if not d: continue
        loc = W @ mathutils.Vector((0, 0, -d)); moved.append(d)
        for i, fc in enumerate(fcs):
            for k in fc.keyframe_points:
                if abs(k.co[0] - f) < 0.5:
                    k.co[1] += loc[i]; k.handle_left[1] += loc[i]; k.handle_right[1] += loc[i]
    for fc in fcs: fc.update()
    print('FLOOR PASS', arm.name, len(moved), 'frames, max', round(max(map(abs, moved), default=0), 3))


def build(W=540, H=960, SAMP=16, light=False, gorilla=True):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
    cam, sun = SG.render_setup(W, H, SAMP)
    sc.frame_start, sc.frame_end = 1, LAST
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = SAMP
    sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 2; sc.cycles.transparent_max_bounces = 8
    sc.cycles.transmission_bounces = 2; sc.cycles.volume_bounces = 0; sc.render.use_persistent_data = True
    sc.cycles.blur_glossy = 1.0; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    out = dict(sc=sc, cam=cam, sun=sun)
    out.update(G.build_set(sun, light))
    build_jake(out)
    out['gorilla'] = None
    if gorilla:
        try:
            import g_gorilla
            out['gorilla'] = g_gorilla.build(out)
        except ImportError:
            print('GORILLA not built yet (model not uploaded)')
    out['char_lights'] = G.char_lights(out)
    return out
