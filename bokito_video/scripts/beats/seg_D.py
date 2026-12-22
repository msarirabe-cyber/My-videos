"""Bokito video - segment D, 61.4-89.6 s (beats 9-11), set zoo_rotterdam.
The couple turn and walk away from the window, a splash behind them, Bokito climbs out of the moat, knuckle-runs past
three visitors straight to Yvonne, grabs her forearm and drags her (wide, partly hidden by a bench), white flash on
"bit" while the camera turns to the screaming crowd, keepers run in, crane up to a high wide view.
NON-GRAPHIC: no injury, no blood, the bite itself is never on screen.
usage (bpy 4.2 venv):
  python seg_D.py -- stills [t ...]       key-moment stills (1920x1080, Cycles 64, denoise) -> stills/ + wip/ (jpg)
  python seg_D.py -- frames f0 f1 outdir  frames (skip-existing); final range D = 1844-2692 (BEATS.md), env RES/SAMPLES (RENDER.md)
  python seg_D.py -- scan [step]          checks (floor, self/body/set contact, foot slide, camera) -> printed table
  python seg_D.py -- proj                 no render: prints where the key things land in frame at each still time
Env: SEGD_PCT (render %), SEGD_SAMPLES."""
import bpy, sys, os, math, time, json, types
import numpy as np
from mathutils import Vector, Matrix
REPO = '/home/user/My-videos/'
SC_DIR = REPO + 'bokito_video/scripts/'
sys.path[:0] = [SC_DIR, SC_DIR + 'sets', REPO + 'bokito_video/facecap', REPO + 'mocap',
                REPO + 'gorilla_burp_short/scripts', REPO + 'gorilla_short/scripts']
import mocap
# apply_face smooths with scipy.ndimage.gaussian_filter1d; scipy is not installed here: same gaussian from mocap
try:
    import scipy.ndimage  # noqa
except ImportError:
    sp = types.ModuleType('scipy'); nd = types.ModuleType('scipy.ndimage')
    nd.gaussian_filter1d = lambda W, sigma, axis=0, mode='nearest': mocap.smooth(W, sigma, axis)
    sp.ndimage = nd; sys.modules['scipy'] = sp; sys.modules['scipy.ndimage'] = nd

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['proj']
MODE = ARGS[0]
FPS = 30
def fr(t): return 1 + int(round(t * FPS))
T0, T1 = 61.4, 89.6
F0, F1 = fr(T0), fr(T1)
NF = F1 - F0 + 1 + 45                                   # a little run-out past 89.6 (end keeps moving)
OUT_STILLS = '/mnt/project-files/bokito_video/stills/'
OUT_WIP = '/mnt/project-files/bokito_video/wip/'
CAP = '/mnt/project-files/bokito_video/facecap_json/'
os.makedirs(OUT_STILLS, exist_ok=True); os.makedirs(OUT_WIP, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS
import zoo_rotterdam as Z, zoo_kit as K
import bk_cast as C, bk_cam
import bz_gorillas as BZ
import effects as FX
import apply_face as AF
t_start = time.time()
A = Z.build((0, 0, 0)); SUN = Z.look(sc)
VIS = A['visitor_spot']                                # (0, -10.575, 0)
# one more park bench at the lawn edge (same model as the set's two): it partly hides the drag in the wide shot
import bz_set as _B
EXTRA_BENCH = Z.bench(-6.4, -15.35, _B.steel_material())     # D7: the drag is seen past it
for o in EXTRA_BENCH:
    for c_ in list(o.users_collection): c_.objects.unlink(o)
    A['collection'].objects.link(o)
print('SET built %.1f s' % (time.time() - t_start), flush=True)


# ------------------------------------------------------------------ helpers
BW_LOOP = (13.8, 17.67, 15.33)      # bear_walk: clean loop 13.8-17.67 s, repeat from 15.33 (clips.csv)
def expand_walks(items):
    """bear_walk items are cut into pieces that stay inside the clip's clean loop (each new piece restarts at 15.33,
    blending 0.3 s into itself)"""
    out = []
    for it in items:
        clip, s0, spd, t0, t1, bl, turn = it
        if clip != 'bear_walk': out.append(it); continue
        t, src, k = t0, max(s0, BW_LOOP[0]), 0
        while t < t1 - 1e-6:
            d = min((BW_LOOP[1] - src) / spd - 0.15, t1 - t)
            if t1 - (t + d) < 0.4: d = t1 - t
            out.append((clip, src, spd, t, t + d, bl if k == 0 else 0.3, turn if k == 0 else 0.0))
            t += d; src = BW_LOOP[2]; k += 1
    return out


def build_seq(items):
    items = expand_walks(items)
    """items: (clip, src_start, speed, t0, t1, blend_in, turn) with transitions centred on t0 (video seconds)"""
    seq = mocap.Sequence(fps=FPS)
    for i, (clip, s0, spd, t0, t1, bl, turn) in enumerate(items):
        bn = items[i + 1][5] if i + 1 < len(items) else 0.0
        d = (t1 - t0) + bl / 2 + bn / 2
        if i == 0: d = (t1 - t0) + bn / 2
        b = mocap.load_clip(clip); cl = (len(b.local) - 2) * b.frame_time - 0.05
        e = s0 + d * spd; hold = 0.0
        if e > cl: hold = (e - cl) / spd; e = cl
        seq.add(clip, start=s0, end=e, blend=max(bl, 1.0 / FPS), speed=spd, turn=turn, hold=hold)
    return seq


def bones_world(arm, name, frames):
    pb = next(b for b in arm.pose.bones if b.name.split(':')[-1] == name)
    out = []
    for f in frames:
        sc.frame_set(f); out.append(np.array(arm.matrix_world @ pb.head))
    return np.array(out)


def keyall(c, f):
    for o in c['ms']:
        sk = o.data.shape_keys if o.type == 'MESH' else None
        if sk:
            for kb in sk.key_blocks[1:]: kb.keyframe_insert('value', frame=f)


def key_face(c, name, t):
    f = fr(t); e = C.EXPR[name]
    if c['kind'] == 'cc': C.cc_face(c['ms'], e, frame=f, arm=c['arm'])
    else: C.ak_face(c['ms'], e, frame=f)
    keyall(c, f)


def cap_peak(clip, chans):
    d = json.load(open(CAP + clip + '.json'))
    best = (-1, 0.0)
    for fdat in d['frames']:
        if not fdat['ok'] or fdat['t'] < 0.45: continue
        v = sum(fdat['bs'].get(ch, 0.0) for ch in chans)
        if v > best[0]: best = (v, fdat['t'])
    return best[1], d['frames'][-1]['t']


def face_cap(c, clip, t_event, chans, pre=0.35, post=1.4, gain=1.0):
    """Solo's own face clip: its peak (chans) lands on t_event; pre/post seconds around it"""
    tp, tend = cap_peak(clip, chans)
    s0 = max(0.45, tp - pre); s1 = min(tend, tp + post)
    f0 = fr(t_event) - int(round((tp - s0) * FPS))
    AF.apply(c, CAP + clip + '.json', f0, s0, s1, gain=gain, smooth=1.0, neutral=(0.0, 0.4))
    return f0, f0 + int(round((s1 - s0) * FPS))


def mesh_lowest(c, f):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); z = 1e9
    for o in c['ms']:
        if o.type != 'MESH' or o.hide_render: continue
        oe = o.evaluated_get(dg); me = oe.to_mesh(); mw = o.matrix_world
        z = min(z, min((mw @ v.co).z for v in me.vertices[::7])); oe.to_mesh_clear()
    return z


def recolor(c, rgb, slots=('top', 'shirt', 'Top', 'Shirt', 'upper', 'Upper')):
    """multiply the clothes texture of a Rocketbox woman toward rgb (a plain-coloured top for a background visitor)"""
    for o in c['ms']:
        for sl in o.material_slots:
            m = sl.material
            if not m or not m.use_nodes or not any(s in m.name for s in slots): continue
            nt = m.node_tree; b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if not b or not b.inputs['Base Color'].links: continue
            src = b.inputs['Base Color'].links[0].from_socket
            mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
            mx.inputs[7].default_value = (*rgb, 1); nt.links.new(src, mx.inputs[6]); nt.links.new(mx.outputs[2], b.inputs['Base Color'])


# ------------------------------------------------------------------ segment C's last frame (one unbroken shot)
CEND_PATH = '/mnt/project-files/bokito_video/seg_D/segC_end_state.json'   # written by dump_segC_end.py from seg_C.build()
CEND = json.load(open(CEND_PATH)) if os.path.exists(CEND_PATH) else None
CJOIN = 1844                       # first frame of D in the final; C renders up to 1843


def cend(key, f=1843):
    return CEND['frames'][str(min(max(f, 1838), 1849))][key] if CEND else None


def _nrm(m):
    u, _, vt = np.linalg.svd(m); r = u @ vt
    return r if np.linalg.det(r) > 0 else -r


def blend_from_C(c, key, res, t_end, place=None):
    """frames up to CJOIN take C's exact pose (bones + hips) and ease into D's own motion by t_end"""
    if not CEND: print('NO segC_end_state.json: D starts on its own pose', flush=True); return
    T, M, hips = res.T, res.M.copy(), res.hips.copy(); n = len(M); f_end = fr(t_end)
    Rp, tp = (np.eye(3), np.zeros(3)) if place is None else place
    for i in range(n):
        f = F0 + i
        if f > f_end: break
        u = min(1.0, max(0.0, (f - CJOIN) / max(1, f_end - CJOIN))); w = 1 - u * u * (3 - 2 * u)
        d = cend(key, f)
        for b, name in enumerate(T.bnames):
            if name not in d['bones']: continue
            Mc = Rp.T @ _nrm(np.array(d['bones'][name])[:3, :3])
            M[i, b] = mocap.slerp_mats(M[i, b][None], Mc[None], np.array([w]))[0]
        hc = Rp.T @ (np.array(d['hips']) - tp)
        hips[i] = hips[i] * (1 - w) + hc * w
    res.M, res.hips = M, hips
    mocap.write_action(T, M, hips, F0, 'segD_' + key)
    res.action = c['arm'].animation_data.action
    print('JOIN', key, 'C pose eased into D by %.2f s' % t_end, flush=True)


def c_at(key, dflt):
    d = cend(key)
    return (d['hips'][0], d['hips'][1]) if d else dflt


# ------------------------------------------------------------------ the people
CAST = {}
def person(key, loader, items, at, heading):
    c = loader(); c['name'] = key
    for o in bpy.data.objects:                        # FBX import resets the frame rate
        pass
    sc.render.fps = FPS
    if c['kind'] == 'cc':      # Jake's CC rig: apply facing -Y at the origin, then turn and move his top object (rt_cast.apply_cc)
        res = mocap.apply(c['arm'], build_seq(items), start_frame=F0, at=(0.0, 0.0), heading=0.0)
        top = c['arm']
        while top.parent is not None: top = top.parent
        top.matrix_world = Matrix.Translation((at[0], at[1], 0.0)) @ Matrix.Rotation(math.radians(heading), 4, 'Z') @ top.matrix_world
        bpy.context.view_layer.update()
        c['place'] = (np.array(Matrix.Rotation(math.radians(heading), 3, 'Z')), np.array([at[0], at[1], 0.0]))
    else:
        res = mocap.apply(c['arm'], build_seq(items), start_frame=F0, at=at, heading=heading)
    mocap.fix_floor(c['arm'], res, tol=0.004, every=2)
    c['res'] = res; CAST[key] = c
    print('PERSON', key, 'frames', res.frames, flush=True)
    return c


def rb(n, h, name):
    import be_cast
    rig, ms = be_cast.load_rb(C.RB + f'female_adult_{n}/source/Female_Adult_{n}_facial.fbx', C.RB + f'female_adult_{n}/source/textures/', height=h, name=name)
    return dict(arm=rig, ms=ms, face=C.ak_face, kind='rb')


def teen_visitor():
    import rt_cast, chars
    rt_cast.TEEN['visitor'] = dict(top=(0.42, 0.05, 0.04), bottom=(0.05, 0.07, 0.13), hair=(0.012, 0.010, 0.009), skin=chars.SKINS[1], h=1.79)
    r = rt_cast.teen('visitor', name='Visitor3')
    return dict(arm=r[1], ms=[o for o in r[2] if o.type == 'MESH'], face=C.ak_face, kind='teen')


# Yvonne: at the window (C's end) -> turns left and walks away -> startle at the splash, turns back -> frozen in fear
# -> grabbed and pulled over (falls on her face) -> dragged (body slid along the ground, arm held) -> lies still
Y_HEAD_WALK = 105.0
Y_GLANCE_SPD, Y_RUN_SPD = 0.5, float(os.environ.get('SEGD_RUNSPD', 1.0))
Y_RUN_TURN = float(os.environ.get('SEGD_RUNTURN', 31.0))
Y_PULL = 77.3            # his arm comes over her neck from behind and pulls her down      # left turn from facing the glass (+Y) to walking toward -X, a little toward the lawn
Y = person('Yvonne', C.yvonne, [
    ('idle_still', 1.0, 1.0, T0, 67.0, 0.0, 0.0),
    ('walk_casual', 0.15, 1.0, 67.0, 69.4, 0.7, 110.0),                # D2 'turned': they turn and walk away
    ('mxc_right_turn', 0.0, 1.0, 69.42, 69.95, 0.25, -25.0),        # D3 the splash: at once her head snaps back over her right shoulder
    ('scared', 0.1, 1.0, 69.95, 74.5, 0.55, -130.0),                # then her shoulders and body follow: she watches him come out
    ('mxc_goofy_run_loop', 0.0, Y_RUN_SPD, 74.5, Y_PULL, 0.75, Y_RUN_TURN + 147.0),   # D5 he charges: she turns (0.75 s) and runs
    ('mxc_falling_down', 0.0, 1.0, Y_PULL, T1 + 1.6, 0.2, 0.0),     # D6 'grabbed': pulled back by the neck, falls on her back
], at=c_at('yv', (VIS.x, VIS.y)), heading=180.0)

_yv0 = c_at('yv', (VIS.x, VIS.y)); _wd = (-0.94, -0.34)                 # her walking direction after the turn
H_AT = (_yv0[0] + 0.34 * 0.5, _yv0[1] - 0.94 * 0.5)                      # 0.5 m to her left as they walk = beside her
H = person('Husband', C.husband, [
    ('idle_still', 4.0, 1.0, T0, 67.0, 0.0, 0.0),
    ('walk_casual', 0.3, 1.0, 67.0, 69.4, 0.7, 110.0),          # D2: walks off side by side with her
    ('mxc_right_turn', 0.0, 1.0, 69.45, 69.95, 0.25, -20.0),     # looks back at the splash at once
    ('scared', 0.1, 1.0, 69.95, 74.05, 0.55, -168.0),            # turns to it, frozen, watching him come out
    ('run', 1.05, 1.0, 74.05, 76.6, 0.5, 172.0),                # D5 he charges: the husband turns and runs, away down the path
    ('run_to_stop', 0.4, 1.0, 76.6, 77.5, 0.5, 0.0),
    ('idle_still', 2.0, 1.0, 77.5, 79.8, 0.6, 175.0),            # turns back to her and Bokito
    ('argue', 1.0, 1.1, 79.8, 82.6, 0.45, 0.0),                  # D8 shouts at him, natural arguing/reaching gestures
    ('scared', 0.1, 1.0, 82.6, 84.0, 0.7, 0.0),
    ('idle_still', 1.5, 1.0, 84.0, T1 + 1.6, 0.6, 0.0),
], at=H_AT, heading=180.0)

# three visitors on the path between the moat's narrow point and the couple; they scream and back away as he lands
V1 = person('Visitor1', lambda: rb('03', 1.64, 'Visitor1'), [
    ('idle_still', 2.0, 1.0, T0, 69.4, 0.0, 0.0),
    ('surprised', 3.55, 1.0, 69.4, 69.7, 0.15, -33.0),             # D3 the splash in front of them: flinch at once
    ('mxc_running_away', 0.0, 0.95, 69.7, 71.15, 0.3, 18.0),       # and run onto the lawn within 0.3 s
    ('run_to_stop', 0.4, 1.0, 71.15, 72.1, 0.35, 0.0),
    ('idle_still', 3.0, 1.0, 72.1, 74.0, 0.6, 175.0),             # turn back to look
    ('scared', 0.1, 1.0, 74.0, 75.6, 0.4, 0.0),                    # he charges past: scream
    ('idle_still', 3.0, 1.0, 75.6, T1 + 1.6, 0.6, 0.0),
], at=(6.1, -13.05), heading=170.0)
recolor(V1, (0.10, 0.22, 0.48))
V2 = person('Visitor2', lambda: rb('12', 1.70, 'Visitor2'), [
    ('idle_still', 5.0, 1.0, T0, 69.42, 0.0, 0.0),
    ('surprised', 3.55, 1.0, 69.42, 69.72, 0.15, 23.0),
    ('mxc_running_away', 0.0, 1.08, 69.72, 71.0, 0.3, 18.0),       # the other way across the lawn
    ('run_to_stop', 0.4, 1.0, 71.0, 72.0, 0.35, 0.0),
    ('idle_still', 0.5, 1.0, 72.0, 74.1, 0.6, 178.0),
    ('scared', 0.1, 1.0, 74.1, 75.7, 0.4, 0.0),
    ('idle_still', 0.5, 1.0, 75.7, T1 + 1.6, 0.6, 0.0),
], at=(4.7, -13.75), heading=110.0)
recolor(V2, (0.55, 0.35, 0.08))
V3 = person('Visitor3', teen_visitor, [
    ('idle_still', 7.0, 1.0, T0, 69.4, 0.0, 0.0),
    ('surprised', 3.55, 1.0, 69.4, 69.65, 0.15, 0.0),
    ('run', 1.2, 1.0, 69.65, 70.9, 0.35, -110.0),                  # closest to the moat: runs off across the lawn
    ('run_to_stop', 0.4, 1.0, 70.9, 71.9, 0.35, 0.0),
    ('idle_still', 4.0, 1.0, 71.9, 74.0, 0.6, 172.0),
    ('scared', 0.1, 1.0, 74.0, 75.5, 0.4, 0.0),
    ('idle_still', 4.0, 1.0, 75.5, T1 + 1.6, 0.6, 0.0),
], at=(7.6, -12.9), heading=150.0)

# C's keeper (keeper(0)) is walking off to +X at 61.4 (about (2.8, -11.1)): he keeps walking away down the path
KPW = person('KeeperC', lambda: C.keeper(0, name='KeeperC'), [
    ('walk', 0.4, 1.0, T0, 64.4, 0.0, 0.0),
    ('walk', 0.4, 1.0, 64.4, 67.4, 0.4, 0.0),
    ('walk', 0.4, 1.0, 67.4, 69.45, 0.4, 0.0),                       # walking off down the path (stays in frame: round 6)
    ('surprised', 3.55, 1.0, 69.45, 69.75, 0.2, 130.0),              # the splash: turns to it at once
    ('mxc_running_away', 0.0, 1.0, 69.75, 71.1, 0.3, 0.0),          # and runs off onto the lawn
    ('run_to_stop', 0.4, 1.0, 71.1, 72.0, 0.4, 0.0),
    ('idle_still', 2.0, 1.0, 72.0, T1 + 1.6, 0.5, 175.0),           # turns back and watches
], at=c_at('kp', (2.8, -11.1)), heading=90.0)

# two keepers run in along the path from the far (+X) end on "keepers", then stop near him
KP0 = person('Keeper0', lambda: C.keeper(0), [
    ('idle_still', 1.0, 1.0, T0, 80.8, 0.0, 0.0),
    ('run', 1.05, 1.0, 80.8, 84.3, 0.3, 0.0),
    ('run_to_stop', 0.4, 1.0, 84.3, 85.3, 0.35, 0.0),
    ('idle_still', 2.0, 1.0, 85.3, T1 + 1.6, 0.5, 0.0),
], at=(-24.0, -11.2), heading=90.0)
KP1 = person('Keeper1', lambda: C.keeper(1), [
    ('idle_still', 3.0, 1.0, T0, 81.0, 0.0, 0.0),
    ('run', 1.3, 1.0, 81.0, 84.5, 0.3, 0.0),
    ('run_to_stop', 0.4, 1.0, 84.5, 85.5, 0.35, 0.0),
    ('idle_still', 5.0, 1.0, 85.5, T1 + 1.6, 0.5, 0.0),
], at=(-25.0, -11.9), heading=90.0)


# Yvonne's right palm stays flat on the glass (C's end pose: hand orientation, fingers and wrist spot from C's last frame)
# until she takes it down as they finish the visit (64.3-65.1)
def palm_hold():
    if not CEND: return
    res = Y['res']; T, M, hips = res.T, res.M.copy(), res.hips.copy(); n = len(M)
    d = cend('yv', 1843)
    sm = lambda x: x * x * (3 - 2 * x)
    w = sm(np.interp(np.arange(n) + F0, [fr(64.3), fr(65.1)], [1.0, 0.0]))
    chain = [b for b in T.bnames if b.split(':')[-1].startswith('RightHand')]
    for name in chain:
        if name not in d['bones']: continue
        b = T.bnames.index(name); Mc = _nrm(np.array(d['bones'][name])[:3, :3])
        M[:, b] = mocap.slerp_mats(M[:, b], np.repeat(Mc[None], n, 0), w)
    wrist = np.array(d['bones'][T.bnames[T.map['RightHand']]])[:3, 3]
    P = mocap.target_fk(T, M, hips); ih = T.map['RightHand']
    M = mocap.arm_ik(T, M, hips, 'Right', P[:, ih] * (1 - w[:, None]) + wrist[None] * w[:, None], P)
    res.M = M; mocap.write_action(T, M, hips, F0, 'segD_yvonne'); res.action = Y['arm'].animation_data.action
palm_hold()
blend_from_C(Y, 'yv', Y['res'], 62.1)
blend_from_C(H, 'hb', H['res'], 62.1, place=H.get('place'))
blend_from_C(KPW, 'kp', KPW['res'], 62.0)

# the keepers are out of sight (behind the keepers' gate) until they run in: hidden until 80.5 s (camera looks away then)
for c in (KP0, KP1):
    for o in c['ms']:
        o.hide_render = True; o.keyframe_insert('hide_render', frame=fr(80.5) - 1)
        o.hide_render = False; o.keyframe_insert('hide_render', frame=fr(80.5))
        for fc in o.animation_data.action.fcurves:
            if fc.data_path == 'hide_render':
                for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'

# ------------------------------------------------------------------ Bokito
G = C.gorilla(1.0); G['name'] = 'Bokito'; sc.render.fps = FPS
GSPOT = Vector((*c_at('g', (0.0, -8.995)), A['gorilla_spot'].z)); JF = A['moat_jump_from']; LAND = A['path_land']
G_RUN_SPD = float(os.environ.get('SEGD_GRUN', 6.8))
G_BITE0 = 80.5; G_BITE_SIDE = float(os.environ.get('SEGD_BITESIDE', '0.55'))
G_LOCK, G_DRAG1 = 78.6, 79.9                           # his hand locks on her ankle / end of the 1.3 s drag
G_BEHIND, G_SIDE = float(os.environ.get('SEGD_GBEHIND', 0.8)), float(os.environ.get('SEGD_GSIDE', 0.5))
G_AHEAD, G_RIGHT, G_DRAG_LEN = -0.3, 0.34, 1.9
WATER_Z = A['moat_splash'].z; MOAT_BOTTOM = -1.6; COPING = A['parapet_top'].z; RAIL_TOP = COPING + 0.17 + 0.024
G_ITEMS = [   # (clip, src, speed, t0, t1, blend, turn)
    ('ape_crouch', 0.5, 1.0, T0, 61.9, 0.0, 0.0),            # behind the glass (C's end), then turns away
    ('bear_walk', 13.8, 2.0, 61.9, 68.95, 0.5, 0.0),          # along the worn trail to the narrow point
    ('ape_crouch', 2.0, 1.0, 68.95, 70.6, 0.25, 0.0),         # (in the water, behind the parapet)
    ('ape_display', 3.0, 1.0, 70.6, 74.0, 0.7, 0.0),        # D4 rears up, hauls himself over the wall, roars with his fists up
    ('bear_walk', 15.4, G_RUN_SPD, 74.0, 77.15, 0.4, 0.0),    # D5 charges on his knuckles, hips high (Running Crawl lay too flat on him)
    ('ape_display', 2.95, 1.0, 77.15, 77.75, 0.5, 0.0),      # D6 rears up behind her: arm over her neck, pulls her down
    ('mxc_sword_fight', 1.5, 1.0, 77.75, 78.35, 0.5, 0.0),    # lets go: swings and lunges by her on his own (not touching her)
    ('ape_crouch', 1.0, 1.0, 78.35, G_LOCK, 0.45, 0.0),        # D7 bends down to her ankle
    ('bear_walk', 15.4, 3.2, G_LOCK, G_DRAG1, 0.3, 0.0),      # drags her by the ankle, 1.3 s
    ('bear_walk', 15.4, 1.6, G_DRAG1, G_BITE0, 0.3, 0.0),     # two steps back along her body
    ('ape_crouch', 4.0, 1.0, G_BITE0, 82.5, 0.35, 0.0),       # D8 crouched over her, chest and head dipping (non-graphic)        # D8 crouched over her (the bite is never on screen)
    ('bear_walk', 15.4, 3.6, 82.5, T1 + 1.6, 0.5, 0.0),       # D9 the keepers come: he walks off along the path
]
YV = {}            # her positions the gorilla's path is built from (filled in g_legs)


def _fwd_of(c, f):
    """facing direction (xy) of a person at frame f, from their shoulders"""
    l = bones_world(c['arm'], 'LeftArm', [f])[0] - bones_world(c['arm'], 'RightArm', [f])[0]
    v = np.array([l[1], -l[0]]); return v / np.linalg.norm(v)


def g_legs():
    fp = fr(Y_PULL)
    yv = bones_world(Y['arm'], 'Hips', [fp])[0]; f = _fwd_of(Y, fp); left = np.array([-f[1], f[0]])
    catch = yv[:2] - f * G_BEHIND + left * G_SIDE        # behind her, a little to her left (she falls back and to her right)
    # where she lies once down: her hips and feet; he drags her feet first by the ankle nearest to him
    fl = fr(G_LOCK - 0.1)
    hl = bones_world(Y['arm'], 'Hips', [fl])[0]
    ank = {s_: bones_world(Y['arm'], s_ + 'Foot', [fl])[0] for s_ in ('Left', 'Right')}
    feet = (ank['Left'] + ank['Right']) / 2
    d = feet[:2] - hl[:2]; d /= np.linalg.norm(d)
    side = min(ank, key=lambda k: np.linalg.norm(ank[k][:2] - catch))
    right = np.array([d[1], -d[0]])                      # his right side while he walks off along d
    g1 = ank[side][:2] + d * G_AHEAD - right * G_RIGHT
    g2 = g1 + d * G_DRAG_LEN
    # after the drag he lets go and steps back along her to beside her hips (his side), facing her: the bite dips over her body
    her_end = bones_world(Y['arm'], 'Hips', [fr(G_DRAG1)])[0][:2] + (g2 - g1)     # where she lies after the drag (her fall ends, then the drag)
    g3 = her_end - right * G_BITE_SIDE
    face_her = math.degrees(yaw_of_dir(hl[:2] - catch))
    YV.update(pull=yv, fwd=f, catch=catch, lie=hl, feet=feet, ankle_side=side, ankle=ank[side], d=d, g1=g1, g2=g2, g3=g3)
    print('ATTACK her hips at pull', np.round(yv, 2), 'fwd', np.round(f, 2), 'catch', np.round(catch, 2), 'lies at', np.round(hl, 2),
          'drag dir', np.round(d, 2), 'ankle', side, 'g1', np.round(g1, 2), 'g2', np.round(g2, 2), flush=True)
    trail = [(GSPOT.x, GSPOT.y), (0.3, -7.6), (3.2, -6.2), (7.4, -6.3), (JF.x - 0.2, JF.y + 0.1)]   # straight back into the island first
    pre = catch - f * 2.2
    run = [(LAND.x, LAND.y - 0.15), (7.5, -11.35), (3.0, -11.95), tuple(pre), tuple(catch)]
    hrun = math.degrees(yaw_of_dir(f))
    return [
        ('hold', T0, 61.9, (GSPOT.x, GSPOT.y), 0.0, 'ground'),
        ('walk', 61.9, 68.95, trail, None, 'ground'),
        ('leap', 68.95, 69.4, ((JF.x, JF.y), (JF.x, -8.85)), 0.0, None),
        ('wade', 69.4, 71.2, ((JF.x, -8.85), (JF.x, -9.45)), 0.0, None),
        ('climb', 71.2, 72.3, ((JF.x, -9.45), (JF.x, -10.45)), 0.0, None),
        ('drop', 72.3, 72.8, ((JF.x, -10.45), (LAND.x, LAND.y - 0.15)), -90.0, None),
        ('hold', 72.8, 74.0, (LAND.x, LAND.y - 0.15), -90.0, 'ground'),         # roars on the path
        ('walk', 74.0, 77.2, run, None, 'ground'),
        ('hold', 77.2, 77.85, tuple(catch), hrun, 'ground'),
        ('hold', 77.85, 78.35, tuple(catch), face_her, 'ground'),         # turns to her as she lands, swinging
        ('slide', 78.35, G_LOCK, (tuple(catch), tuple(g1)), math.degrees(yaw_of_dir(d)), 'ground'),
        ('walk', G_LOCK, G_DRAG1, [tuple(g1), tuple(g2)], None, 'ground'),
        ('walk', G_DRAG1, G_BITE0, [tuple(g2), tuple(g3)], None, 'ground'),            # lets go, two steps back along her
        ('hold', G_BITE0, 82.5, tuple(g3), math.degrees(yaw_of_dir(right)), 'ground'),      # beside her hips, facing her, over her
        ('walk', 82.5, T1 + 1.6, [tuple(g3), (g3[0] + 1.2, -12.1), (-1.0, -11.9), (6.0, -11.7), (14.0, -11.6)], None, 'ground'),
    ], catch, g2


def polyline_at(pts, s):
    pts = [np.array(p, float) for p in pts]; L = [np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])]
    tot = sum(L); s = np.clip(s, 0, tot)
    for a, b, l in zip(pts, pts[1:], L):
        if s <= l + 1e-9:
            u = s / max(l, 1e-9); return a + (b - a) * u, (b - a) / max(l, 1e-9), tot
        s -= l
    return pts[-1], (pts[-1] - pts[-2]) / max(L[-1], 1e-9), tot


def yaw_of_dir(d): return math.atan2(d[0], -d[1])


def ground_z(x, y):
    hit = sc.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((x, y, 4.0)), Vector((0, 0, -1)))
    return hit[1].z if hit[0] else 0.0


def gorilla_motion():
    global LEGS
    legs, stop, drag_end = g_legs(); LEGS = legs
    arm, me = G['arm'], G['ms'][0]
    # hide the people while ray-casting the ground under him
    for c in CAST.values():
        for o in c['ms']: o.hide_viewport = True
    res = mocap.apply(arm, build_seq(G_ITEMS), start_frame=F0, at=(0.0, 0.0), heading=0.0, plant_feet=False, fix_arm_collisions=False)
    T = res.T; M, hips = res.M, res.hips; n = len(M)
    if n < NF:
        k = NF - n; M = np.concatenate([M, np.repeat(M[-1:], k, 0)]); hips = np.concatenate([hips, np.repeat(hips[-1:], k, 0)]); n = NF
    ih = T.map['Hips']
    sx = np.einsum('fij,j->fi', M[:, ih] @ T.R[ih].T, np.array([1.0, 0, 0]))
    yo = np.unwrap(np.arctan2(sx[:, 1], sx[:, 0])); ys = mocap.smooth(yo, 0.55 * FPS)
    v = np.zeros((n, 2)); v[:-1] = hips[1:, :2] - hips[:-1, :2]; v[-1] = v[-2]
    step = np.linalg.norm(v, axis=1)
    tt = T0 + np.arange(n) / FPS
    P = np.zeros((n, 2)); Hd = np.zeros(n); floor = np.full(n, np.nan); mode = np.zeros(n, int)
    for (kind, t0, t1, geo, head, fl) in legs:
        m_ = (tt >= t0 - 1e-6) & (tt < t1 - 1e-6)
        if kind == 'hold' and t1 >= T1: m_ = tt >= t0 - 1e-6
        idx = np.flatnonzero(m_)
        if not len(idx): continue
        u = (tt[idx] - t0) / (t1 - t0)
        if kind == 'walk':
            cum = np.cumsum(step[idx]); cum = cum / max(cum[-1], 1e-6)       # clip's own step rhythm
            ue = 0.5 * cum + 0.5 * (u * u * (3 - 2 * u))                     # ...with an eased start/stop
            tot = polyline_at(geo, 0)[2]
            for j, f in enumerate(idx):
                p, d, _ = polyline_at(geo, ue[j] * tot); P[f] = p; Hd[f] = yaw_of_dir(d)
            print('G WALK %.2f-%.2f: %.2f m, clip strides %.2f m (k %.2f)' % (t0, t1, tot, step[idx].sum(), tot / max(step[idx].sum(), 1e-6)), flush=True)
            mode[idx] = 1
        else:
            if kind == 'hold': a = b = np.array(geo, float)
            else: a, b = np.array(geo[0], float), np.array(geo[1], float)
            ue = u * u * (3 - 2 * u) if kind in ('slide', 'wade') else (u ** 3 if kind == 'climb' else u)
            for j, f in enumerate(idx):
                P[f] = a + (b - a) * ue[j]
                Hd[f] = math.radians(head) if head is not None else Hd[f - 1]
            mode[idx] = {'hold': 0, 'leap': 2, 'wade': 3, 'climb': 4, 'drop': 5, 'slide': 6}[kind]
            if kind == 'leap':
                z0 = ground_z(*a); floor[idx] = z0 + (MOAT_BOTTOM - z0) * u ** 1.6 + 1.1 * np.sin(np.pi * np.minimum(u * 1.25, 1.0)) * (1 - u)
            elif kind == 'wade': floor[idx] = MOAT_BOTTOM
            elif kind == 'climb': floor[idx] = MOAT_BOTTOM + (RAIL_TOP + 0.06 - MOAT_BOTTOM) * (u * u * (3 - 2 * u))
            elif kind == 'drop': floor[idx] = (RAIL_TOP + 0.06) * (1 - u) ** 2 + 0.0 * u
    # face the path: smooth heading, keep the clip's own small sway
    Hs = np.unwrap(Hd); Hs = mocap.smooth(Hs, 5.0)
    lim = math.radians(16); sway = lim * np.tanh((yo - ys) / lim)
    d = Hs + sway - yo
    Rz = np.zeros((n, 3, 3)); Rz[:, 0, 0] = np.cos(d); Rz[:, 0, 1] = -np.sin(d); Rz[:, 1, 0] = np.sin(d); Rz[:, 1, 1] = np.cos(d); Rz[:, 2, 2] = 1
    M = np.einsum('fij,fbjk->fbik', Rz, M)
    hips = hips.copy(); hips[:, :2] = mocap.smooth(P, 3.0)
    lp = {'Left': BZ.limb_points(T, me, ('LeftHand', 'LeftForeArm'), 2), 'Right': BZ.limb_points(T, me, ('RightHand', 'RightForeArm'), 2),
          'feet': BZ.limb_points(T, me, ('LeftFoot', 'LeftToeBase', 'RightFoot', 'RightToeBase'), 2)}
    M = BZ.ortho(mocap.smooth(M, 1.8)); M = BZ.flat_feet(T, M)
    # the lowest point (feet or knuckles) rests on the ground under him (or follows the leap / water / climb curve)
    Pk = mocap.target_fk(T, M, hips)
    low = np.min(np.stack([BZ.lowest(T, M, Pk, lp[s])[:, 2] for s in ('Left', 'Right', 'feet')], 1), 1)
    want = floor.copy()
    for f in range(n):
        if np.isnan(want[f]): want[f] = ground_z(hips[f, 0], hips[f, 1])
    dz = want - low
    dz = np.where(mode >= 2, mocap.smooth(dz, 2.2), mocap.smooth(dz, 3.5))
    hips[:, 2] += dz
    M = BZ.despike(M); M = BZ.ortho(M)
    hips = mocap.smooth(hips, 2.0)                    # heavy and steady: no hip jolts (motion scan)
    for c in CAST.values():
        for o in c['ms']: o.hide_viewport = False
    mocap.write_action(T, M, hips, F0, 'segD_bokito')
    # check which way he really faces in the first hold (head ahead of hips) and turn the whole motion if it's off
    Pk = mocap.target_fk(T, M, hips); fwd = Pk[0, T.map['Head'], :2] - Pk[0, T.map['Hips'], :2]
    off = math.atan2(math.sin(Hd[0] - yaw_of_dir(fwd)), math.cos(Hd[0] - yaw_of_dir(fwd)))
    print('G FACING check: wanted %.0f deg, got %.0f deg -> turn %.0f' % (math.degrees(Hd[0]), math.degrees(yaw_of_dir(fwd)), math.degrees(off)), flush=True)
    if abs(off) > math.radians(45):
        Rz = mocap.rot_axis('Z', off); M = np.einsum('ij,fbjk->fbik', Rz, M)
        mocap.write_action(T, M, hips, F0, 'segD_bokito')
        Pk = mocap.target_fk(T, M, hips); fwd = Pk[0, T.map['Head'], :2] - Pk[0, T.map['Hips'], :2]
        print('G FACING now %.0f deg' % math.degrees(yaw_of_dir(fwd)), flush=True)
    act = arm.animation_data.action
    for fc in list(act.fcurves):
        if any(fc.data_path.startswith('pose.bones["mixamorig:%s"]' % k) for k in ('Neck', 'Head')) and 'rotation' in fc.data_path:
            act.fcurves.remove(fc)
    for k in ('Neck', 'Head'):
        pb = arm.pose.bones.get('mixamorig:' + k)
        if pb: pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0)
    res.M, res.hips, res.action = M, hips, act; res.frames = (F0, F0 + n - 1); res.lp = lp; res.mode = mode
    G['res'] = res
    return stop, drag_end


STOP, DRAG_END = gorilla_motion()
blend_from_C(G, 'g', G['res'], 61.95)
_act = G['arm'].animation_data.action
for _fc in list(_act.fcurves):
    if any(_fc.data_path.startswith('pose.bones["mixamorig:%s"]' % k) for k in ('Neck', 'Head')) and 'rotation' in _fc.data_path:
        _act.fcurves.remove(_fc)
G['res'].action = _act
print('GORILLA done %.1f s' % (time.time() - t_start), flush=True)

# jaw: roars once as he lands on the path and as he reaches her (mouth only, keyed)
import g_gorilla
g_gorilla.key_jaw(G['arm'], [(t - 0.0, d_) for t, d_ in ((T0, 0), (72.9, 0), (73.2, 30), (73.9, 8), (77.0, 6), (77.3, 24), (77.7, 8), (77.9, 36), (78.3, 10), (80.0, 6), (80.6, 0))])
for fc in G['arm'].animation_data.action.fcurves:
    if 'Jaw' in fc.data_path:
        for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'


# ------------------------------------------------------------------ the attack (non-graphic): from behind his right arm comes
# over her neck and pulls her down (her Mixamo fall); he lets go and displays on his own while she falls and lands; then he
# bends down, his right hand locks on her nearest ankle and he drags her feet first for 1.3 s, her legs kicking
def _strip_head(arm):
    act = arm.animation_data.action
    for fc in list(act.fcurves):
        if any(fc.data_path.startswith('pose.bones["mixamorig:%s"]' % k) for k in ('Neck', 'Head')) and 'rotation' in fc.data_path:
            act.fcurves.remove(fc)
    for k in ('Neck', 'Head'):
        pb = arm.pose.bones.get('mixamorig:' + k)
        if pb: pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0)
    return act


def _seg_pt(p, a, b):
    ab = b - a; u = np.clip(((p - a) * ab).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-9), 0, 1)
    return np.linalg.norm(p - (a + ab * u[..., None]), axis=-1)


def g_arm_ik(T, M, hips, side, target, P=None):
    """arm IK for Bokito with a steady elbow: the pole is fixed out to his side and back (not taken from the current
    elbow, which flips when the arm is near straight: the motion scan showed 110 deg pops)"""
    if P is None: P = mocap.target_fk(T, M, hips)
    ia, ie, ih = T.map[side + 'Arm'], T.map[side + 'ForeArm'], T.map[side + 'Hand']
    sh, el, wr = P[:, ia], P[:, ie], P[:, ih]
    out = P[:, T.map['RightArm']] - P[:, T.map['LeftArm']]; out /= np.linalg.norm(out, axis=1, keepdims=True) + 1e-9
    if side == 'Left': out = -out
    fwd = np.cross(np.array([0, 0, 1.0]), out); fwd /= np.linalg.norm(fwd, axis=1, keepdims=True) + 1e-9
    pole = mocap.smooth(sh + out * 0.5 - fwd * 0.35 - np.array([0, 0, 0.2]), 3.0)
    new_el, new_wr = mocap.two_bone_ik(sh, el, wr, target, pole)
    M = M.copy()
    R1 = mocap.swing(el - sh, new_el - sh)
    el1 = sh + np.einsum('fij,fj->fi', R1, el - sh); wr1 = el1 + np.einsum('fij,fj->fi', R1, wr - el)
    R2 = mocap.swing(wr1 - el1, new_wr - el1)
    M[:, ia] = R1 @ M[:, ia]; M[:, ie] = R2 @ R1 @ M[:, ie]
    return M


HER_PTS = ('Hips', 'Spine1', 'Spine2', 'Neck', 'Head', 'LeftUpLeg', 'RightUpLeg', 'LeftLeg', 'RightLeg', 'LeftFoot', 'RightFoot')
HIS_PTS = ('Hips', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head', 'LeftUpLeg', 'RightUpLeg', 'LeftLeg', 'RightLeg', 'LeftFoot', 'RightFoot')


def separate(T, M, hips, gT, gM, gh, windows, min_d=0.5, passes=6):
    """push Bokito's hips sideways (xy) wherever his body (not his arms) comes closer than min_d to her body:
    his body never passes through her legs or hips (main thread's preview check). Smoothed in and out."""
    gh = gh.copy(); n = min(len(M), len(gM))
    Ph = mocap.target_fk(T, M, hips)
    her = np.stack([Ph[:n, T.map[k]] for k in HER_PTS if k in T.map], 1)
    her = np.concatenate([her, (Ph[:n, T.map['LeftUpLeg']] + Ph[:n, T.map['LeftLeg']])[:, None] / 2, (Ph[:n, T.map['RightUpLeg']] + Ph[:n, T.map['RightLeg']])[:, None] / 2,
                          (Ph[:n, T.map['LeftLeg']] + Ph[:n, T.map['LeftFoot']])[:, None] / 2, (Ph[:n, T.map['RightLeg']] + Ph[:n, T.map['RightFoot']])[:, None] / 2], 1)
    win = np.zeros(n)
    for a, b in windows: win[max(0, fr(a) - F0):min(n, fr(b) - F0)] = 1.0
    worst = 9.0
    for _ in range(passes):
        Pg = mocap.target_fk(gT, gM, gh)
        his = np.stack([Pg[:n, gT.map[k]] for k in HIS_PTS if k in gT.map], 1)
        d = his[:, :, None, :] - her[:, None, :, :]                  # [n, his, her, 3]
        dist = np.linalg.norm(d, axis=-1)
        off = np.zeros((n, 3))
        for f in np.flatnonzero(win > 0):
            i, j = np.unravel_index(dist[f].argmin(), dist[f].shape)
            dd = dist[f, i, j]
            if dd < min_d:
                v = d[f, i, j].copy(); v[2] = 0; nv = np.linalg.norm(v)
                v = v / nv if nv > 1e-4 else np.array([0, -1.0, 0])
                off[f] = v * (min_d - dd + 0.02)
        off = mocap.smooth(off, 4.0) * 2.0
        gh[:n, :2] += off[:, :2]
        Pg = mocap.target_fk(gT, gM, gh); his = np.stack([Pg[:n, gT.map[k]] for k in HIS_PTS if k in gT.map], 1)
        dist = np.linalg.norm(his[:, :, None, :] - her[:, None, :, :], axis=-1)
        worst = float(dist.min(axis=(1, 2))[win > 0].min()) if (win > 0).any() else 9.0
    print('SEPARATE: closest his body to her body in the attack windows now %.3f m (min %.2f)' % (worst, min_d), flush=True)
    return gh


ATTACK = {}
def attack():
    c = Y; res = c['res']; T = res.T; M, hips = res.M.copy(), res.hips.copy(); n = len(M)
    gr = G['res']; gT = gr.T; gM = gr.M.copy(); gh = gr.hips; m_ = min(n, len(gM))
    tt = np.arange(n) + F0
    env_ = lambda keys: np.interp(tt, [fr(t) for t, _ in keys], [v for _, v in keys])
    sm = lambda x: x * x * (3 - 2 * x)
    gh = separate(T, M, hips, gT, gM, gh, [(Y_PULL - 0.9, G_LOCK + 0.05)]); gr.hips = gh
    # 1) his right arm over her neck from behind (her left side), following her as she is pulled back; then he lets go
    P = mocap.target_fk(T, M, hips)
    lv = P[:, T.map['LeftArm']] - P[:, T.map['RightArm']]; lv[:, 2] = 0; lv /= np.linalg.norm(lv, axis=1, keepdims=True)
    fwd = np.stack([lv[:, 1], -lv[:, 0], np.zeros(n)], 1)
    neck = P[:, T.map['Neck']]
    over = neck + fwd * 0.05 + lv * 0.22 + np.array([0, 0, 0.0])      # his wrist on her left collarbone, forearm over her shoulder
    wN = sm(env_([(Y_PULL - 0.3, 0), (Y_PULL, 1), (Y_PULL + 0.2, 1), (Y_PULL + 0.55, 0)]))
    gP = mocap.target_fk(gT, gM, gh); tg = gP[:, gT.map['RightHand']].copy()
    tg[:m_] = tg[:m_] * (1 - wN[:m_, None]) + over[:m_] * wN[:m_, None]
    gM = mocap.arm_ik(gT, gM, gh, 'Right', tg, gP)
    # her hands fly up to his forearm at her neck as she is pulled (76.55-77.0), then go with the fall
    wH = sm(env_([(Y_PULL - 0.1, 0), (Y_PULL + 0.1, 1), (Y_PULL + 0.25, 1), (Y_PULL + 0.5, 0)]))
    for sd, sg in (('Left', 1.0), ('Right', -1.0)):
        P = mocap.target_fk(T, M, hips); ih = T.map[sd + 'Hand']
        hold = neck + fwd * 0.25 + lv * (0.08 * sg + 0.06) - np.array([0, 0, 0.01])
        M = mocap.arm_ik(T, M, hips, sd, P[:, ih] * (1 - wH[:, None]) + hold * wH[:, None], P)
    # 2) the drag: her body moves with his hips from the lock (her held ankle stays in his hand)
    ia, ib = fr(G_LOCK) - F0, min(fr(G_DRAG1) - F0, n - 1)
    disp = np.zeros((n, 3)); disp[:m_, :2] = gh[:m_, :2] - gh[ia, :2]
    disp[:ia] = 0; disp[ib:] = disp[ib]
    disp = mocap.smooth(disp, 3.0); disp[:ia] = 0
    hips = hips + disp
    side = YV['ankle_side']; other = 'Left' if side == 'Right' else 'Right'
    P = mocap.target_fk(T, M, hips); ia_ = T.map[side + 'Foot']
    wL = sm(env_([(G_LOCK - 0.05, 0), (G_LOCK + 0.3, 1), (G_DRAG1, 1), (G_DRAG1 + 0.45, 0)]))
    M = mocap.leg_ik(T, M, hips, side, P[:, ia_] + np.array([0, 0, 0.24]) * wL[:, None], P)      # held leg lifted by the ankle
    # the other leg kicks (knee drawn up and kicked out, ~2.4 a second), from as he bends down to just after the drag
    t_ = (tt - 1) / FPS
    ke = sm(env_([(78.3, 0), (78.5, 1), (G_DRAG1 + 0.1, 1), (G_DRAG1 + 0.7, 0)]))
    osc = 0.5 - 0.5 * np.cos(2 * np.pi * 2.4 * (t_ - 78.3))
    P = mocap.target_fk(T, M, hips); io = T.map[other + 'Foot']; hj = P[:, T.map[other + 'UpLeg']]
    k_ = (osc * ke)[:, None]
    M = mocap.leg_ik(T, M, hips, other, P[:, io] + (hj - P[:, io]) * 0.36 * k_ + np.array([0, 0, 0.14]) * k_, P)
    # the held leg wriggles a little too (smaller, out of phase)
    P = mocap.target_fk(T, M, hips); hj2 = P[:, T.map[side + 'UpLeg']]
    k2 = ((0.5 - 0.5 * np.cos(2 * np.pi * 2.4 * (t_ - 78.3) + np.pi)) * ke * 0.35)[:, None]
    M = mocap.leg_ik(T, M, hips, side, P[:, ia_] + (hj2 - P[:, ia_]) * 0.25 * k2, P)
    # D8 (Solo, Dec 22: 'she's moving around'): she fights him off while he bites: both legs kick out of phase, her body
    # twists and rocks side to side, her head turns, her free arm swings out at his chest (stops short of him) and back;
    # the hand she leans on stays planted on the ground.
    if os.environ.get('SEGD_STRUGGLE', '1') == '1':
        e8 = sm(np.clip(env_([(79.95, 0), (80.3, 1), (82.25, 1), (82.6, 0)]), 0, 1)); t8 = t_ - 79.95
        P0 = mocap.target_fk(T, M, hips); f81 = min(fr(81.0) - F0, n - 1)
        sup = 'Left' if P0[f81, T.map['LeftHand']][2] < P0[f81, T.map['RightHand']][2] else 'Right'
        free = 'Right' if sup == 'Left' else 'Left'; sup_hand = P0[:, T.map[sup + 'Hand']].copy()
        for lg, ph, amt in ((other, 0.0, 0.34), (side, np.pi, 0.26)):
            P = mocap.target_fk(T, M, hips); io = T.map[lg + 'Foot']; hj = P[:, T.map[lg + 'UpLeg']]
            k8 = ((0.5 - 0.5 * np.cos(2 * np.pi * 2.6 * t8 + ph)) * e8 * amt)[:, None]
            tgk = P[:, io] + (hj - P[:, io]) * k8 + np.array([0, 0, 0.10]) * k8
            # keep her boot clear of his hands and feet (centres >= 0.30 m apart, pushed out sideways)
            gPk = mocap.target_fk(gT, gM, gh); mk = min(n, len(gPk))
            for gb in ('LeftHand', 'RightHand', 'LeftFoot', 'RightFoot', 'LeftLeg', 'RightLeg', 'LeftForeArm', 'RightForeArm'):
                if gb not in gT.map: continue
                q = gPk[:mk, gT.map[gb]]; dxy = tgk[:mk, :2] - q[:, :2]; dd = np.linalg.norm(dxy, axis=1)
                near = (dd < 0.30) & (np.abs(tgk[:mk, 2] - q[:, 2]) < 0.30)
                tgk[:mk][near, :2] = q[near, :2] + dxy[near] / (dd[near, None] + 1e-6) * 0.30
            tgk = mocap.smooth(tgk, 1.5)
            M = mocap.leg_ik(T, M, hips, lg, tgk, P)
        P = mocap.target_fk(T, M, hips)
        up = P[:, T.map['Neck']] - P[:, T.map['Hips']]; up /= np.linalg.norm(up, axis=1, keepdims=True) + 1e-9
        twist = np.radians(16.0) * e8 * np.sin(2 * np.pi * 1.15 * t8)
        hturn = np.radians(22.0) * e8 * np.sin(2 * np.pi * 1.15 * t8 + 0.9)
        def _rot(ax, a):
            K_ = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
            return np.eye(3) + math.sin(a) * K_ + (1 - math.cos(a)) * K_ @ K_
        parts = [('Spine', 0.3), ('Spine1', 0.65), ('Spine2', 1.0), ('Neck', 1.0), ('Head', 1.0)]
        sh_ = [b for b in T.bnames if b.split(':')[-1].startswith(('LeftShoulder', 'RightShoulder', 'LeftArm', 'RightArm',
               'LeftForeArm', 'RightForeArm', 'LeftHand', 'RightHand'))]
        for f_ in np.flatnonzero(e8 > 1e-4):
            for k_, w_ in parts:
                if k_ not in T.map: continue
                a_ = twist[f_] * w_ + (hturn[f_] * (0.5 if k_ == 'Neck' else 1.0) if k_ in ('Neck', 'Head') else 0.0)
                M[f_, T.map[k_]] = _rot(up[f_], a_) @ M[f_, T.map[k_]]
            for nm in sh_:
                b_ = T.bnames.index(nm); M[f_, b_] = _rot(up[f_], twist[f_]) @ M[f_, b_]
        # free arm: flails up in front of her face to fend him off and back down to her chest, ~1.5 times a second
        # (kept on her side, only 0.12 m toward him, so it never meets his arms); the other hand stays planted
        gP8 = mocap.target_fk(gT, gM, gh); P = mocap.target_fk(T, M, hips); m8 = min(n, len(gP8))
        shp = P[:, T.map[free + 'Arm']]; chest = np.zeros_like(shp); chest[:m8] = gP8[:m8, gT.map['Spine2']]; chest[m8:] = chest[m8 - 1]
        dv = chest - shp; dv[:, 2] = 0; dv /= np.linalg.norm(dv, axis=1, keepdims=True) + 1e-9
        own = P[:, T.map['Spine2']] + (shp - P[:, T.map['Spine2']]) * 0.3 + up * 0.05
        sw = (0.5 - 0.5 * np.cos(2 * np.pi * 1.5 * t8 + 0.4))
        out_ = shp + up * 0.42 + dv * 0.12
        # hold the swing back wherever his arms are near the line from her shoulder to the raised hand
        gpts = []
        for gb in ('LeftArm', 'RightArm', 'LeftForeArm', 'RightForeArm', 'LeftHand', 'RightHand'):
            if gb in gT.map:
                q = np.zeros_like(shp); q[:m8] = gP8[:m8, gT.map[gb]]; q[m8:] = q[m8 - 1]; gpts.append(q)
        for a_, b_ in (('LeftArm', 'LeftForeArm'), ('LeftForeArm', 'LeftHand'), ('RightArm', 'RightForeArm'), ('RightForeArm', 'RightHand')):
            if a_ in gT.map and b_ in gT.map:
                q = np.zeros_like(shp); q[:m8] = (gP8[:m8, gT.map[a_]] + gP8[:m8, gT.map[b_]]) / 2; q[m8:] = q[m8 - 1]; gpts.append(q)
        dmin = np.full(n, 9.0)
        for s_ in np.linspace(0.3, 1.0, 5):
            pt = shp + (out_ - shp) * s_
            for q in gpts: dmin = np.minimum(dmin, np.linalg.norm(pt - q, axis=1))
        fac = mocap.smooth(np.clip((dmin - 0.26) / 0.2, 0.0, 1.0), 2.0)
        tgt8 = own * (1 - (sw * fac)[:, None]) + out_ * (sw * fac)[:, None]
        ih = T.map[free + 'Hand']
        M = mocap.arm_ik(T, M, hips, free, P[:, ih] * (1 - e8[:, None]) + tgt8 * e8[:, None], P)
        P = mocap.target_fk(T, M, hips); ih = T.map[sup + 'Hand']
        M = mocap.arm_ik(T, M, hips, sup, P[:, ih] * (1 - e8[:, None]) + sup_hand * e8[:, None], P)
        print('D8 STRUGGLE support hand', sup, 'free hand', free, flush=True)
    M = mocap.fix_arms(T, M, hips, mocap.capsule_radii(T))
    res.M, res.hips = M, hips
    mocap.write_action(T, M, hips, F0, 'segD_yvonne'); res.action = c['arm'].animation_data.action
    mocap.fix_floor(c['arm'], res, tol=0.004, every=2)
    gh = separate(T, res.M, res.hips, gT, gM, gh, [(G_LOCK - 0.05, 84.6)]); gr.hips = gh
    # 3) his right hand locks on her held ankle only once she is down (bends down 78.15-78.5, drag 78.5-79.8, lets go)
    ank = bones_world(c['arm'], side + 'Foot', range(F0, F0 + n))
    wG = sm(env_([(G_LOCK - 0.35, 0), (G_LOCK, 1), (G_DRAG1, 1), (G_DRAG1 + 0.25, 0)]))      # lets go before stepping to her
    gP = mocap.target_fk(gT, gM, gh); tg = gP[:, gT.map['RightHand']].copy()
    tg[:m_] = tg[:m_] * (1 - wG[:m_, None]) + ank[:m_] * wG[:m_, None]
    gM = mocap.arm_ik(gT, gM, gh, 'Right', tg, gP)
    gP = mocap.target_fk(gT, gM, gh)
    lock = (wG[:m_] > 0.99)
    err = np.linalg.norm(gP[:m_, gT.map['RightHand']] - ank[:m_], axis=1)[lock]
    # his forearm vs her head (radius ~0.11 m) during the arm over her neck
    Pm = mocap.target_fk(T, M, hips); head = Pm[:m_, T.map['Head']] + (Pm[:m_, T.map['Head']] - Pm[:m_, T.map['Neck']]) * 0.6
    fa_ = _seg_pt(head, gP[:m_, gT.map['RightForeArm']], gP[:m_, gT.map['RightHand']])
    ua_ = _seg_pt(head, gP[:m_, gT.map['RightArm']], gP[:m_, gT.map['RightForeArm']])
    win = (wN[:m_] > 0.01)
    ATTACK.update(lock_err=float(err.max()) if len(err) else -1, head_arm=float(min(fa_[win].min(), ua_[win].min())))
    print('ATTACK ankle lock error max %.3f m; his arm to her head min %.3f m (head radius ~0.11)' % (ATTACK['lock_err'], ATTACK['head_arm']), flush=True)
    # his right arm where the reach starts/ends (grab, end of the drag): spread fast elbow turns over a few frames (scan pops)
    arm_b = [gT.map[k] for k in ('RightShoulder', 'RightArm', 'RightForeArm', 'RightHand') if k in gT.map]
    for t_a, t_b in ((Y_PULL - 0.45, Y_PULL + 0.8), (G_LOCK - 0.4, G_LOCK + 0.2), (G_DRAG1 - 0.15, G_DRAG1 + 0.8)):
        i_a, i_b = max(0, fr(t_a) - F0), min(len(gM), fr(t_b) - F0)
        for b_ in arm_b:
            sm_ = BZ.ortho(mocap.smooth(gM[:, b_], 3.0))
            w_ = np.zeros(len(gM)); w_[i_a:i_b] = 1.0; w_ = mocap.smooth(w_, 3.0)
            gM[:, b_] = mocap.slerp_mats(gM[:, b_], sm_, w_)
    gr.M = gM; mocap.write_action(gT, gM, gh, F0, 'segD_bokito'); gr.action = _strip_head(G['arm'])
    # D8 'he bit her again and again': chest and head dip down to her and up, ~1.3 times a second (non-graphic)
    gP = mocap.target_fk(gT, gM, gh); ng_ = len(gM); t_g = (np.arange(ng_) + F0 - 1) / FPS
    env_b = np.interp(t_g, [G_BITE0 - 0.1, G_BITE0 + 0.2, 82.4, 82.7], [0, 1, 1, 0]); env_b = env_b * env_b * (3 - 2 * env_b)
    dip = np.radians(24.0) * env_b * (0.5 - 0.5 * np.cos(2 * np.pi * 1.3 * (t_g - (G_BITE0 - 0.1))))
    rgt = gP[:, gT.map['RightArm']] - gP[:, gT.map['LeftArm']]; rgt[:, 2] = 0; rgt /= np.linalg.norm(rgt, axis=1, keepdims=True) + 1e-9
    for k_, sh_ in (('Spine', 0.25), ('Spine1', 0.35), ('Spine2', 0.4)):
        if k_ not in gT.map: continue
        b_ = gT.map[k_]; acc = np.cumsum([0.25, 0.35, 0.4])[['Spine', 'Spine1', 'Spine2'].index(k_)]
        for f_ in np.flatnonzero(dip > 1e-4):
            if True:
                ax = rgt[f_]; a_ = -dip[f_] * acc; K_ = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
                R_ = np.eye(3) + math.sin(a_) * K_ + (1 - math.cos(a_)) * K_ @ K_
            gM[f_, b_] = R_ @ gM[f_, b_]
    for k_ in ('Neck', 'Head'):                   # head keeps facing down along with the chest (same world turn as Spine2)
        if k_ in gT.map:
            b_ = gT.map[k_]
            for f_ in np.flatnonzero(dip > 1e-4):
                ax = rgt[f_]; a_ = -dip[f_]; K_ = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
                gM[f_, b_] = (np.eye(3) + math.sin(a_) * K_ + (1 - math.cos(a_)) * K_ @ K_) @ gM[f_, b_]
    gr.M = gM; mocap.write_action(gT, gM, gh, F0, 'segD_bokito'); gr.action = _strip_head(G['arm'])
    # bite clearance: his head/neck/chest at the bottom of each dip vs her body (nothing goes through her)
    gP = mocap.target_fk(gT, gM, gh); Pm = mocap.target_fk(T, res.M, res.hips); k3 = min(len(gP), len(Pm))
    hb_ = np.stack([gP[:k3, gT.map[b]] for b in ('Head', 'Neck', 'Spine2') if b in gT.map], 1)
    her_ = np.stack([Pm[:k3, T.map[b]] for b in HER_PTS if b in T.map], 1)
    dd_ = np.linalg.norm(hb_[:, :, None] - her_[:, None], axis=-1).min(axis=(1, 2))
    bw = dip[:k3] > np.radians(2)
    print('BITE his head/chest to her body: min %.3f m, at deepest dips %.3f m' % (dd_[bw].min() if bw.any() else -1,
          dd_[dip[:k3] > np.radians(20)].min() if (dip[:k3] > np.radians(20)).any() else -1), flush=True)
    ATTACK['bite_clear'] = float(dd_[bw].min()) if bw.any() else -1
    # D8 struggle: her hands and feet vs his limbs/body bones (centres; his limbs ~0.15 m, hers ~0.06 m thick)
    w8 = np.zeros(k3, bool); w8[max(0, fr(80.0) - F0):min(k3, fr(82.4) - F0)] = True
    hisL = [b for b in ('Hips', 'Spine', 'Spine1', 'Spine2', 'LeftArm', 'RightArm', 'LeftForeArm', 'RightForeArm', 'LeftHand', 'RightHand',
                        'LeftUpLeg', 'RightUpLeg', 'LeftLeg', 'RightLeg', 'LeftFoot', 'RightFoot') if b in gT.map]
    herL = [b for b in ('LeftHand', 'RightHand', 'LeftForeArm', 'RightForeArm', 'LeftFoot', 'RightFoot', 'LeftLeg', 'RightLeg') if b in T.map]
    gs_ = np.stack([gP[:k3, gT.map[b]] for b in hisL], 1); ys_ = np.stack([Pm[:k3, T.map[b]] for b in herL], 1)
    dl_ = np.linalg.norm(ys_[:, :, None] - gs_[:, None], axis=-1)
    if w8.any():
        i_, j_, k_ = np.unravel_index(np.argmin(np.where(w8[:, None, None], dl_, 9)), dl_.shape)
        print('D8 LIMBS her %s to his %s min %.3f m at frame %d' % (herL[j_], hisL[k_], dl_[i_, j_, k_], i_ + F0), flush=True)
    gP = mocap.target_fk(gT, gM, gh); wrist = gP[:, gT.map['RightHand']]
    M2, h2 = res.M.copy(), res.hips.copy(); P2 = mocap.target_fk(T, M2, h2); ia2 = T.map[side + 'Foot']
    k_ = min(len(M2), len(wrist)); tgt2 = P2[:, ia2].copy()
    tgt2[:k_] = tgt2[:k_] * (1 - wG[:k_, None]) + wrist[:k_] * wG[:k_, None]
    M2 = mocap.leg_ik(T, M2, h2, side, tgt2, P2)
    res.M = M2; mocap.write_action(T, M2, h2, F0, 'segD_yvonne'); res.action = c['arm'].animation_data.action
    P2 = mocap.target_fk(T, M2, h2); e2 = np.linalg.norm(P2[:k_, ia2] - wrist[:k_], axis=1)[wG[:k_] > 0.99]
    print('ATTACK ankle glued: her ankle to his wrist max %.3f m while locked' % (e2.max() if len(e2) else -1), flush=True)
    for t_ in (78.4, 78.9, 79.4, 79.9, 80.3, 80.6, 81.0, 82.0):
        f_ = fr(t_)
        print('TRACK %.1f her hips %s (array %s) his hips %s' % (t_, np.round(bones_world(Y['arm'], 'Hips', [f_])[0], 2),
              np.round(h2[min(f_ - F0, len(h2) - 1)], 2), np.round(bones_world(G['arm'], 'Hips', [f_])[0], 2)), flush=True)
attack()


def level_heads(c, t0, t1, ease=0.3, keep=0.25):
    """the head stays upright: per frame it keeps its yaw (where it looks) and only `keep` of its pitch/roll from the
    clip (the clips tip some heads back). Eased in/out over `ease` s. Keyed every frame."""
    from mathutils import Matrix
    arm = c['arm']; hb = next((b for b in arm.pose.bones if b.name.split(':')[-1] in ('Head', 'CC_Base_Head')), None)
    if hb is None: return
    hb.rotation_mode = 'QUATERNION'
    Rw = arm.matrix_world.to_quaternion().to_matrix()
    for f in range(fr(t0), fr(t1) + 1):
        t = (f - 1) / FPS; w = min(1.0, (t - t0) / ease, (t1 - t) / ease); w = max(0.0, w); w = w * w * (3 - 2 * w)
        sc.frame_set(f)
        Rr = Rw @ hb.bone.matrix_local.to_3x3().normalized(); Rp = Rw @ hb.matrix.to_3x3().normalized()
        D = Rp @ Rr.inverted(); fw = D @ Vector((0, -1, 0)); yaw = math.atan2(fw.x, -fw.y)
        Dl = Matrix.Rotation(yaw, 3, 'Z')
        Dq = Dl.to_quaternion().slerp(D.to_quaternion(), keep)
        Dq = D.to_quaternion().slerp(Dq, w)
        N = Rw.inverted() @ Dq.to_matrix() @ Rr
        sc_ = hb.matrix.to_scale(); m = N.to_4x4() @ Matrix.Diagonal((*sc_, 1)); m.translation = hb.matrix.translation; hb.matrix = m
        bpy.context.view_layer.update(); hb.keyframe_insert('rotation_quaternion', frame=f)


for c_, a_, b_ in ((Y, 62.2, 77.25), (H, 62.2, T1 + 0.5), (V1, 61.5, T1 + 0.5), (V2, 61.5, T1 + 0.5), (V3, 61.5, T1 + 0.5),
                   (KP0, 80.5, T1 + 0.5), (KP1, 80.5, T1 + 0.5)):
    level_heads(c_, a_, b_)
print('HEADS levelled %.1f s' % (time.time() - t_start), flush=True)
# motion scan: the husband's fast arm gestures while arguing and his legs in the run: smooth the fastest turns (no pops)
import bk_motion_scan as _BMS
_BMS.smooth_bones(H['arm'], ['Clavicle', 'Upperarm', 'Forearm', 'Hand'], fr(79.5), fr(83.2), sigma=2.5)
_BMS.smooth_bones(H['arm'], ['Thigh', 'Calf', 'Foot', 'Toe'], fr(73.9), fr(77.0), sigma=1.5)



# ------------------------------------------------------------------ faces (Solo's face clips at the peaks, calm shapes between)
def faces():
    # Yvonne: still smiling at the window (C's end), calm walking, "oh!" at the splash, scream as he comes, wince
    key_face(Y, 'warm_smile', T0); key_face(Y, 'warm_smile', 63.2); key_face(Y, 'small_smile', 65.0); key_face(Y, 'neutral', 67.2)
    key_face(Y, 'neutral', 69.2); face_cap(Y, '20261220_163502', 69.6, ('jawOpen',), pre=0.3, post=1.0, gain=0.55)
    key_face(Y, 'alarmed', 71.9); key_face(Y, 'alarmed', 74.6)
    face_cap(Y, '20261220_163704', 77.35, ('jawOpen', 'mouthStretchLeft'), pre=0.5, post=1.2, gain=0.7)
    key_face(Y, 'wince', 78.6); key_face(Y, 'wince', 79.7); key_face(Y, 'scream', 80.0)
    # D8 (Solo, Dec 22): she screams while he bites (Solo's own scream clip, entered close to its peak so no calm
    # lead-in reads as a smile; full scream shapes after)
    face_cap(Y, '20261220_163704', 80.05, ('jawOpen', 'mouthStretchLeft'), pre=0.1, post=0.95, gain=1.0)   # jaw open from 79.95
    # Rocketbox: the scream shape keys open the lips only; the jaw bone opens the mouth. From 79.9 s keep the jaw at
    # least well open (eased in) so her first frames read as a scream, not a stretched grin.
    jb = Y['arm'].pose.bones.get('Bip01 MJaw')
    if jb is not None:
        fc = next((f_ for f_ in Y['arm'].animation_data.action.fcurves if 'Bip01 MJaw' in f_.data_path and 'rotation_euler' in f_.data_path and f_.array_index == 2), None)
        for f_ in range(fr(79.8), fr(80.5) + 1):
            cur = fc.evaluate(f_) if fc else 0.0
            w_ = min(1.0, max(0.0, (f_ - fr(79.8)) / max(1, fr(80.0) - fr(79.8))))
            jb.rotation_mode = 'XYZ'; jb.rotation_euler = (0, 0, max(cur, w_ * math.radians(0.6 * C.RB_JAW_DEG)))
            jb.keyframe_insert('rotation_euler', frame=f_)
    key_face(Y, 'scream', 81.05); key_face(Y, 'shock', 81.35); key_face(Y, 'scream', 81.6); key_face(Y, 'scream', 82.0)
    key_face(Y, 'shock', 82.2); key_face(Y, 'scream', 82.45); key_face(Y, 'wince', 83.0); key_face(Y, 'wince', T1 + 1.5)
    key_face(H, 'small_smile', T0); key_face(H, 'neutral', 66.5); key_face(H, 'neutral', 69.3)
    key_face(H, 'startled', 69.75)
    key_face(H, 'startled', 71.6); key_face(H, 'startled', 76.6)
    key_face(H, 'startled', 79.6); key_face(H, 'shout', 79.95)
    key_face(H, 'shout', 82.3); key_face(H, 'startled', 82.8); key_face(H, 'startled', T1 + 1.5)
    for c, tt in ((V1, 73.1), (V3, 73.05), (V2, 73.25)):
        key_face(c, 'neutral', T0); key_face(c, 'neutral', 69.45); key_face(c, 'alarmed', 69.85); key_face(c, 'alarmed', tt - 0.4)
        face_cap(c, '20261220_163704', tt + 0.25, ('jawOpen', 'mouthStretchLeft'), pre=0.4, post=0.9, gain=0.7)
        key_face(c, 'alarmed', tt + 1.6); key_face(c, 'alarmed', 79.7)
        face_cap(c, '20261220_163704', 80.6 + 0.15 * (c is V2), ('jawOpen', 'mouthStretchLeft'), pre=0.45, post=1.6, gain=0.7)
        key_face(c, 'alarmed', 83.0); key_face(c, 'alarmed', T1 + 1.5)
    for c in (KP0, KP1):
        key_face(c, 'neutral', T0); key_face(c, 'alarmed', 82.4); key_face(c, 'alarmed', T1 + 1.5)
    # blinks for everyone in calm moments
    for c, ts in ((Y, (62.6, 65.9, 68.4)), (H, (63.4, 66.4, 68.9)), (V1, (63.0, 67.0, 70.5)), (V2, (64.0, 68.0, 71.0)), (V3, (62.0, 66.0, 70.0))):
        if c['kind'] == 'cc': names = ['Eye_Blink_L', 'Eye_Blink_R']
        else: names = [n for n in (c['ms'][0].data.shape_keys.key_blocks.keys() if c['ms'][0].data.shape_keys else []) if 'EyeBlink' in n or n.startswith('eyeBlink')]
        for o in c['ms']:
            sk = o.data.shape_keys if o.type == 'MESH' else None
            if not sk: continue
            for t in ts:
                for nm in names:
                    if nm not in sk.key_blocks: continue
                    kb = sk.key_blocks[nm]
                    for df, v in ((-3, None), (-1, 1.0), (0, 1.0), (2, None)):
                        f = fr(t) + df
                        if v is None: sc.frame_set(f); kb.keyframe_insert('value', frame=f)
                        else: kb.value = v; kb.keyframe_insert('value', frame=f)
faces()
print('FACES done %.1f s' % (time.time() - t_start), flush=True)

# ------------------------------------------------------------------ splash
SPLASH = FX.water_splash(Vector((JF.x, -8.85, WATER_Z)), fr(69.4), size=2.6, water=A['water'])
# bigger and whiter: the clear droplets read as grey blobs against the sky at preview samples -> white water on them too
_ww = next((o.data.materials[0] for o in bpy.data.objects if o.name.startswith('fx_splash_sheet') and o.data.materials), None)
if _ww is not None:
    for _o in bpy.data.objects:
        if _o.name.startswith('fx_drop') and _o.type == 'MESH' and _o.data.materials: _o.data.materials[0] = _ww

# ------------------------------------------------------------------ camera (one continuous camera, no cuts)
# D8 'bit her again and again': from her far side, his face coming down over her (her body hides the contact), his head going down to her and up;
# the husband shouting further off. Non-graphic.
_hh = bones_world(G['arm'], 'Spine2', [fr(81.0)])[0]; _ga = bones_world(Y['arm'], 'Hips', [fr(81.0)])[0]
_d = _hh[:2] - _ga[:2]; _d /= np.linalg.norm(_d)
_r = math.radians(35); _nd = -_d; _dr = np.array([_nd[0] * math.cos(_r) - _nd[1] * math.sin(_r), _nd[0] * math.sin(_r) + _nd[1] * math.cos(_r)])
_mid = (_hh + _ga) / 2
D8_CAM = ((float(_ga[0] + _dr[0] * 2.8), float(_ga[1] + _dr[1] * 2.8), 1.45), (float(_mid[0]), float(_mid[1]), 0.75),
          (float(_ga[0] + _dr[0] * 2.3), float(_ga[1] + _dr[1] * 2.3), 1.35))     # from her far side: his face over her, her body hides the contact
print('D8 his chest', np.round(_hh, 2), 'her hips', np.round(_ga, 2), 'cam', D8_CAM, flush=True)
# Zack D takes (TAKES.md): one move per take, a cut (camera jump) at each take boundary; assembly adds ZOOM/WHIP/DISS
TAKES = [   # (take, t0, t1, [(t, loc, target, lens, ease), ...])
    ('D1', 62.4, 64.9, [(62.4, (-6.0, -26.0, 13.0), (-0.5, -10.6, 1.2), 28, 'lin'), (64.9, (-4.4, -19.0, 5.0), (-0.5, -10.6, 1.3), 30, 'lin')]),   # high crane drop
    ('D2', 64.9, 68.3, [(64.9, (-2.9, -12.9, 0.85), (-0.4, -10.7, 1.35), 30, 'lin'), (68.3, (-5.0, -13.4, 0.8), (-2.3, -11.7, 1.2), 30, 'lin')]),  # leads in front, low
    ('D3', 68.3, 70.9, [(68.3, (-5.3, -12.35, 1.65), (-2.2, -11.8, 1.3), 30, 'lin'), (69.3, (-5.2, -12.45, 1.66), (-2.6, -11.8, 1.3), 31, 'lin'),
                        (69.75, (-5.1, -12.55, 1.68), (9.6, -9.2, 0.9), 42, 'eio'), (70.9, (-4.9, -12.7, 1.72), (10.0, -9.3, 0.9), 50, 'lin')]),   # over-shoulder, swing to the splash
    ('D4', 70.9, 74.0, [(70.9, (13.9, -13.7, 0.45), (10.0, -10.3, 1.3), 24, 'lin'), (72.75, (14.1, -13.85, 0.95), (10.0, -10.9, 1.25), 26, 'lin'),
                        (73.05, (14.15, -13.9, 1.05), (10.0, -11.2, 1.15), 38, 'eo'), (74.0, (14.4, -14.0, 1.5), (9.9, -11.3, 1.0), 40, 'lin')]),  # low rise, fast zoom once he's over
    ('D5', 74.0, 75.9, [(74.0, (6.3, -13.0, 0.7), (9.6, -11.5, 0.9), 26, 'lin'), (75.0, (2.1, -13.1, 0.7), (5.4, -11.6, 0.9), 26, 'lin'),
                        (75.9, (-3.7, -13.2, 0.7), (-0.6, -11.8, 0.9), 26, 'lin')]),      # running ahead of him, low on the lawn side, looking back at his face
    ('D6', 75.9, 78.1, [(75.9, (-7.6, -13.4, 1.25), (-4.8, -12.1, 1.1), 30, 'lin'), (78.1, (-9.4, -13.6, 1.2), (-6.2, -12.4, 0.8), 28, 'lin')]),   # tracking in front of her
    ('D7', 78.1, 80.0, [(78.1, (-4.6, -16.9, 1.45), (-6.2, -12.9, 0.3), 30, 'lin'), (80.0, (-7.7, -16.85, 1.5), (-6.3, -13.4, 0.3), 30, 'lin')]),  # slow slide behind the bench
    ('D8', 80.0, 82.3, [(80.0, D8_CAM[0], D8_CAM[1], 30, 'lin'), (82.3, D8_CAM[2], D8_CAM[1], 34, 'lin')]),                                        # push on the faces
    ('D9', 82.3, 84.4, [(82.3, (-6.0, -12.8, 15.0), (-6.0, -12.79, 0.0), 28, 'lin'), (84.4, (-5.0, -12.6, 12.6), (-5.0, -12.59, 0.0), 28, 'lin'),
                        (92.0, (-1.4, -12.0, 3.6), (-1.4, -11.99, 0.0), 28, 'lin')]),                                                      # top-down aerial
]
CAM_KEYS = []
for i_, (nm_, a_, b_, ks_) in enumerate(TAKES):
    nxt = TAKES[i_ + 1][1] if i_ + 1 < len(TAKES) else None
    for (t, l, g, ln, e) in ks_:
        if nxt is not None and abs(t - nxt) < 1e-6: t = nxt - 0.5 / FPS          # the take's last key sits just before the cut
        CAM_KEYS.append((t, Vector(l), Vector(g), ln, e))
CUTS = [(nm_, fr(a_)) for nm_, a_, b_, ks_ in TAKES]
print('CUTS', CUTS, flush=True)
CAM = bk_cam.build(CAM_KEYS, FPS, F0 - 3, F1 + 45, name='SegD_Cam')
# nothing in front of / through the lens: set dressing (plants, ferns, shrubs, rocks) within 1.3 m of the camera path is removed
_cp = [bk_cam.sample(CAM_KEYS, (f - 1) / FPS)[0] for f in range(F0 - 3, F1 + 4)]
_gone = []
for o in list(A['collection'].all_objects):
    if o.type == 'EMPTY' and o.instance_collection is not None and any(k in o.instance_collection.name.lower() for k in ('fern', 'shrub', 'calathea', 'pachira')):
        q = o.matrix_world.translation; r_ = 1.0 + 0.8 * max(o.matrix_world.to_scale())
        if any(math.hypot(p.x - q.x, p.y - q.y) < r_ and p.z < 3.5 for p in _cp): _gone.append(o.name); bpy.data.objects.remove(o)
        continue
    if o.type != 'MESH' or not any(k in o.name.lower() for k in ('fern', 'shrub', 'calathea', 'pachira', 'plant', 'rock', 'boulder', 'bush', 'leaf', 'leaves')): continue
    bb = [o.matrix_world @ Vector(b) for b in o.bound_box]; lo = Vector([min(p[i] for p in bb) for i in range(3)]); hi = Vector([max(p[i] for p in bb) for i in range(3)])
    if (hi - lo).length > 6: continue
    for p in _cp:
        q = Vector([min(max(p[i], lo[i]), hi[i]) for i in range(3)])
        if (q - p).length < 1.3: _gone.append(o.name); bpy.data.objects.remove(o); break
print('CAMERA CLEAR: removed dressing', _gone, flush=True)
# soft fill near the camera so faces aren't dark (face shots), follows the camera
fl = bpy.data.lights.new('segD_fill', 'AREA'); fl.energy = 60; fl.size = 1.5
flo = bpy.data.objects.new('segD_fill', fl); sc.collection.objects.link(flo); flo.parent = CAM; flo.location = (0.4, 0.3, 0.2)
flo.visible_camera = False; flo.visible_glossy = False; flo.visible_transmission = False     # it showed as a white rectangle in the glass
def gorilla_lights():
    coll = bpy.data.collections.new('segD_gorilla_lit')
    for o in G['ms']: coll.objects.link(o)
    hp = G['res'].hips; n = len(hp)
    made = []
    for name, energy, size, col_ in (('segD_g_key', 120.0, 2.2, (1.0, 0.95, 0.88)), ('segD_g_rim', 260.0, 1.2, (0.9, 0.95, 1.0)), ('segD_g_lift', 40.0, 3.0, (1.0, 1.0, 1.0))):
        L = bpy.data.lights.new(name, 'AREA'); L.energy = energy; L.size = size; L.color = col_
        o = bpy.data.objects.new(name, L); sc.collection.objects.link(o)
        o.light_linking.receiver_collection = coll
        o.visible_camera = False; o.visible_glossy = False; o.visible_transmission = False
        made.append(o)
    for i in range(0, n, 2):
        f = F0 + i; t = (f - 1) / FPS
        cl, ct = bk_cam.sample(CAM_KEYS, t)[:2]
        h = Vector(hp[i]); v = Vector((cl.x - h.x, cl.y - h.y, 0)); v = v.normalized() if v.length > 1e-3 else Vector((0, -1, 0))
        side = Vector((-v.y, v.x, 0))
        for o, pos in ((made[0], h + (v * 0.8 + side * 0.6).normalized() * 2.4 + Vector((0, 0, 1.6))),
                       (made[1], h - v * 2.2 + side * -0.5 + Vector((0, 0, 1.9))),
                       (made[2], h + v * 2.0 + Vector((0, 0, -0.1 + 0.9)))):
            o.location = pos
            o.rotation_euler = (h + Vector((0, 0, 0.5)) - pos).to_track_quat('-Z', 'Y').to_euler()
            o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
    print('GORILLA lights keyed', flush=True)
import bk_gorilla
bk_gorilla.light_rig(G, CAM, 'segD_bokito')
# soft face light: follows his head, from the camera side and a little below the brow, so his brow, eyes and mouth read
# (light-linked to the gorilla only; invisible to camera). Strength env GFACE watts.
def face_light(g, cam, name='segD_bokito', watts=float(os.environ.get('GFACE', 30.0))):
    arm = g['arm']; hb = next((b.name for b in arm.pose.bones if b.name.split(':')[-1] == 'Head'), None)
    piv = bpy.data.objects.new(name + '_face_pivot', None); sc.collection.objects.link(piv)
    c_ = piv.constraints.new('COPY_LOCATION'); c_.target = arm
    if hb: c_.subtarget = hb
    c_ = piv.constraints.new('LOCKED_TRACK'); c_.target = cam; c_.track_axis = 'TRACK_Y'; c_.lock_axis = 'LOCK_Z'
    L = bpy.data.lights.new(name + '_face', 'AREA'); L.energy = watts; L.size = 0.9; L.color = (1.0, 0.95, 0.88)
    o = bpy.data.objects.new(L.name, L); sc.collection.objects.link(o); o.parent = piv; o.location = (0.15, 1.1, -0.3)
    t_ = o.constraints.new('TRACK_TO'); t_.target = piv; t_.track_axis = 'TRACK_NEGATIVE_Z'; t_.up_axis = 'UP_Y'
    o.visible_camera = False; o.visible_glossy = False; o.visible_transmission = False
    coll = bpy.data.collections.get(name + '_light_receivers')
    try:
        if coll: o.light_linking.receiver_collection = coll
    except Exception as e: print('FACE light linking not available:', e, flush=True)
    print('FACE light on', hb, watts, 'W', flush=True)
face_light(G, CAM)
sc.frame_start, sc.frame_end = F0, F1
K.render_settings(sc, samples=int(os.environ.get('SEGD_SAMPLES', 64)))
sc.render.resolution_percentage = int(os.environ.get('SEGD_PCT', 100))
sc.render.image_settings.file_format = 'PNG'
print('SCENE ready %.1f s' % (time.time() - t_start), flush=True)

STILLS = [
    (63.65, 'D1_crane_drop'), (68.0, 'D2_walk_away_together'), (69.65, 'D3_splash_everyone_reacts'), (72.1, 'D4_over_the_wall_rail'),
    (73.2, 'D4_roar'), (75.0, 'D5_charge_everyone_runs'), (77.4, 'D6_grabbed_neck_pull'), (79.2, 'D7_dragged_behind_bench'),
    (80.2, 'D8_scream_start'), (80.5, 'D8_scream'), (81.15, 'D8_bite_head_up'), (81.55, 'D8_bite_head_down'), (82.0, 'D8_struggle'), (83.4, 'D9_keepers_topdown'),
]


def goto(f):
    """step frame by frame near the splash so its particles simulate"""
    fs = fr(69.4) - 2
    if fs <= f <= fs + 80:
        for k in range(fs - 1, f + 1): sc.frame_set(k)
    else: sc.frame_set(f)


def project(p):
    from bpy_extras.object_utils import world_to_camera_view
    v = world_to_camera_view(sc, CAM, Vector(p)); return (round(v.x, 2), round(1 - v.y, 2), round(v.z, 1))


def head_of(c):
    nm = 'Head'
    pb = next((b for b in c['arm'].pose.bones if b.name.split(':')[-1] in (nm, 'CC_Base_Head')), None)
    return c['arm'].matrix_world @ pb.head if pb else c['arm'].matrix_world.translation


if MODE in ('proj', 'stills'):
    for t in (69.4, 70.5, 72.9, 74.0, 75.0, 75.9, 76.6, 77.3, 78.1, 78.6, 79.2, 79.9, 81.0, 82.3, 83.4, 84.4):
        f = fr(t); row = []
        for c in (Y, H, G):
            h_ = bones_world(c['arm'], 'Hips' if c is not H else 'CC_Base_Hip', [f])[0] if c is not H else np.array(c['arm'].matrix_world @ next(b for b in c['arm'].pose.bones if b.name.split(':')[-1] == 'CC_Base_Hip').head)
            row.append('%s(%.2f,%.2f,%.2f)' % (c['name'][:3], *h_))
        print('POS %.2f' % t, ' '.join(row), flush=True)
    if os.environ.get('SEGD_ONLY'): STILLS = [s_ for s_ in STILLS if os.environ['SEGD_ONLY'] in s_[1]]
    for t, what in STILLS:
        goto(fr(t))
        row = ['%s:%s' % (c['name'][:3], project(head_of(c))) for c in list(CAST.values()) + [G]] + ['bench:%s' % (project(Vector((1.5, -14.05, 0.6))),)]
        print('PROJ %.1f %-24s' % (t, what), ' '.join(row), 'splash', project(Vector((JF.x, -8.85, 0.8))), flush=True)

if MODE == 'stills':
    want = [float(a) for a in ARGS[1:]]
    from PIL import Image
    for t, what in STILLS:
        if want and not any(abs(t - w_) < 0.05 for w_ in want): continue
        goto(fr(t))
        p = OUT_STILLS + 'segD_%.1fs_%s.png' % (t, what); sc.render.filepath = p
        t_ = time.time(); bpy.ops.render.render(write_still=True)
        Image.open(p).convert('RGB').save(OUT_WIP + 'segD_%.1fs_%s.jpg' % (t, what), quality=90)
        print('STILL', p, '%.0f s' % (time.time() - t_), flush=True)

elif MODE == 'frames':
    f0, f1, od = int(ARGS[1]), int(ARGS[2]), ARGS[3]; os.makedirs(od, exist_ok=True)
    if os.environ.get('RES'):                           # RENDER.md: RES=960x540 SAMPLES=20
        rx, ry = map(int, os.environ['RES'].lower().split('x')); sc.render.resolution_x, sc.render.resolution_y = rx, ry
        sc.render.resolution_percentage = 100
    if os.environ.get('SAMPLES'): sc.cycles.samples = int(os.environ['SAMPLES'])
    for f in range(f0, f1 + 1, int(os.environ.get('SEGD_STEP', 1))):
        p = os.path.join(od, '%05d.png' % f)
        if os.path.exists(p): continue
        goto(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)

elif MODE == 'scan':
    import bk_motion_scan
    bk_motion_scan.scan(1873, 2532)
    step = int(ARGS[1]) if len(ARGS) > 1 else 3
    rows = []
    obst = [o for o in A['collection'].all_objects if o.type == 'MESH' and o.name.startswith(('zr_bench', 'zr_lamp')) or o in EXTRA_BENCH]
    for key, c in list(CAST.items()):
        rep = mocap.check(c['arm'], c['res'], obstacles=obst, every=step, verbose=False)
        rows.append((key, rep))
        print('SCAN', key, {k: (v if not isinstance(v, (list, tuple)) else len(v)) for k, v in rep.items()} if isinstance(rep, dict) else rep, flush=True)
    # body vs body (bones' capsules, crude): closest hips-to-hips distance between any two characters
    chars = [c for c in list(CAST.values()) + [G] if c is not KPW]      # C's keeper is gone (hidden) from 65.5
    mind = (9, None)
    for f in range(F0, F1 + 1, step):
        sc.frame_set(f)
        hp = [(c['name'], np.array(c['arm'].matrix_world @ next(b for b in c['arm'].pose.bones if b.name.split(':')[-1] in ('Hips', 'CC_Base_Hip')).head)) for c in chars]
        for i in range(len(hp)):
            for j in range(i + 1, len(hp)):
                d_ = np.linalg.norm(hp[i][1][:2] - hp[j][1][:2])
                if d_ < mind[0] and not ({hp[i][0], hp[j][0]} == {'Yvonne', 'Bokito'} and fr(77.0) <= f <= fr(80.5)): mind = (d_, (f, hp[i][0], hp[j][0]))
        cz = CAM.matrix_world.translation; gz = ground_z(cz.x, cz.y)
        if cz.z - gz < 0.3: print('SCAN camera low/inside ground at frame', f, round(cz.z - gz, 2))
    # joins: per frame, the biggest bone rotation step and the hips' speed change; a pop/snap shows as a step far above its
    # neighbours (clip-to-clip blends included). Frames listed with the bone.
    for c in list(CAST.values()) + [G]:
        r_ = c['res']; Mw = r_.M; hp = r_.hips; n_ = len(Mw)
        rel = np.einsum('fbji,fbjk->fbik', Mw[:-1], Mw[1:])
        ang = np.degrees(np.arccos(np.clip((np.trace(rel, axis1=2, axis2=3) - 1) / 2, -1, 1)))     # [n-1, bones]
        amax = ang.max(1); arg = ang.argmax(1)
        vel = np.diff(hp, axis=0); acc = np.linalg.norm(np.diff(vel, axis=0), axis=1)          # m per frame^2
        bad = []
        for i in range(2, n_ - 3):
            nb = np.r_[amax[max(0, i - 6):i - 1], amax[i + 2:i + 7]]
            if amax[i] > max(9.0, 2.6 * np.median(nb)): bad.append((F0 + i + 1, round(float(amax[i]), 1), r_.T.bnames[arg[i]].split(':')[-1]))
            if i < len(acc) and acc[i] > 0.025: bad.append((F0 + i + 1, 'hips jolt %.3f m/f2' % acc[i], ''))
        print('SCAN JOINS', c['name'], len(bad), 'flagged', bad[:14], flush=True)
    # Bokito vs the set: rail on the coping, window frame, glass, benches, lamps (he must not pass through them)
    try:
        obst_g = [o for o in A['collection'].all_objects if o.type == 'MESH' and o.name.startswith(('zr_rail', 'zr_frame', 'zr_glass', 'zr_bench', 'zr_lamp'))] + list(EXTRA_BENCH)
        rep_g = mocap.check(G['arm'], G['res'], obstacles=obst_g, every=step, verbose=False)
        print('SCAN Bokito vs set', {k: (v if not isinstance(v, (list, tuple, dict)) else (v if k == 'props' else len(v))) for k, v in rep_g.items()}, flush=True)
    except Exception as e_:
        print('SCAN Bokito vs set failed:', e_, flush=True)
    print('SCAN closest hips-to-hips between two characters (outside the grab/drag): %.2f m %s' % mind, flush=True)
    print('SCAN gorilla lowest point above floor (non-climb frames) checked in build: see G WALK lines', flush=True)

sys.stdout.flush(); os._exit(0)
