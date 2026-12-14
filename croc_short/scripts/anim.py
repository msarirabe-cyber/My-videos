"""croc_short: the whole animated scene. Builds everything, then renders frames.
usage: python anim.py -- OUTDIR F0 F1   (env: RES=540x960 SAMPLES=16 LIST=1,30,90 SAVE=scene.blend)"""
import bpy, sys, os, math, json
import numpy as np
EVENTS = {}
sys.path.insert(0, os.path.dirname(__file__))
import c_set as S
from mathutils import Vector, Matrix, Quaternion, Euler
mocap = S.mocap
from common import upright
import expressions as X
import rb_face as RF
import keygrip as KG

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else '/tmp/croc_frames'
FPS = 30
DUR = 16.2
N = int(DUR * FPS)
res = tuple(int(v) for v in os.environ.get('RES', '540x960').split('x'))
sc = S.reset(res=res, samples=int(os.environ.get('SAMPLES', '16')))
sc.frame_end = N
W = json.load(open(S.REPO + 'croc_short/croc_words.json'))
def ws(word, k=0):
    hits = [w for w in W if w['word'].lower().strip(',.-').startswith(word)]
    return hits[k]['start']
F = lambda t: int(round(t * FPS)) + 1          # seconds -> frame

T_CROC = ws('crocodile'); T_BODY = ws('body'); T_MAD = ws('mad'); T_SHARP = ws('sharp'); T_KEYS = ws('keys')
T_GOUGE = ws('gouge'); T_EYES = ws('eyes'); T_ONLY = ws('only'); T_THICK = ws('thick'); T_SKIN = ws('skin')
T_WELCOME = ws('welcome'); T_END_VOICE = W[-1]['end']
T_PUNCT = T_EYES + 0.05            # key goes in on "eyes"
T_REL = T_PUNCT + 0.25             # croc lets go (camera is tight on the eye)

S.build_set()

# ------------------------------------------------------------------ croc
croc, croc_m, big = S.load_gator(length=4.6, at=(0, 0, 0))
CROC0 = Vector((0.0, 0.5, 0.0))
croc.location += CROC0
bpy.context.view_layer.update()
cmw0 = croc.matrix_world.copy()

def zaxis_local(pb):
    """bone-local axis that points along world Z / world -Y at rest"""
    m = (croc.matrix_world.to_3x3() @ pb.bone.matrix_local.to_3x3()).inverted()
    return (m @ Vector((0, 0, 1))).normalized(), (m @ Vector((0, 1, 0))).normalized()

B = croc.pose.bones
for pb in B: pb.rotation_mode = 'QUATERNION'
jaw_open_q = Quaternion((0.9207820296287537, -0.3900774121284485, 0, 0))   # BigMouth widest
def smooth(t, a, b):
    x = min(max((t - a) / max(b - a, 1e-6), 0), 1); return x * x * (3 - 2 * x)

JAW0 = float(os.environ.get('JAW0', '0.64'))      # jaws open round his head and shoulders (measured clear of him)
def _wax(pb, v):
    m = (cmw0.to_3x3() @ pb.bone.matrix_local.to_3x3()).inverted(); return (m @ Vector(v)).normalized()
LEGAX = {bn: (_wax(B[bn], (0, 0, 1)), _wax(B[bn], (1, 0, 0))) for bn in ('L_kata', 'R_kata', 'L_momo', 'R_momo', 'L_hiji', 'R_hiji', 'L_hiza', 'R_hiza') if bn in B}
def croc_pose(t):
    """procedural croc: jaw, head shake, thrash, flinch, retreat"""
    # jaw: 0.28 = clamped on the kid (gap for the body), 1 = wide open after the stab
    j = JAW0 + 0.04 * math.sin(t * 7.0)
    j = j + (1.0 - j) * smooth(t, T_PUNCT, T_PUNCT + 0.2) - 0.75 * smooth(t, T_PUNCT + 1.6, T_PUNCT + 2.4)
    B['ago'].rotation_quaternion = Quaternion().slerp(jaw_open_q, j)
    # head / neck yaw shake with the kid (calmer under the voice of beat 1, angry thrash in beat 2)
    calm = 1 - smooth(t, T_PUNCT + 0.3, T_PUNCT + 1.2)
    a_head = (math.radians(7) * math.sin(t * 2 * math.pi * 1.3) * (1 - smooth(t, T_BODY - 0.3, T_BODY))
              + math.radians(6) * math.sin(t * 2 * math.pi * 1.6) * smooth(t, T_BODY + 0.2, T_BODY + 0.6) * (1 - smooth(t, T_MAD + 0.5, T_SHARP)))
    a_head *= calm
    if a_head > 0: a_head *= 0.35          # thrashes mostly AWAY from her side (its jaw would hit her bent-over head)
    flinch = smooth(t, T_PUNCT, T_PUNCT + 0.12) * (1 - smooth(t, T_PUNCT + 0.6, T_PUNCT + 1.4))
    snap = smooth(t, T_GOUGE - 0.6, T_PUNCT - 0.1) * (1 - smooth(t, T_PUNCT + 0.2, T_PUNCT + 1.0))
    a_head += math.radians(13) * snap
    for bn, k in (('kubi', 0.6), ('atama', 0.4)):
        zl, yl = zaxis_local(B[bn])
        q = Quaternion(zl, a_head * k)
        xl = zl.cross(yl)
        q = q @ Quaternion(yl.cross(zl).normalized(), math.radians(-18) * flinch * k - math.radians(10) * snap * k)   # head lifts to snap, jerks on the stab
        B[bn].rotation_quaternion = q
    # body + tail thrash (beat 2 "get it mad"), small tail sway otherwise
    mad = smooth(t, T_BODY + 0.2, T_BODY + 0.6) * (1 - smooth(t, T_MAD + 0.5, T_SHARP + 0.3))
    for i, bn in enumerate(['hara', 'mune'] + ['sippo0%d' % k for k in range(1, 7)]):
        zl, _ = zaxis_local(B[bn])
        amp = math.radians(2.5 + 9 * mad) * (1.0 if bn.startswith('sippo') else 0.5)
        q = Quaternion(zl, amp * math.sin(t * 2 * math.pi * (0.5 + 1.1 * mad) - i * 0.6))
        if bn in ('hara', 'mune'):          # slow breathing, one breath every ~2.6 s (YT_RESEARCH G4)
            _, yl = zaxis_local(B[bn])
            q = q @ Quaternion(yl.cross(zl).normalized(), math.radians(1.2 if bn == 'hara' else 0.7) * math.sin(t * 2 * math.pi / 2.6))
        B[bn].rotation_quaternion = q
    # retreat after letting go (common sense: it turns away to the river and WALKS in head first - no crab-sliding):
    # turns ~85 deg in place, then walks forward down the bank; the body follows the slope and settles into the water
    r_turn = smooth(t, T_PUNCT + 0.9, T_PUNCT + 2.2); r_walk = smooth(t, T_PUNCT + 1.9, T_PUNCT + 5.6)
    yaw = math.radians(-85) * r_turn
    D = 3.6 * r_walk
    # legs walk: diagonal pairs, phase driven by how far the feet travel (turning in place: ~1 m of foot travel per radian)
    gate = smooth(t, T_PUNCT + 0.8, T_PUNCT + 1.1) * (1 - smooth(t, T_PUNCT + 5.3, T_PUNCT + 5.8))
    ph = 2 * math.pi * (D + abs(yaw) * 1.0) / 0.42
    for bn, off, side in (('L_kata', 0.0, 1), ('R_momo', 0.0, -1), ('R_kata', math.pi, -1), ('L_momo', math.pi, 1)):
        if bn not in B: continue
        zl, xl = LEGAX[bn]
        sw = math.radians(18) * math.sin(ph + off) * gate
        lf = math.radians(16) * max(0.0, math.cos(ph + off)) * gate        # lifted while the foot swings forward
        B[bn].rotation_quaternion = Quaternion(zl, -side * sw) @ Quaternion(xl, side * lf)
        kn = bn.replace('kata', 'hiji').replace('momo', 'hiza')
        if kn in B: B[kn].rotation_quaternion = Quaternion(LEGAX[kn][1], -side * 0.6 * lf)
    for bn, k in (('hara', 1.0), ('mune', -0.7)):
        B[bn].rotation_quaternion = Quaternion(zaxis_local(B[bn])[0], math.radians(4) * k * math.sin(ph) * gate) @ B[bn].rotation_quaternion
    hd = Vector((math.cos(yaw), math.sin(yaw), 0.0))
    c_xy = Vector((CROC0.x, CROC0.y, 0)) + hd * D
    gzc = 0.0 if c_xy.y > -0.4 else 0.14 * (c_xy.y + 0.4)                 # bank height under its middle
    z = max(gzc, -0.12 - 0.22)                                             # walks down the slope; in deep water it floats, back at the surface
    pitch = math.atan(0.14) * smooth(-c_xy.y, 0.2, 0.9)                   # nose down along the slope
    lift = 0.012 * min(max((j - 0.32) / 0.68, 0), 1)                      # open jaw would dig into the mud: lift the head end
    Rz = Matrix.Rotation(yaw, 4, 'Z'); Rp = Matrix.Rotation(pitch, 4, Vector((0, 0, 1)).cross(hd)) if pitch > 1e-6 else Matrix()
    croc.matrix_world = Matrix.Translation(Vector((hd.x * D, hd.y * D, lift + z))) @ Matrix.Translation(CROC0) @ Rp @ Rz @ Matrix.Translation(-CROC0) @ cmw0
    # front feet ON the mud (the model holds them ~0.5 m up): swing each front leg down at the shoulder until the
    # wrist is a hand's height above the ground; while walking, the swinging foot lifts a little
    bpy.context.view_layer.update()
    for bn, tn, off in (('L_kata', 'L_te', 0.0), ('R_kata', 'R_te', math.pi)):
        if bn not in B or tn not in B: continue
        pb = B[bn]; Mw = croc.matrix_world
        ax = ((Mw.to_3x3() @ pb.matrix.to_3x3()).normalized() @ LEGAX[bn][1]).normalized()
        h = Mw @ pb.head; r = (Mw @ B[tn].head) - h
        g = 0.0 if (Mw @ B[tn].head).y > -0.4 else -0.14 * (-0.4 - (Mw @ B[tn].head).y)
        if (Mw @ B[tn].head).z < -0.02 and g < -0.1: continue                     # in the river: legs paddle as they are
        tz = g + FRONT_FOOT_H + 0.06 * max(0.0, math.cos(ph + off)) * gate - h.z
        rp = ax * r.dot(ax); rq = r - rp; aq = ax.cross(rq)
        A_, Bc, C_ = rq.z, aq.z, tz - rp.z                                      # A cos + B sin = C
        R_ = math.hypot(A_, Bc)
        if R_ < 1e-6: continue
        c_ = max(-1.0, min(1.0, C_ / R_)); ph0 = math.atan2(Bc, A_)
        th = min((ph0 + math.acos(c_), ph0 - math.acos(c_)), key=lambda v: abs(math.remainder(v, 2 * math.pi)))
        th = math.remainder(th, 2 * math.pi)
        pb.rotation_quaternion = pb.rotation_quaternion @ Quaternion(LEGAX[bn][1], th)
        bpy.context.view_layer.update()

FRONT_FOOT_H = 0.055        # te bone head above the sole (measured on the mesh)
def key_croc():
    for f in range(1, N + 1):
        t = (f - 1) / FPS
        croc_pose(t)
        for pb in B:
            if pb.name in ('ago', 'kubi', 'atama', 'hara', 'mune') or pb.name.startswith('sippo') or pb.name in LEGAX:
                pb.keyframe_insert('rotation_quaternion', frame=f)
        croc.keyframe_insert('location', frame=f); croc.keyframe_insert('rotation_euler', frame=f); croc.keyframe_insert('scale', frame=f)
croc.animation_data.action = None
croc.rotation_mode = 'XYZ'
key_croc()
bpy.context.view_layer.update()
def croc_on_mud():
    """the croc rests ON the mud: per frame lowest point vs the bank (flat, then sloping to the river) -> raise only, smoothed.
    Fades out once it slides into the water (sinking there is meant)."""
    gz = lambda x, y: 0.0 if y > -0.4 else -0.14 * (-0.4 - y)
    f_w = F(T_PUNCT + 2.5); raise_ = np.zeros(N)
    for f in range(1, N + 1):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); lo = 9.0
        for o in croc_m:
            e = o.evaluated_get(dg); m = e.to_mesh(); mw = o.matrix_world
            for k in range(0, len(m.vertices), 5):
                p_ = mw @ m.vertices[k].co; lo = min(lo, p_.z - gz(p_.x, p_.y))
            e.to_mesh_clear()
        raise_[f - 1] = max(0.0, 0.004 - lo)
    kk = 3; pad = np.concatenate([np.zeros(kk), raise_, np.zeros(kk)])
    r_ = np.max([pad[i:i + N] for i in range(2 * kk + 1)], axis=0)
    r_ = np.convolve(np.pad(r_, 3, mode='edge'), np.ones(7) / 7, mode='valid')
    fc = croc.animation_data.action.fcurves.find('location', index=2)
    for f in range(1, N + 1):
        w = 1.0
        if r_[f - 1] * w <= 0: continue
        kp = [k for k in fc.keyframe_points if int(round(k.co[0])) == f]
        if kp: kp[0].co[1] += float(r_[f - 1] * w); kp[0].handle_left[1] += float(r_[f - 1] * w); kp[0].handle_right[1] += float(r_[f - 1] * w)
    fc.update(); bpy.context.view_layer.update()
    print('CROC on mud: max raise cm', round(float(r_.max()) * 100, 1), 'frames raised', int((r_ > 0).sum()), flush=True)
croc_on_mud()
def water_splash():
    """where the croc goes into the river: drops thrown up by the tail as it hits the water, then foam ripples that spread
    and fade around the tail and the body as it slides under (small props built in code: rings + drops, no particles)."""
    WZ = -0.12
    fm = bpy.data.materials.new('SplashFoam'); fm.use_nodes = True; nt = fm.node_tree; Nn = nt.nodes; Ln = nt.links
    pb_ = Nn['Principled BSDF']; pb_.inputs['Base Color'].default_value = (0.42, 0.43, 0.38, 1); pb_.inputs['Roughness'].default_value = 0.6
    oi = Nn.new('ShaderNodeObjectInfo'); mt = Nn.new('ShaderNodeMath'); mt.operation = 'MULTIPLY'; mt.inputs[1].default_value = 0.35
    sep = Nn.new('ShaderNodeSeparateColor'); Ln.new(oi.outputs['Color'], sep.inputs[0]); Ln.new(sep.outputs[0], mt.inputs[0]); Ln.new(mt.outputs[0], pb_.inputs['Alpha'])
    fm.blend_method = 'BLEND' if hasattr(fm, 'blend_method') else None
    dm = bpy.data.materials.new('SplashDrop'); dm.use_nodes = True; d_ = dm.node_tree.nodes['Principled BSDF']
    d_.inputs['Base Color'].default_value = (0.55, 0.58, 0.52, 1); d_.inputs['Roughness'].default_value = 0.08
    def ring(f0, c, r0, r1, life=40, a0=0.9):
        bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.035, major_segments=64, minor_segments=8, location=(c.x, c.y, WZ + 0.004))
        o = bpy.context.object; o.name = 'Ripple'; o.data.materials.append(fm); o.scale = (1, 1, 0.12)
        for k in range(0, life + 1, 2):
            u = k / life; rr = r0 + (r1 - r0) * (1 - (1 - u) ** 2)
            o.scale = (rr, rr, 0.12); o.keyframe_insert('scale', frame=f0 + k)
            o.color = (a0 * (1 - u) ** 1.5, 0, 0, 1); o.keyframe_insert('color', frame=f0 + k)
        o.hide_render = True; o.keyframe_insert('hide_render', frame=1)
        o.hide_render = False; o.keyframe_insert('hide_render', frame=f0)
        o.hide_render = True; o.keyframe_insert('hide_render', frame=f0 + life + 1)
    rng_ = np.random.default_rng(11); n_r = 0; n_d = 0; prev_in = {}; last = {}
    BP = (('tail', 'sippo05', 'tail'), ('hips', 'koshi', 'head'), ('chest', 'mune', 'head'))
    sc.frame_set(1); H0 = {k: (croc.matrix_world @ getattr(B[b], e)).z for k, b, e in BP}   # bone height above the mud at rest = belly offset
    for f in range(F(T_PUNCT + 0.9), N + 1):
        sc.frame_set(f)
        for key, bn, end in BP:
            pt = croc.matrix_world @ getattr(B[bn], end)
            inside = pt.z - H0[key] < WZ                                  # its belly at this bone has reached the water
            pt = Vector((pt.x, pt.y, WZ))
            if inside and not prev_in.get(key):
                # first contact: drops thrown up and out, falling back with gravity
                for _ in range(18 if key == 'tail' else 10):
                    bpy.ops.mesh.primitive_uv_sphere_add(radius=float(rng_.uniform(0.008, 0.02)), segments=8, ring_count=6, location=(pt.x, pt.y, WZ))
                    d = bpy.context.object; d.name = 'Drop'; d.data.materials.append(dm)
                    ang = rng_.uniform(0, 2 * math.pi); vh = rng_.uniform(0.4, 1.1); vz = rng_.uniform(1.2, 2.4)
                    T_air = 2 * vz / 9.81
                    for k in range(0, int(T_air * FPS) + 2):
                        tt = min(k / FPS, T_air)
                        d.location = (pt.x + math.cos(ang) * vh * tt, pt.y + math.sin(ang) * vh * tt, WZ + vz * tt - 4.905 * tt * tt)
                        d.keyframe_insert('location', frame=f + k)
                    d.hide_render = True; d.keyframe_insert('hide_render', frame=1)
                    d.hide_render = False; d.keyframe_insert('hide_render', frame=f)
                    d.hide_render = True; d.keyframe_insert('hide_render', frame=f + int(T_air * FPS) + 2)
                    n_d += 1
                ring(f, pt, 0.05, 0.9, 36, 1.0); n_r += 1; last[key] = f; EVENTS.setdefault('splash', []).append((f - 1) / FPS); print('SPLASH first contact', key, 'f', f, 't', round((f - 1) / FPS, 2), flush=True)
            elif inside and f - last.get(key, -99) >= 9 and f < N - 10:
                ring(f, pt, 0.12, 0.8 if key == 'tail' else 1.3, 40, 0.6); n_r += 1; last[key] = f
            prev_in[key] = inside
    print('SPLASH rings', n_r, 'drops', n_d, flush=True)
water_splash()

# eye point in the 'atama' bone frame: the yellow eye texture sits at (1.62, +-0.10, 0.781) on the rest croc
# (found from the head texture's eye pixels -> mesh faces; probe in scratch eye2.py)
def eye_local():
    act = croc.animation_data.action; croc.animation_data.action = None
    for pb in B: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
    croc.matrix_world = cmw0; bpy.context.view_layer.update()
    p = cmw0 @ (cmw0.inverted() @ Vector((1.62 + CROC0.x, 0.10 + 0.012 + CROC0.y, 0.781 + CROC0.z)))
    M = croc.matrix_world @ B['atama'].matrix
    l = M.inverted() @ p
    croc.animation_data.action = act; sc.frame_set(1)
    return l
EYE_L = eye_local()
# the visible eye DOME sits ~2 cm forward/outward of that texture point (raycast from a low front view at the hit, scratch dome.py):
# move the stab point onto the dome, ~6 mm inside it, so the key tip is seen going INTO the eye, not the brow behind it
_ef = [float(x) for x in os.environ.get('EYEFIX', '0.0073,-0.0197,-0.0044').split(',')]
sc.frame_set(F(T_PUNCT)); bpy.context.view_layer.update(); _Mh = croc.matrix_world @ B['atama'].matrix
EYE_L = _Mh.inverted() @ (_Mh @ EYE_L + Vector(_ef)); sc.frame_set(1)
def eye_world(f):
    sc.frame_set(f)
    return (croc.matrix_world @ B['atama'].matrix) @ EYE_L

# ------------------------------------------------------------------ kid A: in the croc's mouth, legs kicking out
kidA, kidA_m = S.load_toddler(height=0.82, at=(0, 0, 0), name='KidA')
seq = mocap.Sequence(fps=FPS); seq.add('run_short', speed=1.3)   # looped run stride = fast, big kicks while lying in the jaws
while (seq.items[0]['end'] or 9) and False: pass
rA = mocap.apply(kidA, seq, start_frame=1, at=(0, 0), heading=0, plant_feet=False, fix_arm_collisions=False)
# ---- kid A HELD in the jaws (owner: "kid floating in mouth" / stiff level body). Research H (YT_RESEARCH.md): the croc bites him
#      ACROSS the jaws at the waist; he folds over the lower jaw belly-down: chest, head and arms hang down on mom's side, legs hang
#      down on the far side (feet out of the mouth, kicking). Gravity pose = hip and spine FLEXION (draped over a bar), within the
#      joint limits; each chain lags the croc's head moves (pendulum on the bite point's acceleration, 2-5 frames per link);
#      the kicks are his mocap run clip's own hip/knee swings, scaled down, layered on the hang.
_KB = kidA.pose.bones
def _chain(bn_top, bn_from):
    out = []; b_ = _KB[bn_top]
    while b_ is not None and b_.name != bn_from: out.append(b_.name); b_ = b_.parent
    return list(reversed(out))
_SPN = _chain('Head', 'Hips')                       # spine ... neck, Head (bottom to top)
print('KIDHANG spine chain', _SPN, flush=True)
# mocap kick signals (rest-space angles of thigh vs pelvis and knee), sampled before the pose is replaced
_FR0 = kidA.matrix_world.copy(); _fwd0 = (_KB['headfront'].head - _KB['Head'].head) if 'headfront' in _KB else Vector((0, -1, 0))
_fwd0.z = 0; _fwd0.normalize()
_KICK = {s_: [] for s_ in ('Left', 'Right')}
for f in range(1, N + 1):
    sc.frame_set(f)
    for s_ in ('Left', 'Right'):
        th = _KB[s_ + 'UpLeg'].tail - _KB[s_ + 'UpLeg'].head; sh_ = _KB[s_ + 'Leg'].tail - _KB[s_ + 'Leg'].head
        hip = math.atan2(th.dot(_fwd0), -th.z); knee = th.angle(sh_)
        _KICK[s_].append((hip, knee))
_KICK = {s_: np.array(v) for s_, v in _KICK.items()}
for s_ in _KICK: _KICK[s_] = _KICK[s_] - _KICK[s_].mean(0)
kidA.animation_data.action = None; kidA.rotation_mode = 'QUATERNION'
for pb in _KB: pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
kidA.matrix_world = _FR0; bpy.context.view_layer.update()
_SC = _FR0.to_scale()[0]
_WAIST_B = 'Hips' if 'Hips' in _KB else _SPN[0]                                  # waist = top of the lowest spine bone (mid-belly): the jaws close here
_FRONT_L = _fwd0.copy()
# bite spot on the snout, in the head bone's frame (constant): across the jaws a hand-width behind the narrow tip
sc.frame_set(1); bpy.context.view_layer.update()
hb = croc.matrix_world @ B['ago'].head
snout_tip_x = max(v[0] for v in [croc.matrix_world @ croc_m[0].data.vertices[i].co for i in range(0, len(croc_m[0].data.vertices), 7)])
_MH1 = croc.matrix_world @ B['atama'].matrix
_BITE_W = Vector((snout_tip_x - float(os.environ.get('BITEBACK', '0.07')), CROC0.y, hb.z + float(os.environ.get('BITEDZ', '0.0'))))
_BITE_L = _MH1.inverted() @ _BITE_W
_X1 = (_MH1.to_3x3().normalized().inverted() @ Vector((1, 0, 0)))       # snout forward, head-local
def _frame_axes(f):
    sc.frame_set(f); Mh = croc.matrix_world @ B['atama'].matrix
    X = Mh.to_3x3().normalized() @ _X1; X.z = 0; X.normalize()
    H = Vector((0, 0, 1)).cross(X).normalized()             # across the jaws, towards mom's side (+y)
    if H.y > 0: H = -H                                      # his upper body + face hang on the VIEWER's side (and clear of the stab camera on mom's side)
    return Mh @ _BITE_L, X, H
_NB = F(T_REL) + 2
_PB = []; _XS = []; _HS = []
for f in range(1, _NB + 1):
    p_, X_, H_ = _frame_axes(f); _PB.append(np.array(p_)); _XS.append(np.array(X_)); _HS.append(np.array(H_))
_PB = np.array(_PB); _XS = np.array(_XS); _HS = np.array(_HS)
# pendulum lag: effective gravity at the bite point (g - a), low-passed per chain level
_acc = np.zeros_like(_PB); _acc[1:-1] = (_PB[2:] - 2 * _PB[1:-1] + _PB[:-2]) * FPS * FPS
_acc = np.array([_acc[max(0, i - 2):i + 3].mean(0) for i in range(len(_acc))])
_g = np.array([0, 0, -9.81]) - 0.45 * _acc
for i_ in range(len(_g)):            # the jaws stop him swinging far: at most 25 deg off plumb
    v_ = _g[i_]; hz = np.linalg.norm(v_[:2]); lim = math.tan(math.radians(25)) * abs(v_[2])
    if hz > lim: v_[:2] *= lim / hz
def _lp(a_, k):
    out = [a_[0]]
    for x in a_[1:]: out.append(out[-1] + (x - out[-1]) / k)
    return np.array(out)
def _down(level):
    g_ = _lp(_g, 1.0 + 1.2 * level); g_ /= np.linalg.norm(g_, axis=1, keepdims=True); return g_
_DWN = {lv: _down(lv) for lv in range(6)}
_HL = {lv: _lp(_HS, 1.0 + 1.2 * lv) for lv in range(6)}
def _ang_vec(down, hdir, phi):       # phi from straight down towards hdir
    v = down * math.cos(phi) + hdir * math.sin(phi); return Vector(v).normalized()
def _aim(pb, d_world):
    bpy.context.view_layer.update()
    mw = kidA.matrix_world; h = mw @ pb.head; c = (mw @ pb.tail) - h
    q = c.normalized().rotation_difference(d_world.normalized())
    R3 = mw.to_3x3().normalized(); Ra = R3.inverted() @ q.to_matrix() @ R3            # the turn in armature space
    Rb = pb.matrix.to_3x3().normalized()
    dq = (Rb.inverted() @ Ra @ Rb).to_quaternion(); dq.normalize()                   # same turn in the bone's own frame
    pb.rotation_quaternion = (pb.rotation_quaternion @ dq).normalized()
_DROOP = [math.radians(a_) for a_ in (0, 40, 60, 70, 50, 50, 50)]   # below horizontal, per spine bone: pelvis side rises to the jaw, chest droops, neck/head lift (he looks up)
def _bite_rest():      # the part the teeth hold: from his hip joints to his waist (the jaw is ~13 cm wide; this is ~12 cm of him)
    return 0.5 * (0.5 * (_KB['LeftUpLeg'].bone.head_local + _KB['RightUpLeg'].bone.head_local)) + 0.5 * _KB[_SPN[1]].bone.head_local
def _bite_pose():
    return 0.5 * (0.5 * (_KB['LeftUpLeg'].head + _KB['RightUpLeg'].head)) + 0.5 * _KB[_SPN[1]].head
_KEYB = ['Hips'] + _SPN + [s_ + b_ for s_ in ('Left', 'Right') for b_ in ('UpLeg', 'Leg', 'Foot', 'Arm', 'ForeArm', 'Hand', 'Shoulder')]
_KEYB = [b_ for b_ in _KEYB if b_ in _KB]
_BASE = []
for f in range(1, _NB + 1):
    i = f - 1; sc.frame_set(f)
    H = Vector(_HS[i]); X = Vector(_XS[i]); Dn = Vector((0, 0, -1))
    # object: body horizontal across the jaws, belly down: rest up (z) -> H, rest front -> down
    _tl = math.radians(8); Up_ = (H * math.cos(_tl) + Vector((0, 0, 1)) * math.sin(_tl)).normalized(); Fr_ = (Dn * math.cos(_tl) + H * math.sin(_tl)).normalized()
    Rk = Matrix((Up_, Fr_, Up_.cross(Fr_))).transposed() @ Matrix((Vector((0, 0, 1)), _FRONT_L, Vector((0, 0, 1)).cross(_FRONT_L))).transposed().inverted()   # pelvis tilted down to the legs' side
    Rk = Rk.to_quaternion().to_matrix()
    loc = Vector(_PB[i]) - Rk @ (_bite_rest() * _SC)
    kidA.matrix_world = Matrix.Translation(loc) @ Rk.to_4x4() @ Matrix.Diagonal((_SC, _SC, _SC, 1))
    for pb in _KB: pb.rotation_quaternion = (1, 0, 0, 0)
    bpy.context.view_layer.update()
    # spine: droops progressively towards the ground on mom's side (lags the head by level)
    for k, bn in enumerate(_SPN):
        lv = min(5, k + 1); a_ = _DROOP[min(k, len(_DROOP) - 1)]
        _aim(_KB[bn], (_ang_vec(Vector(_DWN[lv][i]), Vector(_HL[lv][i]), math.pi / 2 - a_) + X * (0.25 if k >= 2 else 0.0)).normalized())   # chest/head curl towards the snout tip, where the jaw is narrow (behind, it widens into him)
    for s_ in ('Left', 'Right'):
        mw = kidA.matrix_world
        lat = 1.0 if ((mw @ _KB[s_ + 'UpLeg'].head) - Vector(_PB[i])).dot(X) > 0 else -1.0
        hk, kk = _KICK[s_][i % len(_KICK[s_])] if len(_KICK[s_]) else (0.0, 0.0)
        phi_t = math.radians(22) + 0.35 * hk; knee = max(math.radians(6), min(math.radians(65), math.radians(24) + 0.35 * kk))
        dL = Vector(_DWN[2][i]); hL = -Vector(_HL[2][i])
        th = (_ang_vec(dL, hL, phi_t) + X * (lat * 0.10 + 0.12)).normalized(); _aim(_KB[s_ + 'UpLeg'], th)
        dS = Vector(_DWN[3][i]); hS = -Vector(_HL[3][i])
        _aim(_KB[s_ + 'Leg'], (_ang_vec(dS, hS, phi_t + knee) + X * (lat * 0.06 + 0.10)).normalized())
        if s_ + 'Foot' in _KB: _aim(_KB[s_ + 'Foot'], _ang_vec(Vector(_DWN[4][i]), hS, phi_t + knee - math.radians(40)))
        # arms hang towards mom, elbows a little bent, loose
        lat_a = 1.0 if ((mw @ _KB[s_ + 'Arm'].head) - Vector(_PB[i])).dot(X) > 0 else -1.0
        dA = Vector(_DWN[3][i]); hA = Vector(_HL[3][i])
        _aim(_KB[s_ + 'Arm'], (_ang_vec(dA, hA, math.radians(30) + 0.15 * hk) + X * (lat_a * 0.15 + 0.15)).normalized())
        _aim(_KB[s_ + 'ForeArm'], (_ang_vec(Vector(_DWN[4][i]), Vector(_HL[4][i]), math.radians(72) + 0.15 * kk) + X * lat_a * 0.08).normalized())
        if s_ + 'Hand' in _KB: _aim(_KB[s_ + 'Hand'], _ang_vec(Vector(_DWN[5][i]), Vector(_HL[5][i]), math.radians(40)))
    bpy.context.view_layer.update()
    _dw = Vector(_PB[i]) - kidA.matrix_world @ _bite_pose()          # the posing moved his waist: put it back on the bite spot
    kidA.matrix_world = Matrix.Translation(_dw) @ kidA.matrix_world; bpy.context.view_layer.update()
    for bn in _KEYB: _KB[bn].keyframe_insert('rotation_quaternion', frame=f)
    _BASE.append(kidA.matrix_world.copy())
kidA.parent = None
print('KIDHANG posed frames', _NB, 'bite world', tuple(round(c_, 3) for c_ in _BITE_W), flush=True)
for o in [kidA] + kidA_m:
    o.hide_render = False; o.keyframe_insert('hide_render', frame=1)
    o.hide_render = True; o.keyframe_insert('hide_render', frame=F(T_REL))

# ---- BITE fit: the jaws HOLD him at the waist. Per frame: lift him (head's up direction) until the upper teeth touch his back,
#      then close the lower jaw until it touches his belly (3 mm). Only his waist is measured (the hanging parts are beside the jaws).
def _bite_fit():
    from mathutils.bvhtree import BVHTree as _BT
    GAP = 0.003; cm_ = croc_m[0]; gi_ = cm_.vertex_groups['ago'].index
    low_ = set(v.index for v in cm_.data.vertices if any(g.group == gi_ and g.weight > 0.5 for g in v.groups))
    pol_ = [tuple(p.vertices) for p in cm_.data.polygons]
    pl_ = [p for p in pol_ if all(i in low_ for i in p)]; pu_ = [p for p in pol_ if not any(i in low_ for i in p)]
    global _BITE_PL, _BITE_PU; _BITE_PL, _BITE_PU = pl_, pu_
    def _pts(o):
        dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); m = e.to_mesh(); mw_ = o.matrix_world
        a_ = np.array([v.co for v in m.vertices]); e.to_mesh_clear()
        return (np.c_[a_, np.ones(len(a_))] @ np.array(mw_).T)[:, :3]
    def _mind(T, K):
        m = 9.0
        for p_ in K:
            d = T.find_nearest(Vector(p_), 0.3)[3]
            if d is not None and d < m: m = d
        return m
    sc.frame_set(1); bpy.context.view_layer.update(); R1 = (croc.matrix_world @ B['atama'].matrix).to_3x3().normalized()
    aw = 2 * math.acos(abs(jaw_open_q.w)); fe = F(T_PUNCT); fr = list(range(1, fe + 1))
    DZ = {}; JJ = {}
    kpol_ = [tuple(p.vertices) for p in kidA_m[0].data.polygons]
    fit_fr = list(range(1, fe + 1))
    for f in fit_fr:
        # PHYSICAL bite: gravity lowers him onto the lower teeth (no overlap), then the jaw closes on his back until the
        # upper teeth touch (no overlap) - tested with real triangle-triangle overlap of his whole body against the jaws
        sc.frame_set(f); kidA.matrix_world = _BASE[f - 1]; bpy.context.view_layer.update(); q0 = B['ago'].rotation_quaternion.copy()   # his own placement on THIS frame (not keyed yet)
        U = np.array((croc.matrix_world @ B['atama'].matrix).to_3x3().normalized() @ R1.inverted() @ Vector((0, 0, 1)))
        C = _pts(cm_); Kp_ = _pts(kidA_m[0]); _nr = np.linalg.norm(Kp_ - _PB[f - 1], axis=1) < 0.14
        KT = _BT.FromPolygons([Vector(c) for c in Kp_], [p for p in kpol_ if _nr[p[0]]])     # his waist/belly/back: what the teeth hold
        H = np.array(croc.matrix_world @ B['ago'].head); Rw0 = (croc.matrix_world @ B['ago'].matrix).to_3x3().normalized()
        def _lowC(j):                        # the REAL deformed croc mesh with the jaw at j
            B['ago'].rotation_quaternion = Quaternion().slerp(jaw_open_q, min(1.0, max(0.0, j))); bpy.context.view_layer.update()
            return _pts(cm_)
        def _hit(Cx, pols, dz):
            return len(KT.overlap(_BT.FromPolygons([Vector(c) for c in Cx - U * dz], pols))) > 0
        def _rest(Cl):
            lo, hi = -0.15, 0.30
            if not _hit(Cl, pl_, lo): lo_ok = True
            for _ in range(9):
                m_ = (lo + hi) / 2
                if _hit(Cl, pl_, m_): lo = m_
                else: hi = m_
            return hi
        jl, jh = 0.0, 1.0; Cj = _lowC(1.0); dz = _rest(Cj)
        if _hit(Cj, pu_, dz): print('BITE: open jaw still touches him at f', f, flush=True)
        for _ in range(8):
            jm_ = (jl + jh) / 2; Cj = _lowC(jm_); dzm_ = _rest(Cj)
            if _hit(Cj, pu_, dzm_): jl = jm_
            else: jh = jm_; dz = dzm_
        B['ago'].rotation_quaternion = q0; bpy.context.view_layer.update()
        DZ[f] = dz + 0.001; JJ[f] = jh
    for f in range(1, fe + 1):
        if f not in DZ:
            DZ[f] = 0.5 * (DZ[f - 1] + DZ[f + 1]) if f + 1 in DZ else DZ[f - 1]; JJ[f] = max(JJ[f - 1], JJ.get(f + 1, 0))
    xs = sorted(DZ); dzs = np.array([DZ[x] for x in xs]); js = np.array([JJ[x] for x in xs])
    n_ = len(dzs); dzm = np.array([dzs[max(0, i - 2):i + 3].max() for i in range(n_)]); jm = np.array([js[max(0, i - 2):i + 3].max() for i in range(n_)])
    ker = np.exp(-0.5 * (np.arange(-4, 5) / 2.0) ** 2); ker /= ker.sum()
    sm = lambda a_: np.convolve(np.r_[[a_[0]] * 4, a_, [a_[-1]] * 4], ker, 'valid')
    dzs = dzs.copy(); js = np.array([js[max(0, i - 1):i + 2].max() for i in range(n_)])     # no lift smoothing (it floated him / pushed him into the teeth); the jaw only ever a hair more open
    return dzs, js
_DZ, _JFIT = _bite_fit()
print('BITE fit: lift cm', np.round(np.percentile(_DZ, [0, 50, 100]) * 100, 1), 'jaw', np.round(np.percentile(_JFIT, [0, 50, 100]), 3), flush=True)
for f in range(1, N + 1):
    t = (f - 1) / FPS; jb = _JFIT[min(f, len(_JFIT)) - 1]
    j = jb + (1.0 - jb) * smooth(t, T_PUNCT, T_PUNCT + 0.2) - 0.75 * smooth(t, T_PUNCT + 1.6, T_PUNCT + 2.4)
    B['ago'].rotation_quaternion = Quaternion().slerp(jaw_open_q, j); B['ago'].keyframe_insert('rotation_quaternion', frame=f)
sc.frame_set(1); _R1k = (croc.matrix_world @ B['atama'].matrix).to_3x3().normalized()
for f in range(1, _NB + 1):
    sc.frame_set(f)
    U = (croc.matrix_world @ B['atama'].matrix).to_3x3().normalized() @ _R1k.inverted() @ Vector((0, 0, 1))
    kidA.matrix_world = Matrix.Translation(U * float(_DZ[min(f, len(_DZ)) - 1])) @ _BASE[f - 1]
    kidA.keyframe_insert('location', frame=f); kidA.keyframe_insert('rotation_quaternion' if kidA.rotation_mode == 'QUATERNION' else 'rotation_euler', frame=f)
    kidA.keyframe_insert('scale', frame=f)
sc.frame_set(1)
# ---- LIMBS CLEAR OF THE JAW (nothing goes through anything): every hanging chain (chest+head, each arm, each leg) that
#      touches the croc is swung away from it, a step at a time, until it is free; the swing is smoothed over time.
def _clear_limbs():
    from mathutils.bvhtree import BVHTree as _BT
    km_ = kidA_m[0]; kpol_ = [tuple(p.vertices) for p in km_.data.polygons]; cpol_ = [tuple(p.vertices) for p in croc_m[0].data.polygons]
    gname = {g.index: g.name for g in km_.vertex_groups}
    vg_ = np.array([gname[max(v.groups, key=lambda g: g.weight).group] if len(v.groups) else '' for v in km_.data.vertices])
    roots = [r_ for r_ in (_SPN[2], 'RightArm', 'LeftArm', 'RightUpLeg', 'LeftUpLeg') if r_ in _KB]
    chains = {r_: set([r_] + [c.name for c in _KB[r_].bone.children_recursive]) for r_ in roots}
    def _pts(o):
        dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); m = e.to_mesh(); mw_ = o.matrix_world
        a_ = np.array([v.co for v in m.vertices]); e.to_mesh_clear()
        return (np.c_[a_, np.ones(len(a_))] @ np.array(mw_).T)[:, :3]
    fe_ = F(T_REL); PUSH = {r_: np.zeros((fe_, 3)) for r_ in roots}
    for f in range(1, fe_ + 1):
        sc.frame_set(f); C = _pts(croc_m[0]); TC = _BT.FromPolygons([Vector(c) for c in C], cpol_)
        for r_ in roots:
            q_save = _KB[r_].rotation_quaternion.copy(); tot = Vector((0, 0, 0))
            for it in range(10):
                K = _pts(km_); inc = np.isin(vg_, list(chains[r_]))
                ov = [(a_, b_) for a_, b_ in _BT.FromPolygons([Vector(c) for c in K], [p for p in kpol_ if inc[p[0]]]).overlap(TC)] if inc.any() else []
                if not ov: break
                cc = np.mean([C[list(cpol_[b_])].mean(0) for _, b_ in ov], 0)
                mw = kidA.matrix_world; h = mw @ _KB[r_].head; t = mw @ _KB[r_].tail
                away = Vector(t) - Vector(cc); away.z = 0; away = away.normalized() if away.length > 1e-6 else Vector((1, 0, 0))
                step = away * 0.12; tot += step
                _aim(_KB[r_], ((t - h).normalized() + step).normalized())
            PUSH[r_][f - 1] = np.array(tot); _KB[r_].rotation_quaternion = q_save
    print('LIMBS clear: frames pushed', {r_: int((np.linalg.norm(PUSH[r_], axis=1) > 0).sum()) for r_ in roots}, flush=True)
    # smooth the pushes in time (a held-out limb does not twitch), keep at least the needed push
    ker = np.exp(-0.5 * (np.arange(-5, 6) / 2.5) ** 2); ker /= ker.sum()
    for r_ in roots:
        P_ = PUSH[r_]; mx = np.array([P_[max(0, i - 3):i + 4][np.argmax(np.linalg.norm(P_[max(0, i - 3):i + 4], axis=1))] for i in range(len(P_))])
        PUSH[r_] = np.array([np.convolve(np.r_[[mx[0, c]] * 5, mx[:, c], [mx[-1, c]] * 5], ker, 'valid') for c in range(3)]).T * 1.15
    for f in range(1, fe_ + 1):
        sc.frame_set(f)
        for r_ in roots:
            p_ = Vector(PUSH[r_][f - 1])
            if p_.length < 1e-4: continue
            bpy.context.view_layer.update(); mw = kidA.matrix_world
            _aim(_KB[r_], ((mw @ _KB[r_].tail - mw @ _KB[r_].head).normalized() + p_).normalized())
            _KB[r_].keyframe_insert('rotation_quaternion', frame=f)
_clear_limbs()
if os.environ.get('BITEDBG'):
    bpy.ops.wm.save_as_mainfile(filepath=os.environ['BITEDBG']); sys.exit(0)

# ------------------------------------------------------------------ mom
mom, mom_objs = S.load_rb_mom(1.70)            # Microsoft Rocketbox Female_Adult_01 (MIT), ARKit face keys
MOM_BODY = mom_objs[0]
def _ax(rig, bone, want):
    """(column index, sign) of the bone's rest axis closest to a world direction"""
    R_ = (rig.matrix_world @ rig.data.bones[bone].matrix_local).to_3x3().normalized()
    w = Vector(want).normalized(); c = [R_.col[i].dot(w) for i in range(3)]
    k = max(range(3), key=lambda i: abs(c[i])); return k, (1 if c[k] > 0 else -1)
H_FWD = _ax(mom, 'Head', (0, -1, 0)); H_UP = _ax(mom, 'Head', (0, 0, 1)); H_SIDE = 3 - H_FWD[0] - H_UP[0]
E_FWD = _ax(mom, 'eye.L', (0, -1, 0))
print('MOM AXES head fwd', H_FWD, 'up', H_UP, 'side', H_SIDE, 'eye', E_FWD, flush=True)
MOM_STOP = Vector((1.60 + float(os.environ.get('MOMDX', '-0.12')), 1.13 + float(os.environ.get('MOMDY', '0.04'))))   # beside the croc's neck (behind its jaws), facing it (-Y)
def mom_seq():
    FITH = bool(int(os.environ.get('FITH', '1')))                    # every clip at her real height (actors differ in size)
    q = mocap.Sequence(fps=FPS)
    q.add('run_to_stop', start=0.0, end=1.75)                       # runs in
    # owner: 'hands stretched out holding nothing' - the drummer stood upright beating the air at waist height, far above its head.
    # CMU 79_04 digging: bends deep and drives both hands down to knee height every ~1.25 s = two-fist hammer blows on its head.
    # Same length as the old item (3.81 s), so every later mark keeps its timing; blows land at ~1.84 2.86 3.86 4.88 s ('body' 2.99)
    q.add('dig', start=0.75, end=0.75 + 3.81 * 1.25, blend=0.35, speed=1.25, fit_height=FITH)
    q.add('pay_handover', start=0.3, end=5.6, blend=0.4, speed=1.04, fit_height=FITH) # keys out of the pocket ... reach forward (stab)
    q.add('idle_still', start=1.0, end=2.4, blend=0.4, fit_height=FITH)
    q.add('walk', start=0.6, end=1.6, blend=float(os.environ.get('WALKBL', '0.4')), turn=60)            # steps towards the kid
    q.add('kneel', start=0.1, end=4.0, blend=0.4, hold=3.0, ease=0.6, fit_height=FITH)          # kneels and hugs
    return q
q = mom_seq()
_, loc_, root_, marks = q.build()
print('MOM MARKS (s):', [(round(a / FPS, 2), round(b / FPS, 2)) for a, b in marks], 'len', len(loc_) / FPS, flush=True)
resM = mocap.apply(mom, q, start_frame=1, at=(MOM_STOP.x, MOM_STOP.y + 3.2), heading=0)
if os.environ.get('RAWDBG'):
    _P = mocap.target_fk(resM.T, resM.M, resM.hips)
    for _s in ('Left', 'Right'): print('RAW', _s, [(i + 1, round(float(_P[i, resM.T.map[_s + 'Foot'], 1]), 2), round(float(_P[i, resM.T.map[_s + 'Foot'], 2]), 2)) for i in range(0, 40)], flush=True)
    print('RAW hips', [(i + 1, round(float(resM.hips[i][1]), 2)) for i in range(0, 40, 2)], flush=True)
    for _s in ('Left', 'Right'): print('RAWPOUND', _s, [(i + 1, round(float(_P[i, resM.T.map[_s + 'Foot'], 0]), 2), round(float(_P[i, resM.T.map[_s + 'Foot'], 1]), 2), round(float(_P[i, resM.T.map[_s + 'Foot'], 2]), 2)) for i in range(40, 170, 5)], flush=True)
    sys.exit(0)
# shift so she stops at MOM_STOP when the pounding starts
fs = int(marks[1][0] + 10)
d = Vector((MOM_STOP.x - resM.hips[fs][0], MOM_STOP.y - resM.hips[fs][1]))
resM = mocap.apply(mom, mom_seq(), start_frame=1, at=(MOM_STOP.x + d.x, MOM_STOP.y + 3.2 + d.y), heading=0)
# the digging clip (her blows) steps on a shovel with the right foot and rocks onto the left toes: while she pounds she
# STANDS on both feet - each ankle is IK-planted on its spot (right: the spot it steps to while it is lifted anyway; left: its
# median), at its resting height, sole at its pre-dig angle; eased in/out (the legs stay mocap above the ankles)
def _dig_plant():
    T = resM.T; M = resM.M.copy(); P = mocap.target_fk(T, M, resM.hips)
    d0, d1 = int(marks[1][0]), int(marks[1][1]); ref = d0 - 2; post = min(len(M) - 1, d1 + 1)
    for s_ in ('Left', 'Right'):
        ia, it_ = T.map[s_ + 'Foot'], T.map[s_ + 'ToeBase']
        xy = P[post, ia, :2].copy()                # where she stands after the blows (the clip steps there as it starts)
        z0 = P[ref, ia, 2]
        w = np.array([smooth(f, d0, d0 + 12) * (1 - smooth(f, d1 - 8, d1 + 2)) for f in range(len(M))])
        tg = P[:, ia].copy()
        tg[:, :2] = tg[:, :2] * (1 - w[:, None]) + xy[None] * w[:, None]
        tg[:, 2] = z0 + (tg[:, 2] - z0) * (1 - w)
        Mn = leg_ik_fwd(T, M, resM.hips, s_, tg, P); msk = w > 0; M[msk] = Mn[msk]
        for j_ in (ia, it_):
            for f in np.nonzero(msk)[0]:
                M[f, j_] = np.array(Quaternion(Matrix(M[f, j_].tolist()).to_quaternion()).slerp(Matrix(M[ref, j_].tolist()).to_quaternion(), float(w[f])).to_matrix())
        P = mocap.target_fk(T, M, resM.hips)
        print('DIG plant', s_, 'spot', np.round(xy, 2), 'z', round(float(z0), 3), 'frames', d0, d1, flush=True)
    resM.M = M
    return M
def _kdbg(tag):
    if not os.environ.get('MOMDBG'): return
    _P = mocap.target_fk(resM.T, resM.M, resM.hips); out = []
    for i in (150, 289, 305, 318, 325):
        u_ = _P[i, resM.T.map['LeftLeg']] - _P[i, resM.T.map['LeftUpLeg']]; v_ = _P[i, resM.T.map['LeftFoot']] - _P[i, resM.T.map['LeftLeg']]
        out.append((i + 1, round(math.degrees(math.acos(max(-1, min(1, float(u_ @ v_) / np.linalg.norm(u_) / np.linalg.norm(v_)))))), round(float(resM.hips[i, 2]), 3)))
    print('KDBG', tag, out, flush=True)
_kdbg('after apply')
resM.M = S.rb_lean(resM.T, resM.M, 8.0)          # Rocketbox rest-pose calibration (trunk otherwise leans back)
resM.M = S.rb_knees(resM.T, resM.M, resM.hips)   # knees bend forward (rest legs are hyper-extended)
_kdbg('after rb_knees')
def calm_left_arm(T, M, marks, side='Left', a=None, b=None):
    """pay_handover's actor holds a wallet at his chest with the LEFT hand: on her that fist sinks into her chest.
    Her left arm only needs to hang relaxed while the right hand gets the keys: copy the left arm (relative to its
    parent) from the calm idle_still frames, blended in/out over 10 frames."""
    root = T.map[side + 'Shoulder']; arm = []
    for i in T.order:
        j = i
        while j >= 0 and j != root: j = T.parent[j]
        if j == root: arm.append(i)
    fi = int((marks[3][0] + marks[3][1]) / 2)
    rel = {i: M[fi, T.parent[i]].T @ M[fi, i] for i in arm}
    if a is None: a, b = int(marks[2][0]), int(marks[3][0]) + 6
    M = M.copy()
    from scipy.spatial.transform import Rotation as _R, Slerp as _Sl
    for f in range(max(0, a - 10), min(len(M), b + 1)):
        w = min(1.0, (f - (a - 10)) / 10.0) if f < a else 1.0
        if f > b - 10: w = min(w, max(0.0, (b - f) / 10.0))
        for i in arm:                                             # parents first: each child follows its updated parent
            tgt = M[f, T.parent[i]] @ rel[i]
            if w >= 1.0: M[f, i] = tgt; continue
            sl = _Sl([0, 1], _R.from_matrix([M[f, i], tgt])); M[f, i] = sl([w]).as_matrix()[0]
    print(side.upper(), 'ARM calm over frames', a, b, 'from idle frame', fi, flush=True)
    return M
resM.M = calm_left_arm(resM.T, resM.M, marks)
# kneel clip: the actor's right hand goes up to comfort someone's face - on her it's a pinched hand by her own face. Hang it until she reaches for him.
resM.M = calm_left_arm(resM.T, resM.M, marks, 'Right', int(marks[5][0]) + 6, len(resM.M) + 20)
# her left hand rests on her front knee - when that knee goes down she takes the hand off (it hangs, then reaches for him)
resM.M = calm_left_arm(resM.T, resM.M, marks, 'Left', int(marks[5][0]) + int(1.1 * FPS) + 2, len(resM.M) + 20)
def true_kneel(T, M, hips, marks):
    """The CMU kneel lands on the Rocketbox body as a low lunge (back knee ~35 cm up, leg out to the side).
    1) real one-knee kneel: back knee ON the mud just behind the hip, shin flat behind, toes tucked;
    2) then, as the kid comes, she brings the front knee down too and sits back halfway towards her heels - the way a
       parent gets down to a toddler's height (her shoulders drop ~12 cm, so she can hold him without bending over his head).
    Legs re-solved with two-bone IK, blended in."""
    P = mocap.target_fk(T, M, hips); M = M.copy(); hips = hips.copy(); n = len(M)
    k0 = int(marks[5][0]); k_dn = k0 + int(1.1 * FPS); k_st = k_dn - 16
    k2 = k_dn + 10; k2e = k2 + 20; DROP = float(os.environ.get('KNEELDROP', '0.12'))
    if not int(os.environ.get('KNEEL2', '0')): k2 = k2e = n + 999   # common sense: she stays on one knee for the hug (the 'sit back' phase slid the back knee along the mud)
    fwd_ = np.cross(P[k_dn, T.map['LeftUpLeg']] - P[k_dn, T.map['RightUpLeg']], [0, 0, 1.0]); fwd_[2] = 0; fwd_ /= np.linalg.norm(fwd_)
    back = min(('Left', 'Right'), key=lambda s_: float(np.dot(P[k_dn, T.map[s_ + 'Foot']] - P[k_dn, T.map['Hips']], fwd_)))
    front = 'Left' if back == 'Right' else 'Right'
    Lt = float(np.linalg.norm(P[0, T.map['LeftLeg']] - P[0, T.map['LeftUpLeg']])); Ls = float(np.linalg.norm(P[0, T.map['LeftFoot']] - P[0, T.map['LeftLeg']]))
    KR = 0.055                                                    # knee joint centre height when the knee cap rests on the mud
    # common sense (Zack D stance scan): kneeling, her weight is on the back KNEE and the whole FRONT SOLE - both on the mud.
    # The front foot stays planted where it stepped (flat, at its rest-pose ankle height); the hips come down far enough
    # for the back knee to reach the mud with the thigh nearly upright.
    fa_xy = P[k_st, T.map[front + 'Foot'], :2].copy()            # where the foot stands when she starts to go down
    _lat = P[k_dn, T.map['LeftUpLeg'], :2] - P[k_dn, T.map['RightUpLeg'], :2]; _lat /= np.linalg.norm(_lat)
    _dl = float(np.dot(P[k_dn, T.map[front + 'Leg'], :2] - fa_xy, _lat)) * float(os.environ.get('KFOOTLAT', '0.0'))
    fa_xy = fa_xy + _lat * _dl                                    # foot under the knee (not splayed out): her weight sits over the knee-foot base
    fa_xy = fa_xy - _lat * float(os.environ.get('KFOOTR', '0.08'))   # common sense (Zack D stance scan): leaning to the kid on her right, the front foot is under her body, not out to the left
    print('KNEEL front foot moved sideways under the knee (cm)', round(_dl * 100, 1), flush=True)
    RA_, RT_ = float(T.head(front + 'Foot')[2]), float(T.head(front + 'ToeBase')[2])
    _KFIX = {}
    def _leg(f, side, at, pole):
        iu, il, ia = T.map[side + 'UpLeg'], T.map[side + 'Leg'], T.map[side + 'Foot']
        hp = P[f, iu]
        nk, na = mocap.two_bone_ik(hp[None], P[f, il][None], P[f, ia][None], at[None], pole[None])
        R1 = mocap.swing((P[f, il] - hp)[None], (nk[0] - hp)[None])
        k1 = hp + R1[0] @ (P[f, il] - hp); a1 = k1 + R1[0] @ (P[f, ia] - P[f, il])
        R2 = mocap.swing((a1 - k1)[None], (na[0] - k1)[None])
        M[f, iu] = R1[0] @ M[f, iu]; M[f, il] = R2[0] @ R1[0] @ M[f, il]
    for f in range(k_st, n):
        wb = smooth(f, k_st, k_dn); wf = smooth(f, k2, k2e)
        if wb <= 0: continue
        ex_ = P[f, T.map[back + 'UpLeg'], 2] - (KR + 0.94 * Lt)
        if ex_ > 0:
            hips[f, 2] -= ex_ * wb; P[f] = mocap.target_fk(T, M[f:f + 1], hips[f:f + 1])[0]
        if wf <= 0:                                               # front leg: sole flat on the mud, foot planted (no slide)
            fw0 = np.cross(P[f, T.map['LeftUpLeg']] - P[f, T.map['RightUpLeg']], [0, 0, 1.0]); fw0[2] = 0; fw0 /= np.linalg.norm(fw0)
            ia = T.map[front + 'Foot']; it = T.map[front + 'ToeBase']
            at = P[f, ia] * (1 - wb) + np.array([fa_xy[0], fa_xy[1], RA_]) * wb
            if 0 < wb < 1 and abs(_dl) > 0.015: at = at + np.array([0, 0, 0.04]) * math.sin(math.pi * wb)   # a little step, not a slide
            _leg(f, front, at, (P[f, T.map[front + 'UpLeg']] + at) / 2 + fw0 * 0.6 + np.array([0, 0, 0.1]))
            Pf = mocap.target_fk(T, M[f:f + 1], hips[f:f + 1])[0]
            v = Pf[it] - Pf[ia]; dz = (v[2] - (RT_ - RA_)) * wb
            ax = np.cross(v, [0, 0, 1.0]); ax /= np.linalg.norm(ax) + 1e-9
            from scipy.spatial.transform import Rotation as _R
            Rl = _R.from_rotvec(ax * math.asin(max(-0.6, min(0.6, dz / (np.linalg.norm(v) + 1e-9))))).as_matrix()
            if np.dot(Rl @ v, [0, 0, 1.0]) > v[2] and dz > 0: Rl = Rl.T
            if np.dot(Rl @ v, [0, 0, 1.0]) < v[2] and dz < 0: Rl = Rl.T
            M[f, ia] = Rl @ M[f, ia]; M[f, it] = Rl @ M[f, it]
            P[f] = mocap.target_fk(T, M[f:f + 1], hips[f:f + 1])[0]
        if wf > 0:
            hips[f, 2] -= DROP * wf; P[f] = mocap.target_fk(T, M[f:f + 1], hips[f:f + 1])[0]
        fw = np.cross(P[f, T.map['LeftUpLeg']] - P[f, T.map['RightUpLeg']], [0, 0, 1.0]); fw[2] = 0; fw /= np.linalg.norm(fw)
        for side, w, sgn in ((back, wb, -1 + 2 * wf), (front, wf, 1.0)):
            if w <= 0: continue
            iu, il, ia = T.map[side + 'UpLeg'], T.map[side + 'Leg'], T.map[side + 'Foot']
            hp = P[f, iu]; H = hp[2] - KR
            b_ = math.sqrt(max(0.0, Lt * Lt - H * H))
            kd = np.array([hp[0], hp[1], KR]) + fw * b_ * sgn       # knee on the mud: behind the hip (one knee), in front (sitting back)
            KT_ = float(os.environ.get('KTOE', '0.09'))                   # ankle height behind the knee: the tucked toes' tips (not the toe joint) rest on the mud
            ad = kd - fw * math.sqrt(Ls * Ls - KT_ ** 2) + np.array([0, 0, KT_])   # shin behind the knee, toes tucked
            if side == back and sgn < 0:                          # once down, the back knee and foot stay where they rest on the mud
                if w >= 1 and _KFIX.get('kd') is None: _KFIX['kd'], _KFIX['ad'] = kd.copy(), ad.copy()
                if _KFIX.get('kd') is not None: kd, ad = _KFIX['kd'].copy(), _KFIX['ad'].copy()
            kt = P[f, il] * (1 - w) + kd * w; at = P[f, ia] * (1 - w) + ad * w
            if 0 < w < 1: at = at + np.array([0, 0, float(os.environ.get('KLIFT', '0.08'))]) * math.sin(math.pi * w)   # common sense: the foot steps back through the air (no drag on the mud)
            nk, na = mocap.two_bone_ik(hp[None], P[f, il][None], P[f, ia][None], at[None], kt[None])
            R1 = mocap.swing((P[f, il] - hp)[None], (nk[0] - hp)[None])
            k1 = hp + R1[0] @ (P[f, il] - hp); a1 = k1 + R1[0] @ (P[f, ia] - P[f, il])
            R2 = mocap.swing((a1 - k1)[None], (na[0] - k1)[None])
            M[f, iu] = R1[0] @ M[f, iu]; M[f, il] = R2[0] @ R1[0] @ M[f, il]
            toe_i = T.map.get(side + 'ToeBase')
            if toe_i is not None:
                Pf = mocap.target_fk(T, M[f:f + 1], hips[f:f + 1])[0]
                cur = Pf[toe_i] - Pf[ia]; want = -fw * 0.75 + np.array([0, 0, -0.66])
                want = cur * (1 - w) + want / np.linalg.norm(want) * np.linalg.norm(cur) * w
                Rf = mocap.swing(cur[None], want[None])[0]; M[f, ia] = Rf @ M[f, ia]; M[f, toe_i] = Rf @ M[f, toe_i]
            P[f] = mocap.target_fk(T, M[f:f + 1], hips[f:f + 1])[0]
    print('KNEEL back leg', back, 'one knee', k_st, k_dn, 'both knees + sit back', k2, k2e, 'drop', DROP, flush=True)
    # common sense (owner's stills): once the back knee is down it STAYS on the mud - she leans in to the kid from the
    # waist, her hips never rise or slide forward off the knee (the clip's lean-in would lift the knee 12 cm)
    ib_u, ib_k, ib_a = T.map[back + 'UpLeg'], T.map[back + 'Leg'], T.map[back + 'Foot']
    K0 = P[k_dn, ib_k].copy(); A0 = P[k_dn, ib_a].copy(); Lk = float(np.linalg.norm(P[k_dn, ib_u] - K0)); moved = 0.0
    tgF = P[:, T.map[front + 'Foot']].copy()
    for f in range(k_dn, n):
        up = P[f, ib_u]; d = float(np.linalg.norm(up - K0))
        w = smooth(f, k_dn, k_dn + 4); dv = (K0 + (up - K0) * (Lk / d) - up) * w   # her hip pivots round the knee on the mud
        hips[f] = hips[f] + dv; moved = max(moved, float(np.linalg.norm(dv)))
        P[f] = mocap.target_fk(T, M[f:f + 1], hips[f:f + 1])[0]
        up = P[f, ib_u]
        _leg(f, back, A0 * w + P[f, ib_a] * (1 - w), K0 + (K0 - (up + A0) / 2) * 2.0)            # knee and tucked foot stay put
        P[f] = mocap.target_fk(T, M[f:f + 1], hips[f:f + 1])[0]
        kf = P[f, T.map[front + 'Leg']]; uf = P[f, T.map[front + 'UpLeg']]
        _leg(f, front, tgF[f], kf + (kf - (uf + tgF[f]) / 2) * 2.0)                        # front sole stays where it stands
        P[f] = mocap.target_fk(T, M[f:f + 1], hips[f:f + 1])[0]
    print('KNEEL knee stays down: hips moved max cm', round(moved * 100, 1), 'back knee z', round(float(P[k_dn:, ib_k, 2].min()), 3), '-', round(float(P[k_dn:, ib_k, 2].max()), 3),
          'knee drift cm', round(float(np.linalg.norm(P[k_dn:, ib_k] - K0, axis=1).max()) * 100, 1), 'front foot drift cm', round(float(np.linalg.norm(P[k_dn:, T.map[front + 'Foot']] - tgF[k_dn:], axis=1).max()) * 100, 1), flush=True)
    if os.environ.get('KNDBG'):
        for f in range(k_st - 4, n, 8):
            print('KNDBG', f, 'hipz', round(float(hips[f, 2]), 3), 'backknee z', round(float(P[f, T.map[back + 'Leg'], 2]), 3),
                  'back ank/toe z', round(float(P[f, T.map[back + 'Foot'], 2]), 3), round(float(P[f, T.map[back + 'ToeBase'], 2]), 3),
                  'front ank/toe', np.round(P[f, T.map[front + 'Foot']], 3).tolist(), round(float(P[f, T.map[front + 'ToeBase'], 2]), 3),
                  'rest', round(RA_, 3), round(RT_, 3), flush=True)
    return M, hips
_SEGS = [('Hips', 'Spine', 0.142), ('Spine', 'Neck', 0.355), ('Head', None, 0.081)] + [
    (s_ + a_, (s_ + b_) if b_ else None, w_) for s_ in ('Left', 'Right') for a_, b_, w_ in
    (('Arm', 'ForeArm', 0.028), ('ForeArm', 'Hand', 0.016), ('Hand', None, 0.006), ('UpLeg', 'Leg', 0.100), ('Leg', 'Foot', 0.0465), ('Foot', 'ToeBase', 0.0145))]
def _com(T, P):
    c = np.zeros((len(P), 3)); W_ = 0.0
    for a_, b_, w_ in _SEGS:
        ia_ = T.map.get(a_)
        if ia_ is None: continue
        q = P[:, ia_] if b_ is None or T.map.get(b_) is None else (P[:, ia_] + P[:, T.map[b_]]) / 2
        c += q * w_; W_ += w_
    return c / W_
_REST = {}
def _support(T, P, f):
    """the parts of her soles that really touch the mud, as points: the heel only when it is down, the ball/toes
    only when they are down (a raised heel = standing on the toes; a hovering foot holds no weight)"""
    pts = []
    for s_ in ('Left', 'Right'):
        ia_, it_ = T.map[s_ + 'Foot'], T.map[s_ + 'ToeBase']
        if s_ not in _REST: _REST[s_] = (float(T.head(s_ + 'Foot')[2]), float(T.head(s_ + 'ToeBase')[2]))   # flat-foot heights of the rig's rest pose
    # the floor fix later puts her lowest point on the mud: what touches is what is lowest on this frame (within 1.2 cm)
    hs = {s_: (P[f, T.map[s_ + 'Foot'], 2] - _REST[s_][0], P[f, T.map[s_ + 'ToeBase'], 2] - _REST[s_][1]) for s_ in ('Left', 'Right')}
    g0 = min(min(v) for v in hs.values())
    for s_ in ('Left', 'Right'):
        ia_, it_ = T.map[s_ + 'Foot'], T.map[s_ + 'ToeBase']
        an, to = P[f, ia_], P[f, it_]; ra, rt = _REST[s_][0] + g0, _REST[s_][1] + g0
        d = (to - an)[:2]; d = d / (np.linalg.norm(d) + 1e-9); l = np.array([-d[1], d[0]])
        if an[2] <= ra + 0.012: pts += [an[:2] - d * 0.05 + l * 0.035, an[:2] - d * 0.05 - l * 0.035]
        if to[2] <= rt + 0.012: pts += [to[:2] + d * 0.05 + l * 0.04, to[:2] + d * 0.05 - l * 0.04, to[:2] + l * 0.045, to[:2] - l * 0.045]
    return np.array(pts)
def _to_hull(pts, c):
    """vector from c to the nearest point of the convex hull of pts (0 if inside)"""
    from scipy.spatial import ConvexHull
    if len(pts) < 3: return np.zeros(2)
    hu = ConvexHull(pts); E = hu.equations
    MG = float(os.environ.get('BALMARGIN', '0.04'))
    if np.all(E[:, :2] @ c + E[:, 2] <= -MG): return np.zeros(2)  # inside with 5 cm to spare (the sole that really touches is smaller than the foot)
    best = None; V = pts[hu.vertices]
    for i in range(len(V)):
        a_, b_ = V[i], V[(i + 1) % len(V)]; t = np.clip(np.dot(c - a_, b_ - a_) / (np.dot(b_ - a_, b_ - a_) + 1e-12), 0, 1)
        q = a_ + (b_ - a_) * t; n_ = q - c
        if best is None or np.linalg.norm(n_) < np.linalg.norm(best): best = n_
    inside = np.all(E[:, :2] @ c + E[:, 2] <= 0)
    L = np.linalg.norm(best) + 1e-9
    return (best / L) * (MG - L) * -1 if inside else best + best / L * MG
def leg_ik_fwd(T, M, hips, side, target, P=None):
    """mocap.leg_ik with a stable pole: the knee always points forward over the toes (mocap.leg_ik takes the pole
    from the current knee, which flips between frames when the leg is almost straight -> knee 'bent backwards')"""
    if P is None: P = mocap.target_fk(T, M, hips)
    iu, il, ia, it = T.map[side + 'UpLeg'], T.map[side + 'Leg'], T.map[side + 'Foot'], T.map[side + 'ToeBase']
    hp, kn, an = P[:, iu], P[:, il], P[:, ia]
    fw = np.cross(P[:, T.map['LeftUpLeg']] - P[:, T.map['RightUpLeg']], [0, 0, 1.0]); fw[:, 2] = 0
    fw /= np.linalg.norm(fw, axis=-1, keepdims=True) + 1e-9
    tf = P[:, it] - an; tf[:, 2] = 0; tf /= np.linalg.norm(tf, axis=-1, keepdims=True) + 1e-9
    d = fw + tf; d /= np.linalg.norm(d, axis=-1, keepdims=True) + 1e-9
    pole = (hp + target) / 2 + d * 0.6
    nk, na = mocap.two_bone_ik(hp, kn, an, target, pole)
    M = M.copy(); R1 = mocap.swing(kn - hp, nk - hp)
    kn1 = hp + np.einsum('fij,fj->fi', R1, kn - hp); an1 = kn1 + np.einsum('fij,fj->fi', R1, an - kn)
    R2 = mocap.swing(an1 - kn1, na - kn1)
    M[:, iu] = R1 @ M[:, iu]; M[:, il] = R2 @ R1 @ M[:, il]
    return M
def balance_hips(T, M, hips, a, b):
    """common sense: leaning over the croc she keeps her weight over her feet - hips back (knees a little bent),
    feet stay where they are (legs re-solved with IK). Only while she stands and works (a..b)."""
    hips = hips.copy(); P0 = mocap.target_fk(T, M, hips); M = M.copy(); tot = np.zeros((len(M), 2))
    anks = {s_: P0[:, T.map[s_ + 'Foot']].copy() for s_ in ('Left', 'Right')}
    _support(T, P0, a)                                            # fills _REST (each foot's resting ankle / toe height)
    # common sense: standing there she stands on BOTH feet, flat and still on the mud (the drumming clip taps the
    # pedals with its feet - she doesn't): each foot is locked where it stands on its flattest frame, blended in/out
    # where she stands while she works (median foot position), and the lock ends before her next real step
    med = {s_: np.median(anks[s_][a + 15:b - 15, :2], axis=0) for s_ in anks}
    far = np.array([any(np.linalg.norm(anks[s_][f, :2] - med[s_]) > 0.06 for s_ in anks) for f in range(len(M))])
    for f in range(a + 40, b - 15):                                # a real step = the foot stays away (a pedal tap comes back)
        if f + 45 <= b and far[f:f + 45].all(): b = f; _BAL_CUT[0] = f; break      # (the idle clip's feet stand a little elsewhere: hers stay put)
    ok_ = [f for f in range(a + 15, b - 15) if all(np.linalg.norm(anks[s_][f, :2] - med[s_]) < 0.03 for s_ in anks)]
    # flattest frame: heel and ball of each foot at the same height above their rest heights (whole sole down)
    fl_ = [sum(abs((P0[f, T.map[s_ + 'Foot'], 2] - _REST[s_][0]) - (P0[f, T.map[s_ + 'ToeBase'], 2] - _REST[s_][1])) for s_ in anks) for f in ok_]
    fref = ok_[int(np.argmin(fl_))]
    from scipy.spatial.transform import Rotation as _R, Slerp as _Sl
    for s_ in anks:                                               # level each foot on that frame: heel and ball both down
        ia_, it_ = T.map[s_ + 'Foot'], T.map[s_ + 'ToeBase']
        an, to = P0[fref, ia_], P0[fref, it_]; v = to - an
        dz = (to[2] - an[2]) - (_REST[s_][1] - _REST[s_][0])
        ax = np.cross(v, [0, 0, 1.0]); ax /= np.linalg.norm(ax) + 1e-9
        ang = math.asin(max(-0.5, min(0.5, dz / (np.linalg.norm(v) + 1e-9))))
        Rl = _R.from_rotvec(ax * ang).as_matrix()
        if np.dot(Rl @ v, [0, 0, 1.0]) > v[2]: Rl = Rl.T             # rotate the toe DOWN
        for j_ in ('Foot', 'ToeBase'): M[fref, T.map[s_ + j_]] = Rl @ M[fref, T.map[s_ + j_]]
    P0 = mocap.target_fk(T, M, hips)
    gl = min(min(P0[fref, T.map[s_ + 'Foot'], 2] - _REST[s_][0], P0[fref, T.map[s_ + 'ToeBase'], 2] - _REST[s_][1]) for s_ in anks)
    hips0 = hips.copy(); WV = {}
    for s_ in anks:
        tgt = P0[fref, T.map[s_ + 'Foot']].copy()
        tgt[2] -= max(P0[fref, T.map[s_ + 'Foot'], 2] - _REST[s_][0], P0[fref, T.map[s_ + 'ToeBase'], 2] - _REST[s_][1]) - gl   # both at the same level
        # common sense: a planted foot never slides - the lock is blended in/out ONLY while that foot is in the air
        # (the step before she stops, the first step of the walk), so on the mud it stays put
        az = anks[s_][:, 2]; sp = np.r_[0, np.linalg.norm(np.diff(anks[s_][:, :2], axis=0), axis=1)] * FPS
        lo_ = np.array([az[max(0, f - 20):f + 21].min() for f in range(len(az))])
        air = az > lo_ + 0.025                                   # lifted (a low shuffle of the clip is not a step: the foot stays put)
        wv = np.zeros(len(M)); wv[a:b] = 1.0
        for d_, st_, NS in ((1, b, 1), (-1, a - 1, 1)):           # after the window / before it
            if d_ < 0: air = sp > 0.8                            # the run in: a foot on the mud is the one that is not moving (its height still changes in the run clip)
            f = st_
            while 0 <= f < len(M) and not air[f]: wv[f] = 1.0; f += d_     # still standing on the locked spot
            # common sense: the offset to the locked spot is shared out over the last few steps (each step a little
            # longer or shorter), never crammed into one swing (a foot flying 70 cm in a frame); on the mud it holds
            segs = []
            while 0 <= f < len(M) and len([x for x in segs if x[0]]) < NS:
                isair = bool(air[f]); g_ = f
                while 0 <= g_ < len(M) and bool(air[g_]) == isair: g_ += d_
                segs.append((isair, list(range(f, g_, d_)))); f = g_
            while segs and not segs[-1][0]: segs.pop()
            Ls = sum(len(x[1]) for x in segs if x[0]); c = 0; w_ = 1.0
            for isair, frs in segs:
                for g_ in frs:
                    if isair: c += 1; w_ = 1 - smooth(c, 0, Ls + 1)
                    wv[g_] = w_
            air = az > lo_ + 0.025
        WV[s_] = wv
        if os.environ.get('RUNDBG'): print('RUNDBG wv', s_, np.round(wv[:26], 2).tolist(), 'air', ''.join('A' if x else '.' for x in (sp > 0.8)[:26]), flush=True)
        print('BALANCE', s_, 'lock frames', int(np.argmax(wv > 0)) + 1, '-', int(len(wv) - np.argmax(wv[::-1] > 0)), flush=True)
        for f in range(len(M)):
            w = wv[f]
            if w <= 0: continue
            anks[s_][f] = anks[s_][f] * (1 - w) + tgt * w
            for j_ in ('Foot', 'ToeBase'):
                ij = T.map[s_ + j_]
                M[f, ij] = M[fref, ij] if w >= 1 else _Sl([0, 1], _R.from_matrix([M[f, ij], M[fref, ij]]))([w]).as_matrix()[0]
    print('BALANCE feet locked flat from frame', fref, 'window', a, b, 'feet at', {k: np.round(v, 2).tolist() for k, v in med.items()}, flush=True)
    P0 = mocap.target_fk(T, M, hips)
    def _ik(M, hips, P):
        for s_ in anks:
            Mn = leg_ik_fwd(T, M, hips, s_, anks[s_], P)
            chg = (WV[s_] > 0) | (np.linalg.norm(hips - hips0, axis=1) > 1e-6)   # only where the foot is locked or the hips moved
            M = M.copy(); M[chg] = Mn[chg]; P = mocap.target_fk(T, M, hips)
        return M, P
    M, P0 = _ik(M, hips, P0)                                     # support is judged on the planted feet
    for it_ in range(11):
        P = mocap.target_fk(T, M, hips); C = _com(T, P); need = np.zeros((len(M), 2))
        for f in range(a, b):
            need[f] = _to_hull(_support(T, P0, f), C[f, :2])
        need = mocap.smooth(need, 4.0)
        w = np.array([smooth(f, a, a + 15) * (1 - smooth(f, b - 15, b)) for f in range(len(M))])
        add = need * w[:, None] / 0.75; tot += add
        hips[:, :2] += add
        hips[:, 2] -= 0.15 * np.linalg.norm(add, axis=1)          # knees bend a little as the hips go back
        P = mocap.target_fk(T, M, hips)
        # a leg locked to its foot must keep the knee a little bent (never straight / bent backwards): lower the hips where needed
        low_ = np.zeros(len(M))
        for s_ in ('Left', 'Right'):
            hp_ = P[:, T.map[s_ + 'UpLeg']]; kn_ = P[:, T.map[s_ + 'Leg']]; an_ = P[:, T.map[s_ + 'Foot']]
            L_ = 0.975 * (np.linalg.norm(kn_ - hp_, axis=-1) + np.linalg.norm(an_ - kn_, axis=-1))
            d_ = anks[s_] - hp_; dxy = np.linalg.norm(d_[:, :2], axis=-1)
            low_ = np.maximum(low_, np.maximum(0, -d_[:, 2] - np.sqrt(np.maximum(L_ ** 2 - dxy ** 2, 0))))
        low_ = low_ * (w > 0)                                       # only while she stands and works (a locked foot out of reach steps, it does not pull her down)
        low_ = mocap.smooth(np.max([np.roll(low_, k_) for k_ in range(-3, 4)], axis=0), 2.0)   # spread over the neighbours (no jerk)
        low_ = np.minimum(low_, 0.10)
        hips[:, 2] -= low_; P = mocap.target_fk(T, M, hips)
        M, P = _ik(M, hips, P)
        worst = max(np.linalg.norm(_to_hull(_support(T, P0, f), _com(T, P[f:f + 1])[0, :2])) for f in range(a + 15, b - 15))
        print('BALANCE pass', it_, 'hips moved max cm', round(float(np.linalg.norm(tot, axis=1).max()) * 100, 1), 'COM outside feet worst cm', round(worst * 100, 1), flush=True)
        if worst < 0.005: break
    return M, hips
_ba, _bb = int(marks[0][1]), int(marks[4][0])
def kid_plant(T, M, hips, rng=None, lift=0.035, label='KID', maxcreep=9.0, lockat='mean', fwdpole=False):
    """common sense (Zack D foot scan): the toddler's walk clip, scaled to his size, lets a standing foot creep along the
    mud. Every stance (foot low and slow) is locked to one spot; the foot only moves while it is in the air."""
    P = mocap.target_fk(T, M, hips); M = M.copy()
    ST = {}
    for s_ in ('Left', 'Right'):
        an_ = P[:, T.map[s_ + 'Foot']]; sp_ = np.r_[0, np.linalg.norm(np.diff(an_[:, :2], axis=0), axis=1)] * FPS
        lo2 = np.array([an_[max(0, f - 15):f + 16, 2].min() for f in range(len(an_))])
        ST[s_] = ((sp_ < 0.35) & (an_[:, 2] < lo2 + 0.02), an_[:, 2] < lo2 + 0.02)
    # a low foot that moves while the other foot is in the air is the one he stands on: it is locked too
    ST = {s_: ST[s_][0] | (ST[s_][1] & ~ST['Right' if s_ == 'Left' else 'Left'][0]) for s_ in ST}
    for s_ in ('Left', 'Right'):
        other = ST['Right' if s_ == 'Left' else 'Left']
        an = P[:, T.map[s_ + 'Foot']].copy(); sp = np.r_[0, np.linalg.norm(np.diff(an[:, :2], axis=0), axis=1)] * FPS
        lo_ = np.array([an[max(0, f - 15):f + 16, 2].min() for f in range(len(an))])
        st = ST[s_].copy()
        ext = np.zeros(len(st), bool)
        for f in range(1, len(st)):                               # a foot lifts only once the other one is down (one foot always on the mud)
            if st[f - 1] and not st[f] and not other[f] and an[f, 2] < lo_[f] + 0.06: st[f] = True; ext[f] = True
        for f in range(1, len(st) - 4):                           # a 1-3 frame low 'gap' between two stances is one stance (no skate)
            if st[f - 1] and not st[f]:
                g = f
                while g < len(st) and not st[g] and g - f < 4: g += 1
                if g < len(st) and st[g] and an[f:g, 2].max() < lo_[f:g].min() + 0.03:
                    a0 = f - 1
                    while a0 > 0 and st[a0 - 1]: a0 -= 1
                    b0 = g
                    while b0 < len(st) and st[b0]: b0 += 1
                    seg_ = an[a0:b0, :2]
                    if np.linalg.norm(seg_ - seg_.mean(0), axis=1).max() < 0.09: st[f:g] = True   # only a small creep, not a real step
        tg = an.copy(); wt = np.zeros(len(an)); f = 0; nl = 0; pe_ = None; plk_ = None
        if os.environ.get('MOMDBG') and label == 'MOM': print('MOMST', s_, ''.join('S' if st[i] else ('o' if other[i] else '.') for i in range(300, 345)), [round(float(an[i, 2] - lo_[i]), 3) for i in range(318, 334)], [round(float(sp[i]), 2) for i in range(318, 334)], flush=True)
        while f < len(an):
            if not st[f]: f += 1; continue
            g = f
            while g < len(an) and st[g]: g += 1
            if g - f >= 4 and np.linalg.norm(an[f:g, :2] - an[f:g, :2].mean(0), axis=1).max() > maxcreep: f = g; continue   # a real step, not a creep: leave it
            if g - f >= 4:
                lk = an[f:g, :2].mean(0) if lockat == 'mean' else an[f, :2].copy(); nl += 1
                if pe_ is not None and f - pe_ < 5 and an[pe_:f + 1, 2].max() < lo_[pe_:f + 1].min() + 0.03:
                    lk = plk_                                          # it never lifted: still the same spot on the mud
                pe_, plk_ = g, lk
                for k in range(f - 4, g + 4):
                    if 0 <= k < len(an):
                        w = 1.0 if f <= k < g else (1 - smooth(f - k, 0, 5) if k < f else 1 - smooth(k - g + 1, 0, 5))
                        if w > wt[k]: wt[k] = w; tg[k, :2] = an[k, :2] * (1 - w) + lk * w
                        if ext[k] and k > 0: tg[k, 2] = min(tg[k, 2], tg[k - 1, 2])   # still standing on it: it does not lift yet
            f = g
        # a swing that shuffles along the mud lifts the foot clear (a real little step: ~3 cm up)
        f = 0
        while f < len(an):
            if wt[f] >= 1 or sp[f] < 0.2: f += 1; continue
            g = f
            while g < len(an) and wt[g] < 1 and sp[g] >= 0.2: g += 1
            if g - f >= 2 and an[f:g, 2].max() < lo_[f:g].min() + 0.03 and np.linalg.norm(an[g - 1, :2] - an[f, :2]) > 0.04:
                ow = mocap.smooth(other.astype(float), 1.0)                # only while the other foot stands on the mud
                for k in range(f, g):
                    tg[k, 2] += lift * math.sin(math.pi * (k - f + 0.5) / (g - f)) * float(ow[k]); wt[k] = max(wt[k], 1e-3)
            f = g
        if rng is not None:                                       # only inside rng, eased in/out at its ends
            rw = np.array([smooth(k, rng[0], rng[0] + 6) * (1 - smooth(k, rng[1] - 6, rng[1])) for k in range(len(an))])
            tg = an + (tg - an) * rw[:, None]; wt = wt * rw
        Mn = (leg_ik_fwd if fwdpole else mocap.leg_ik)(T, M, hips, s_, tg, P); chg = wt > 0   # kid: knee in its own plane (crawling knees stay off the mud)
        M[chg] = Mn[chg]; P = mocap.target_fk(T, M, hips)
        print(label, 'plant', s_, 'stances locked', nl, 'max creep removed cm', round(float(np.linalg.norm((tg - an)[:, :2], axis=1).max()) * 100, 1), flush=True)
    # one foot is always on the mud: on a frame where both are up, the lower one is put down (eased over 3 frames)
    lo = {s_: np.array([P[max(0, f - 15):f + 16, T.map[s_ + 'Foot'], 2].min() for f in range(len(P))]) for s_ in ('Left', 'Right')}
    for _pass in range(0 if label == 'MOMRUN' else 2):          # a run has its moment in the air: left as it is
        P = mocap.target_fk(T, M, hips); up = {s_: P[:, T.map[s_ + 'Foot'], 2] - lo[s_] for s_ in lo}
        both = (up['Left'] > 0.014) & (up['Right'] > 0.014)
        if rng is not None: both &= np.array([rng[0] <= k + 1 <= rng[1] for k in range(len(P))])
        if not both.any(): break
        for s_ in ('Left', 'Right'):
            o_ = 'Right' if s_ == 'Left' else 'Left'; dz = np.zeros(len(P))
            for k in np.nonzero(both & (up[s_] <= up[o_]))[0]:
                for j in range(k - 3, k + 4):
                    if 0 <= j < len(P): dz[j] = max(dz[j], (up[s_][k] - 0.009) * (1 - abs(j - k) / 4))   # down to just above its lowest: a tilted sole never digs in
            if not dz.any(): continue
            tg = P[:, T.map[s_ + 'Foot']].copy(); tg[:, 2] -= dz
            Mn = (leg_ik_fwd if fwdpole else mocap.leg_ik)(T, M, hips, s_, tg, P); chg = dz > 0; M[chg] = Mn[chg]
        print(label, 'plant both-up frames put down', int(both.sum()), flush=True)
    return M
if os.environ.get('MOMDBG'):
    _P = mocap.target_fk(resM.T, resM.M, resM.hips)
    print('MOMDBG pre-balance R', [(i + 1, round(float(_P[i, resM.T.map['RightFoot'], 0]), 2), round(float(_P[i, resM.T.map['RightFoot'], 2]), 3)) for i in range(316, 336, 2)], flush=True)
    print('MOMDBG pre-balance L', [(i + 1, round(float(_P[i, resM.T.map['LeftFoot'], 0]), 2), round(float(_P[i, resM.T.map['LeftFoot'], 2]), 3)) for i in range(316, 336, 2)], flush=True)
_BAL_CUT = [None]
def _rundbg(tag):
    if not os.environ.get('RUNDBG'): return
    _P = mocap.target_fk(resM.T, resM.M, resM.hips)
    print('RUNDBG', tag, 'L', [round(float(_P[i, resM.T.map['LeftFoot'], 1]), 2) for i in range(0, 26)], 'R', [round(float(_P[i, resM.T.map['RightFoot'], 1]), 2) for i in range(0, 26)], flush=True)
_rundbg('pre-balance')
_dig_plant()
resM.M, resM.hips = balance_hips(resM.T, resM.M, resM.hips, _ba - 6, _bb)
_rundbg('post-balance')
# common sense (Zack D foot scan): walking to the kid her standing foot never skates; a step lifts clear of the mud
_kst = int(marks[5][0]) + int(1.1 * FPS) - 16
resM.M = kid_plant(resM.T, resM.M, resM.hips, rng=(_bb - 30, _kst + 8), lift=0.05, label='MOM', maxcreep=0.30, lockat='start', fwdpole=True)
# the run in: each footfall stays where it lands (the run clip's stance foot creeps a little on her size)
# (the run's own footfalls already stay put within 1-2 cm: no extra run plant - it held a foot back and made it leap)
_rundbg('post-MOMRUN')
_rundbg('post-runplant')
if os.environ.get('RUNDBG'): sys.exit(0)
# then she goes down on one knee from where she stands (after the feet are planted: the kneel starts from the planted feet)
_kdbg('before kneel')
resM.M, resM.hips = true_kneel(resM.T, resM.M, resM.hips, marks)
if os.environ.get('MOMDBG'):
    _P = mocap.target_fk(resM.T, resM.M, resM.hips)
    for s_ in ('Left', 'Right'):
        an = _P[:, resM.T.map[s_ + 'Foot']]
        print('MOMDBG', s_, [(i + 1, round(float(an[i, 0]), 2), round(float(an[i, 1]), 2), round(float(an[i, 2]), 3)) for i in list(range(0, 40, 1)) + list(range(330, 380, 3))], flush=True)
        u_ = _P[:, resM.T.map[s_ + 'Leg']] - _P[:, resM.T.map[s_ + 'UpLeg']]; v_ = _P[:, resM.T.map[s_ + 'Foot']] - _P[:, resM.T.map[s_ + 'Leg']]
        kn_ = np.degrees(np.arccos(np.clip((u_ * v_).sum(-1) / np.linalg.norm(u_, axis=-1) / np.linalg.norm(v_, axis=-1), -1, 1)))
        print('MOMDBG legpts', s_, [(i + 1, np.round(_P[i, resM.T.map[s_ + 'UpLeg']], 2).tolist(), np.round(_P[i, resM.T.map[s_ + 'Leg']], 2).tolist()) for i in (328, 330, 333, 336)], flush=True)
        print('MOMDBG knee bend', s_, [(i + 1, round(float(kn_[i]))) for i in list(range(0, 60, 2)) + list(range(330, 380, 3))], flush=True)
    os._exit(0)
if os.environ.get('BALDBG') and not os.environ.get('KIDDBG'):
    _P = mocap.target_fk(resM.T, resM.M, resM.hips); _C = _com(resM.T, _P)
    for f in range(_ba, _bb, 6):
        sp = _support(resM.T, _P, f); o_ = _to_hull(sp, _C[f, :2])
        print('BALDBG', f, 'npts', len(sp), 'out cm', round(float(np.linalg.norm(o_)) * 100, 1), 'com', np.round(_C[f, :2], 2),
              'anks', [np.round(_P[f, resM.T.map[s_ + 'Foot']], 2).tolist() for s_ in ('Left', 'Right')],
              'toes', [np.round(_P[f, resM.T.map[s_ + 'ToeBase']], 2).tolist() for s_ in ('Left', 'Right')], 'rest', {k: np.round(v, 3).tolist() for k, v in _REST.items()}, flush=True)
    _fw = np.cross(_P[:, resM.T.map['LeftUpLeg']] - _P[:, resM.T.map['RightUpLeg']], [0, 0, 1.0]); _fw[:, 2] = 0; _fw /= np.linalg.norm(_fw, axis=-1, keepdims=True)
    _sd = np.cross(_fw, [0, 0, 1.0])
    for s_ in ('Left', 'Right'):
        u_ = _P[:, resM.T.map[s_ + 'Leg']] - _P[:, resM.T.map[s_ + 'UpLeg']]; v_ = _P[:, resM.T.map[s_ + 'Foot']] - _P[:, resM.T.map[s_ + 'Leg']]
        kd_ = np.degrees(np.arcsin(np.clip(-(np.cross(u_, v_) * _sd).sum(-1) / (np.linalg.norm(u_, axis=-1) * np.linalg.norm(v_, axis=-1)), -1, 1)))
        bad_ = [i + 1 for i in range(len(kd_)) if kd_[i] < -8]
        print('BALDBG knee', s_, 'min', round(float(kd_.min()), 1), 'bad frames', bad_[:40], flush=True)
    os._exit(0)
mom.animation_data.action = mocap.write_action(resM.T, resM.M, resM.hips, 1, 'mom_lean')
MOM_END = Vector(resM.hips[-1][:2])

def floor_fix(arm, objs, hips, f0, label):
    """per-frame lowest vertex of the skinned body -> hip height correction (feet ON the mud: no sinking, no floating)"""
    lows = []
    for i in range(len(hips)):
        sc.frame_set(f0 + i); dg = bpy.context.evaluated_depsgraph_get(); lo = 9.0
        for o in objs:
            if o.type != 'MESH' or o.hide_render: continue
            e = o.evaluated_get(dg); m = e.to_mesh(); mw = o.matrix_world
            for k in range(0, len(m.vertices), 1):
                z = (mw @ m.vertices[k].co).z
                if z < lo: lo = z
            e.to_mesh_clear()
        lows.append(lo)
    c = -np.array(lows)
    n = len(c); med = np.array([np.median(c[max(0, i - 2):i + 3]) for i in range(n)])
    sm = np.array([med[max(0, i - 1):i + 2].mean() for i in range(n)])
    sm = np.clip(sm, c, c + 0.010)          # smoothing may never push a foot into the mud, or lift it more than 1 cm
    hips[:, 2] += sm
    print('FLOORFIX', label, 'corr cm min/max', round(sm.min() * 100, 1), round(sm.max() * 100, 1), flush=True)
    return hips
resM.hips = floor_fix(mom, mom_objs, resM.hips, 1, 'mom')
print('MOM stop', resM.hips[fs][:2], 'end', MOM_END, flush=True)

# right-hand IK: the key tip goes into the eye at T_PUNCT (eased in/out around the stab)
T_ = resM.T
Pm = mocap.target_fk(T_, resM.M, resM.hips)
ih = T_.map['RightHand']; ish = T_.map['RightArm']
f_in, f_hit, f_out = F(T_PUNCT - 0.55), F(T_PUNCT), F(T_PUNCT + 0.55)
eye_pts = {f: eye_world(f) for f in range(f_in, f_out + 1)}
tgt = Pm[:, ih].copy()
for f in range(f_in, f_out + 1):
    i = f - 1
    e = np.array(eye_pts[f]); sh = Pm[i, ish]
    d = (sh - e); d /= np.linalg.norm(d)
    wrist = e + d * 0.115                       # key (7 cm) + fist: wrist 11.5 cm back from the eye
    w = smooth(f, f_in, f_hit) * (1 - smooth(f, f_hit + 6, f_out))
    tgt[i] = Pm[i, ih] * (1 - w) + wrist * w
def arm_ik_twist(T, M, hips, side, target, pole_off=None):
    """mocap.arm_ik, but the MakeHuman twist bones (upperarm02 / lowerarm02) follow their segment"""
    P = mocap.target_fk(T, M, hips)
    ia, ie, ih = T.map[side + 'Arm'], T.map[side + 'ForeArm'], T.map[side + 'Hand']
    def chain(i, stop):            # bones from i (excl.) down to stop (excl.)
        out = []; j = stop
        while T.parent[j] != i and T.parent[j] >= 0:
            j = T.parent[j]; out.append(j)
        return out
    up_tw = chain(ia, ie); lo_tw = chain(ie, ih)
    sh, el, wr = P[:, ia], P[:, ie], P[:, ih]
    pole = el + (el - (sh + wr) / 2) * 2.0
    if pole_off is not None: pole = pole + pole_off * 6.0          # swing the elbow out of whatever it is pressed into
    new_el, new_wr = mocap.two_bone_ik(sh, el, wr, target, pole)
    M = M.copy()
    R1 = mocap.swing(el - sh, new_el - sh)
    el1 = sh + np.einsum('fij,fj->fi', R1, el - sh)
    wr1 = el1 + np.einsum('fij,fj->fi', R1, wr - el)
    R2 = mocap.swing(wr1 - el1, new_wr - el1)
    for i in [ia] + up_tw:
        M[:, i] = R1 @ M[:, i]
    for i in [ie] + lo_tw:
        M[:, i] = R2 @ R1 @ M[:, i]
    return M
print('twist bones', flush=True)
M2 = resM.M
for _ in range(3):
    M2 = arm_ik_twist(T_, M2, resM.hips, 'Right', tgt)
P2 = mocap.target_fk(T_, M2, resM.hips)
print('IK wrist err at hit (m):', round(float(np.linalg.norm(P2[f_hit - 1, ih] - tgt[f_hit - 1])), 3), 'shoulder-eye', round(float(np.linalg.norm(Pm[f_hit - 1, ish] - np.array(eye_pts[f_hit]))), 3), flush=True)
def write_mom(M2):
    mom.animation_data.action = None
    actM = mocap.write_action(T_, M2, resM.hips, 1, 'mom_croc')
    mom.animation_data.action = actM
    if 'fist_all' in globals(): fist_all()        # finger grip keys live in the same action
    try:
        upright(mom, bones=("Spine1", "Spine2", "Neck", "Head"))   # not "Spine": the thighs hang off it in this rig
    except Exception as ex:
        print('upright', ex)

    # face acting (30-60 % of the presets)
    def sc_(p, k): return {a: b * k for a, b in X.PRESETS[p].items()}
    # face acting on the story beats (research: change 2-4 frames BEFORE the beat, brows/eyes lead,
    # 4-8 frame transitions, hold with tiny drift, blink on the change, no blinks at peak fear / the stare)
    # YT_RESEARCH.md section A: raw ARKit values, peaks 0.8-1.0, held; every shape keyed at every beat (zeros too)
    def P_(**k): return k
    def LR(n, v): return {n + 'Left': v, n + 'Right': v}
    fear = P_(BrowInnerUp=1.0, JawOpen=0.3, **LR('BrowOuterUp', 0.6), **LR('EyeWide', 1.0), **LR('MouthStretch', 0.9), **LR('MouthFrown', 0.5),
              **LR('MouthLowerDown', 0.5), **LR('NoseSneer', 0.3))
    effort = P_(JawForward=0.25, **LR('BrowDown', 1.0), **LR('EyeSquint', 0.3), **LR('EyeWide', 0.3), **LR('MouthPress', 1.0), **LR('NoseSneer', 0.6))
    worry = P_(BrowInnerUp=1.0, JawOpen=0.2, **LR('EyeWide', 0.85), **LR('MouthFrown', 0.7), **LR('MouthStretch', 0.5))
    determ = P_(**LR('BrowDown', 0.95), **LR('MouthPress', 0.9), **LR('EyeSquint', 0.3), **LR('EyeWide', 0.35), **LR('NoseSneer', 0.3))
    strike = P_(JawForward=0.35, MouthRollLower=0.8, **LR('BrowDown', 1.0), **LR('NoseSneer', 0.9), **LR('EyeWide', 0.7))
    concern = P_(BrowInnerUp=1.0, JawOpen=0.15, **LR('MouthFrown', 0.8), **LR('EyeWide', 0.6))
    relief = P_(BrowInnerUp=0.4, **LR('MouthSmile', 1.0), **LR('CheekSquint', 0.9), **LR('EyeSquint', 0.5))
    smile_end = P_(BrowInnerUp=0.2, **LR('MouthSmile', 1.0), **LR('CheekSquint', 0.9), **LR('EyeSquint', 0.5))
    def mix(a, b, w):
        ks = set(a) | set(b); return {k: a.get(k, 0) * (1 - w) + b.get(k, 0) * w for k in ks}
    def drift(e, k=0.95): return {a_: b_ * k for a_, b_ in e.items()}       # alive inside a hold, not frozen
    TL = [(0.0, fear), (0.5, drift(fear)), (T_BODY - 0.45, effort), (T_MAD - 0.1, drift(effort)),
          (T_MAD + 0.1, mix(effort, worry, 0.6)), (5.2, worry), (T_SHARP - 0.25, determ), (T_KEYS + 0.3, drift(determ)),
          (T_GOUGE - 0.1, strike), (T_PUNCT + 0.25, drift(strike)), (T_REL + 0.1, concern), (T_ONLY, drift(concern)),
          (T_THICK, mix(concern, relief, 0.25)), (T_WELCOME - 0.12, relief), (DUR, smile_end)]
    for t, e in TL:
        RF.key(MOM_BODY, e, max(1, F(t)))
    for t in (T_BODY - 0.5, T_SHARP - 0.3, T_REL + 0.05, T_ONLY + 0.6, T_WELCOME - 0.15, 15.6):   # blinks on the changes
        RF.blink(MOM_BODY, F(t))

write_mom(M2)

# ------------------------------------------------------------------ kid B: out of the mouth, gets up, mom hugs him
kidB, kidB_m = S.load_toddler(height=0.82, at=(0, 0, 0), name='KidB')
sc.frame_set(N); bpy.context.view_layer.update()
Lh = mom.matrix_world @ mom.pose.bones['LeftUpLeg'].head; Rh = mom.matrix_world @ mom.pose.bones['RightUpLeg'].head
fvec = (Lh - Rh).cross(Vector((0, 0, 1))); fvec.z = 0; fvec.normalize()
MOM_END = ((Lh + Rh) / 2).xy
KID_AT = MOM_END + fvec.xy * float(os.environ.get("KIDGAP", "0.78"))   # far enough that her walk-in never goes through him
KID_HEAD = math.degrees(math.atan2(-fvec.x, fvec.y))      # kid faces mom (direction -fvec): heading = atan2(dx, -dy)
print('MOM END', MOM_END, 'facing', fvec, 'KID_AT', KID_AT, flush=True)
seqB = mocap.Sequence(fps=FPS)
seqB.add('get_up_from_floor', start=6.2, end=10.6, speed=1.25)
seqB.add('walk', start=0.6, end=1.5, blend=0.35)                 # two little steps to mom, into the hug
seqB.add('idle_still', start=0.5, end=6.0, blend=0.4)
fB = F(T_REL)
rB = mocap.apply(kidB, seqB, start_frame=fB, at=(KID_AT.x, KID_AT.y), heading=KID_HEAD)
# common sense: he ends up standing a short step in front of her, beside her raised (front) knee - never inside her leg
sc.frame_set(N); bpy.context.view_layer.update()
_hp = ((mom.matrix_world @ mom.pose.bones['Hips'].head)).xy
_lat = Vector((-fvec.y, fvec.x))
_kn = {s_: (mom.matrix_world @ mom.pose.bones[s_ + 'Leg'].head) for s_ in ('Left', 'Right')}
_front = max(_kn.values(), key=lambda k: (k.xy - _hp).dot(fvec.xy))
_sd = -1.0 if (_front.xy - _hp).dot(_lat) > 0 else 1.0
KID_END = _hp + fvec.xy * float(os.environ.get('KIDEND', '0.47')) + _lat * _sd * float(os.environ.get('KIDLAT', '0.0')) - _lat * float(os.environ.get('KIDR', '0.18'))   # a little off her left arm
_iN = min(N - fB, len(rB.hips) - 1)
_d = KID_END - Vector((float(rB.hips[_iN][0]), float(rB.hips[_iN][1])))
rB.hips[:, 0] += _d.x; rB.hips[:, 1] += _d.y
print('KID END', KID_END, 'shift', _d, 'front knee', _front, flush=True)
for o in kidB_m: o.hide_render = False
# getting up from the floor: the raw clip's hand/foot shake a little (jitter scan) - light gaussian smoothing, re-orthonormalised
def _despike(Ma, thr=float(os.environ.get('DESPIKE', '5.0')), span=3):
    """mocap clean-up: a joint that jumps away and back within a few frames (a capture glitch) is replaced by the
    smooth turn between the frames around it. Only spikes change; real motion (steady speed) is kept."""
    from mathutils import Matrix as _Mx
    L_, J_ = Ma.shape[0], Ma.shape[1]; Q = [[_Mx(Ma[i, j].tolist()).to_quaternion() for j in range(J_)] for i in range(L_)]; nfix = 0
    for j in range(J_):
        v = np.array([math.degrees(Q[i][j].rotation_difference(Q[i + 1][j]).angle) for i in range(L_ - 1)])
        for i in range(span, L_ - span - 1):
            loc = np.median(np.r_[v[max(0, i - 8):i - 1], v[i + 2:i + 9]]) + 0.3
            if v[i] > thr and v[i] > 5 * loc:
                a_, b_ = i - span, i + span + 1
                # only a real spike: the pose comes BACK (the ends agree better than the jump)
                if math.degrees(Q[a_][j].rotation_difference(Q[b_][j]).angle) > v[i] * 1.5: continue
                for k in range(a_ + 1, b_):
                    u = (k - a_) / (b_ - a_); u = u * u * (3 - 2 * u)
                    Ma[k, j] = np.array(Q[a_][j].slerp(Q[b_][j], u).to_matrix())
                nfix += 1
    return Ma, nfix
rB.M, _nds = _despike(rB.M.copy()); print('KID despike: joint-spikes replaced', _nds, flush=True)
_Mf = mocap.smooth(rB.M.reshape(len(rB.M), -1), float(os.environ.get('KIDSM', '1.3'))).reshape(rB.M.shape)
_U, _, _Vt = np.linalg.svd(_Mf); rB.M = _U @ _Vt
rB.M = kid_plant(rB.T, rB.M, rB.hips)
def kid_hands_down(T, M, hips):
    """common sense (Zack D stance scan): getting up from all fours, a toddler keeps his hands pressed on the mud
    until his weight is back over his feet - the clip lifts them while he still leans forward (he would tip over)."""
    P = mocap.target_fk(T, M, hips); C = _com(T, P); n = len(M); M = M.copy()
    lo = {s_: P[:, T.map[s_ + 'Hand'], 2] for s_ in ('Left', 'Right')}
    end_ = min(n, int(1.6 * FPS))
    mid = (P[:, T.map['LeftFoot'], :2] + P[:, T.map['RightFoot'], :2]) / 2
    h0s = {s_: int(np.argmin(lo[s_][:end_])) for s_ in lo}          # each palm's firm push on the mud
    h0 = max(h0s.values())
    h1 = next((i for i in range(h0, n) if np.linalg.norm(C[i, :2] - mid[i]) < 0.05), h0)
    print('KID hands: push frames', {k: v + fB for k, v in h0s.items()}, 'balanced at', h1 + fB, flush=True)
    if h1 - h0 < 3: return M
    R_ = 8                                                        # the hands come up over 8 frames once he is balanced
    for s_ in ('Left', 'Right'):
        tg = P[:, T.map[s_ + 'Hand']].copy(); hold = tg[h0].copy(); hold[2] = lo[s_][:end_].min() + 0.004   # palm pressed on the mud
        for i in range(h0 - R_, min(n, h1 + R_)):
            w = smooth(i, h0 - R_, h0) if i < h0 else (1.0 if i < h1 else 1 - smooth(i, h1, h1 + R_))
            tg[i] = tg[i] * (1 - w) + hold * w
        Mn = mocap.arm_ik(T, M, hips, s_, tg, P); a0 = h0 - R_; M[a0:h1 + R_] = Mn[a0:h1 + R_]; P = mocap.target_fk(T, M, hips)
    print('KID hands kept on the mud', h0 + fB, '-', h1 + fB, flush=True)
    return M
rB.M = kid_hands_down(rB.T, rB.M, rB.hips)
if os.environ.get('KIDDBG'):
    _P = mocap.target_fk(rB.T, rB.M, rB.hips)
    for s_ in ('Left', 'Right'):
        an = _P[:, rB.T.map[s_ + 'Foot']]
        print('KIDDBG', s_, [(i + fB, round(float(an[i, 0]), 3), round(float(an[i, 2]), 3)) for i in range(370 - fB, 400 - fB, 2)], flush=True)
    _C = _com(rB.T, _P)
    for i in range(310 - fB, 350 - fB, 3):
        print('KIDDBG com', i + fB, np.round(_C[i, :2], 3).tolist(), 'hands z', [round(float(_P[i, rB.T.map[s_ + 'Hand'], 2]), 3) for s_ in ('Left', 'Right')], 'hips', np.round(rB.hips[i], 2).tolist(), flush=True)
    os._exit(0)
kidB.animation_data.action = mocap.write_action(rB.T, rB.M, rB.hips, fB, 'kidB_pre')   # measured on the pose he really has now
rB.hips = floor_fix(kidB, kidB_m, rB.hips, fB, 'kidB')
kidB.animation_data.action = mocap.write_action(rB.T, rB.M, rB.hips, fB, 'kidB_fix')
try:
    upright(kidB)
except Exception as ex:
    print('upright kid', ex)
for o in [kidB] + kidB_m:
    o.hide_render = True; o.keyframe_insert('hide_render', frame=1)
    o.hide_render = False; o.keyframe_insert('hide_render', frame=fB)

# ------------------------------------------------------------------ keys prop (small prop built in code: ring + 2 keys + fob)
def make_keys():
    col = []
    bpy.ops.mesh.primitive_torus_add(major_radius=0.012, minor_radius=0.0016, location=(0, 0, 0))
    ring = bpy.context.object; col.append(ring)
    metal = S._mat('KeyMetal', (0.72, 0.70, 0.66), 0.25); metal.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 1.0
    brass = S._mat('KeyBrass', (0.75, 0.55, 0.25), 0.3); brass.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 1.0
    plast = S._mat('Fob', (0.03, 0.03, 0.035), 0.5)
    ring.data.materials.append(metal)
    for i, (mat, ang) in enumerate(((metal, 0), (brass, 25))):
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.011, depth=0.0025, location=(0, 0, 0))
        head = bpy.context.object
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
        blade = bpy.context.object; blade.scale = (0.0065, 0.064, 0.0024); blade.location = (0, -0.042, 0)
        bev = blade.modifiers.new('b', 'BEVEL'); bev.width = 0.0008; bev.segments = 2
        bpy.ops.object.transform_apply(location=True, scale=True)
        # teeth notches: taper the tip
        for v in blade.data.vertices:
            if v.co.y < -0.068: v.co.x *= 0.4
        head.data.materials.append(mat); blade.data.materials.append(mat)
        for o in (head, blade):
            o.location.y -= 0.022; o.rotation_euler.z = math.radians(ang)
        col += [head, blade]
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.03, 0))
    fob = bpy.context.object; fob.scale = (0.016, 0.03, 0.008)
    fb = fob.modifiers.new('b', 'BEVEL'); fb.width = 0.005; fb.segments = 4
    fob.data.materials.append(plast); col.append(fob)
    for o in col: o.select_set(True)
    bpy.context.view_layer.objects.active = ring
    bpy.ops.object.join()
    k = bpy.context.object; k.name = 'CarKeys'
    bpy.ops.object.modifier_apply(modifier='b') if 'b' in k.modifiers else None
    return k
keys = S.load_carkeys(ring_d=0.028)
keys.data.transform(Matrix.Translation((0, 0.03, 0)))   # origin = middle of the fob (held in the fist), blade tip along -Y
ch = keys.constraints.new('CHILD_OF'); ch.target = mom; ch.subtarget = 'RightHand'
ch.inverse_matrix = Matrix()
F_KEYS = F(5.9)
keys.hide_render = True; keys.keyframe_insert('hide_render', frame=1)
keys.hide_render = False; keys.keyframe_insert('hide_render', frame=F_KEYS)
F_KDROP = int(marks[5][0]) + int(1.1 * FPS) - int(os.environ.get('KDROPB', '4'))          # she lets the keys drop as she goes down on her knee (frees her hands for the kid)
keys_held = lambda f: F_KEYS <= f < F_KDROP
_KV = np.array([tuple(v.co) for v in keys.data.vertices])
KEY_TIP_L = Vector(_KV[np.argmin(_KV[:, 1])])            # tip of the main key (furthest along local -Y)
CURL = {**KG.curl_axes(mom, 'Left'), **KG.curl_axes(mom, 'Right')}
def put_fist(f, w, side="Right", weights=None):
    for Fg in KG.FINGERS:
        tab = KG.THUMB if Fg == 'Thumb' else KG.FIST
        ww = w * (weights.get(Fg, 1.0) if weights else 1.0)
        for k, ang in tab.items():
            pb = mom.pose.bones.get(f"{side}Hand{Fg}{k}")
            if pb is None: continue
            pb.rotation_mode = 'QUATERNION'
            pb.rotation_quaternion = Quaternion(CURL[pb.name], math.radians(ang * ww))
            pb.keyframe_insert('rotation_quaternion', frame=f, group='grip')
def fist_all():
    f_on, f_off = F_KEYS - 5, F_KDROP - 1          # the hand snaps open as the keys go (they fall out of the opening fingers)
    for f in range(f_on - 6, f_off + 5):
        w = smooth(f, f_on - 6, f_on) * (1 - smooth(f, f_off, f_off + 3))
        put_fist(f, w, 'Right', globals().get('GRIP_W'))
    # both fists while she pounds the croc (hammer fists), open again before reaching for the keys
    p_on, p_off = int(marks[1][0]) + 4, F(5.1)          # fists from the first blow (dig item starts at marks[1][0])
    for side in ("Left", "Right"):
        for f in range(p_on - 6, p_off + 7):
            w = smooth(f, p_on - 6, p_on) * (1 - smooth(f, p_off, p_off + 6))
            put_fist(f, w, side)
    for (side, f), ww in sorted(globals().get('HOLD_W', {}).items(), key=lambda x: x[0][1]):
        put_fist(f, 1.0, side, ww)      # the hug: fingers closed on the kid's arms
        lift = globals().get('THUMB_LIFT', {}).get((side, f))
        pb1 = mom.pose.bones.get(f"{side}HandThumb1")
        if pb1 is not None:
            if lift: pb1.rotation_quaternion = Quaternion(lift[0], math.radians(lift[1])) @ pb1.rotation_quaternion
            pb1.keyframe_insert('rotation_quaternion', frame=f, group='grip')
# ---- grip: ice-pick hold, fitted on the hand (keygrip.py): keys against the palm, each finger closed until it touches (0-3 mm, no overlap)
_act = mom.animation_data.action; mom.animation_data.action = None
for pb in mom.pose.bones: pb.matrix_basis.identity()
bpy.context.view_layer.update()
GRIP_BASIS, GRIP_W, GRIP_REP, GRIP_OV = KG.fit_grip(mom, MOM_BODY, keys, 'Right')
keys.matrix_basis = GRIP_BASIS
mom.animation_data.action = _act
fist_all()
# ---- stab: aim the HAND (wrist + fingers, key fixed in the fist) so the blade points at the eye, IK the arm so the tip lands in it
def _desc(i):
    out = [i]
    for j in T_.order:
        k = j
        while k >= 0 and k != i: k = T_.parent[k]
        if k == i and j != i: out.append(j)
    return out
HAND_TREE = _desc(ih)
def stab_pass(M, tgt):
    P = mocap.target_fk(T_, M, resM.hips)
    for f in range(f_in, f_out + 1):
        i = f - 1
        w = smooth(f, f_in, f_hit) * (1 - smooth(f, f_hit + 6, f_out))
        if w <= 0: continue
        Hm = M[i, ih] @ T_.R[ih].T                          # world delta of the hand
        R_hand_world = Hm @ T_.R[ih]                         # world rotation of the hand bone (no scale)
        kb = np.array(keys.matrix_basis.to_3x3())
        bd = R_hand_world @ kb @ np.array([0, -1.0, 0])     # blade direction in the world
        want = np.array(eye_pts[f]) - P[i, ish]; want /= np.linalg.norm(want)      # thrust along the arm: shoulder -> eye
        Rf = mocap.swing(bd[None], want[None])[0]
        Rw = np.array(Quaternion().slerp(Matrix(Rf.tolist()).to_quaternion(), w).to_matrix())
        for j in HAND_TREE: M[i, j] = Rw @ M[i, j]
        # wrist target: tip on the eye
        R_hand_world = Rw @ R_hand_world
        tipo = R_hand_world @ (np.array(keys.matrix_basis @ KEY_TIP_L)) * 1.0
        wr = np.array(eye_pts[f]) - tipo
        tgt[i] = tgt[i] * (1 - w) + wr * w
    return M, tgt
# she bends forward from the hips towards the eye (the eye is lower and further than her arm reaches standing)
def _upper():
    isp = T_.map['Spine1']; legs = set()          # bend from the lower back (the thighs hang off 'Spine' in this rig: feet stay put)
    for nm in ('LeftUpLeg', 'RightUpLeg'):
        r = T_.map[nm]
        for i in T_.order:
            j = i
            while j >= 0 and j != r: j = T_.parent[j]
            if j == r: legs.add(i)
    out = []
    for i in T_.order:
        j = i
        while j >= 0 and j != isp: j = T_.parent[j]
        if j == isp and i not in legs: out.append(i)
    return out
UPPER = _upper()
TIP_LEN = (keys.matrix_basis @ KEY_TIP_L).length
ARM_LEN = float(np.linalg.norm(Pm[0, T_.map['RightForeArm']] - Pm[0, ish]) + np.linalg.norm(Pm[0, ih] - Pm[0, T_.map['RightForeArm']]))
def bend(M, f, ang):
    i = f - 1; hp = mocap.target_fk(T_, M[i:i + 1], resM.hips[i:i + 1])[0, T_.map['Hips']]
    dh = np.array(eye_pts[f]) - hp; dh[2] = 0; dh /= np.linalg.norm(dh)
    ax = np.cross([0, 0, 1.0], dh); ax /= np.linalg.norm(ax)
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    Rb = np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K
    for j in UPPER: M[i, j] = Rb @ M[i, j]
def reach_ok(M, f):
    i = f - 1; P = mocap.target_fk(T_, M[i:i + 1], resM.hips[i:i + 1])[0]
    e = np.array(eye_pts[f]); sh = P[ish]; d = e - sh; L = np.linalg.norm(d)
    return L - TIP_LEN <= 0.93 * ARM_LEN, L
KB = np.array(keys.matrix_basis.to_3x3()); TIPO = np.array(keys.matrix_basis @ KEY_TIP_L)
def solve(base_M, tgt0, ang, eye_off):
    """bend -> aim the hand -> arm IK; returns M and the numeric tip gap at the hit"""
    global eye_pts
    keep = eye_pts
    eye_pts = {f: Vector(np.array(keep[f]) + eye_off * (smooth(f, f_in, f_hit) * (1 - smooth(f, f_hit + 6, f_out)))) for f in keep}
    M = base_M.copy(); tg = tgt0.copy()
    for f in range(f_in, f_out + 1):
        w = smooth(f, f_in, f_hit) * (1 - smooth(f, f_hit + 6, f_out))
        if w > 0: bend(M, f, ang * w)
    for it in range(4):
        M, tg = stab_pass(M, tg)
        for _ in range(3):
            M = arm_ik_twist(T_, M, resM.hips, 'Right', tg)
    P = mocap.target_fk(T_, M, resM.hips); i = f_hit - 1
    tip = P[i, ih] + M[i, ih] @ TIPO
    gap = float(np.linalg.norm(tip - np.array(eye_pts[f_hit])))
    if os.environ.get('STABDBG'):
        e = np.array(eye_pts[f_hit])
        print('STABDBG ang', round(math.degrees(ang)), 'hips', P[i, T_.map['Hips']].round(2), 'shoulder', P[i, ish].round(2), 'eye', e.round(2),
              'sh-eye', round(float(np.linalg.norm(e - P[i, ish])), 3), 'wrist tgt err', round(float(np.linalg.norm(P[i, ih] - tg[i])), 3),
              'sh-wtgt', round(float(np.linalg.norm(tg[i] - P[i, ish])), 3), 'tip off', (M[i, ih] @ TIPO).round(3), 'gap', round(gap, 3), flush=True)
    eye_pts = keep
    return M, gap
tgt0 = tgt.copy(); BEND = math.radians(56); eye_off = np.zeros(3)
for deg in range(0, 57, 4):
    _, g = solve(resM.M, tgt0, math.radians(deg), eye_off)
    if g < 0.012: BEND = math.radians(deg); break
print('STAB bend deg', round(math.degrees(BEND)), 'numeric gap', round(g, 3), flush=True)
def key_tip_world(f):
    sc.frame_set(f); bpy.context.view_layer.update()
    return keys.matrix_world @ KEY_TIP_L
eye = eye_world(F(T_PUNCT))
for it in range(7):                                     # the posture clean-up in write_mom moves the shoulder a little: correct in the scene
    M2, g = solve(resM.M, tgt0, BEND, eye_off)
    write_mom(M2)
    r = np.array(eye - key_tip_world(F(T_PUNCT)))
    print('STAB pass', it, 'scene tip-eye gap (m)', round(float(np.linalg.norm(r)), 3), flush=True)
    if np.linalg.norm(r) < 0.012: break
    eye_off = eye_off + r
# ---- nothing goes through anything (arms): hands, forearms and the held keys vs her own body, her other hand, the croc, the kid.
# Each frame: find arm points INSIDE an obstacle (nearest surface normal test), push that wrist out by the depth (+2 mm, so it
# RESTS on the surface), smooth the pushes over neighbouring frames (no pops), arm IK, repeat.
from mathutils.bvhtree import BVHTree as _BVH
_vgm = {g.index: g.name for g in MOM_BODY.vertex_groups}
_dom = {v.index: _vgm.get(max(v.groups, key=lambda x: x.weight).group, '') for v in MOM_BODY.data.vertices if v.groups}
ARMV = {s_: [i for i, n in _dom.items() if n.startswith(s_ + 'Hand') or n.startswith(s_ + 'ForeArm')] for s_ in ('Left', 'Right')}
ARMSET = {s_: set(v) | {i for i, n in _dom.items() if n.startswith(s_ + 'Arm')} for s_, v in ARMV.items()}   # upper arm too: the elbow crease is not a collision
il_ = T_.map['LeftHand']
def _tree_from(ob, dg, skip=None):
    e = ob.evaluated_get(dg); m = e.to_mesh(); mw = ob.matrix_world
    V = [mw @ v.co for v in m.vertices]; PL = [list(pl.vertices) for pl in m.polygons]; e.to_mesh_clear()
    if skip is not None: PL = [pl for pl in PL if not any(i in skip for i in pl)]
    return (_BVH.FromPolygons(V, PL) if PL else None), V
def _depths(points, T, dmax=0.05):
    worst = 0.0; nsum = Vector()
    if T is None: return 0.0, nsum
    for p_ in points:
        loc, nrm, _, d = T.find_nearest(p_, 0.2)
        if loc is None: continue
        if (p_ - loc).dot(nrm) < 0 and 0.002 < d < dmax:    # deeper than 5 cm = the nearest face is an inner shell (eyes, hair): not a real hit
            if d > worst: worst = d
            nsum += nrm * d
    return worst, nsum
EPOLE = {}
UPV = {s_: [i for i, n in _dom.items() if n.startswith(s_ + 'Arm')] for s_ in ('Left', 'Right')}
ELBV = {s_: [i for i, n in _dom.items() if n.startswith(s_ + 'ForeArm')] for s_ in ('Left', 'Right')}
def clearance(M2, passes=5):
    Pk = mocap.target_fk(T_, M2, resM.hips)
    EPOLE.update({'Right': np.zeros((len(Pk), 3)), 'Left': np.zeros((len(Pk), 3))})
    tg = {'Right': Pk[:, ih].copy(), 'Left': Pk[:, il_].copy()}
    stab = set(range(f_in - 2, f_out + 3))
    for it in range(passes):
        L_ = len(tg['Right']); push = {'Right': np.zeros((L_, 3)), 'Left': np.zeros((L_, 3))}; nbad = 0; worst_all = 0.0
        epush = {'Right': np.zeros((L_, 3)), 'Left': np.zeros((L_, 3))}
        for f in range(1, N + 1):
            sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
            keys_on = keys_held(f)
            Tc_, _ = _tree_from(croc_m[0], dg) if not croc_m[0].hide_render else (None, None)
            Tkb_, _ = _tree_from(kidB_m[0], dg) if not kidB_m[0].hide_render else (None, None)
            Tkeys_, KW = _tree_from(keys, dg) if keys_on else (None, [])
            e = MOM_BODY.evaluated_get(dg); m = e.to_mesh(); mw = MOM_BODY.matrix_world
            V = [mw @ v.co for v in m.vertices]; PL = [list(pl.vertices) for pl in m.polygons]; e.to_mesh_clear()
            for side in ('Right', 'Left'):
                other = [pl for pl in PL if not any(i in ARMSET[side] for i in pl)]
                Tb_ = _BVH.FromPolygons(V, other)
                el_ = mom.matrix_world @ mom.pose.bones[side + 'ForeArm'].head; wr_ = mom.matrix_world @ mom.pose.bones[side + 'Hand'].head
                lim_ = 0.45 * (wr_ - el_).length
                pts = [V[i] for i in ARMV[side][::2] if (V[i] - el_).length > lim_]   # skip the elbow end of the forearm
                if side == 'Right' and keys_on: pts += KW[::4]
                ept = [V[i] for i in ELBV[side][::2]]
                we, ne = _depths(ept, Tb_)                                   # elbow end of the arm pressed into her side
                wu, nu = _depths([V[i] for i in UPV[side][::3]], Tkb_, 0.12)  # upper arm vs the kid walking in (his head is round: deeper is real)
                if wu > we: we, ne = wu, nu
                if wu > 0 and nu.length > 0:
                    push[side][f - 1] = np.array(nu.normalized() * min(wu + 0.005, 0.10))
                if we > 0 and ne.length > 0:
                    epush[side][f - 1] = np.array(ne.normalized() * min(we + 0.003, 0.06)); nbad += 1; worst_all = max(worst_all, we)
                w0, n0 = _depths(pts, Tb_, 0.09)                             # her own body (incl. the other hand; a hand sunk in a thigh can be deep)
                w1, n1 = _depths(pts, Tc_, 0.18) if f not in stab else (0.0, Vector())   # fists on its back: stop AT the scales (deep hits are real here)   # the croc (the stab itself is the one allowed contact)
                w2, n2 = _depths(pts, Tkb_)                                  # the kid
                w3, n3 = (_depths(pts, Tkeys_) if side == 'Left' else (0.0, Vector()))   # left hand vs the keys
                w = max(w0, w1, w2, w3); n_ = n0 + n1 + n2 + n3
                if w > 0 and n_.length > 0:
                    push[side][f - 1] = np.array(n_.normalized() * min(w + 0.002, 0.08)); nbad += 1; worst_all = max(worst_all, w)
        print('CLEARANCE pass', it, 'arm-frames inside something', nbad, 'worst cm', round(worst_all * 100, 1), flush=True)
        _top = sorted(((float(np.linalg.norm(push[s_][f_])), s_, f_ + 1) for s_ in push for f_ in range(min(N, L_))), reverse=True)[:6]
        print('   worst', [(s_[0], f_, round(v * 100, 1)) for v, s_, f_ in _top], flush=True)
        if nbad == 0: break
        ker = np.array([0.35, 0.7, 1.0, 0.7, 0.35])
        for side in ('Right', 'Left'):
            P_ = push[side]; sm = np.zeros_like(P_)
            for i in range(N):
                for k, wk in zip(range(-2, 3), ker):
                    j = i + k
                    if 0 <= j < N and j < L_ and np.linalg.norm(P_[j]) * wk > np.linalg.norm(sm[i]):
                        sm[i] = P_[j] * wk if k else P_[j]
            tg[side] += sm
            E_ = epush[side]; se = np.zeros_like(E_)
            for i in range(min(N, L_)):
                for k, wk in zip(range(-3, 4), (0.3, 0.55, 0.8, 1.0, 0.8, 0.55, 0.3)):
                    j = i + k
                    if 0 <= j < min(N, L_) and np.linalg.norm(E_[j]) * wk > np.linalg.norm(se[i]): se[i] = E_[j] * wk
            EPOLE[side] += se
        for _ in range(3):
            M2 = arm_ik_twist(T_, M2, resM.hips, 'Right', tg['Right'], EPOLE['Right'])
            M2 = arm_ik_twist(T_, M2, resM.hips, 'Left', tg['Left'], EPOLE['Left'])
        write_mom(M2)
    return M2
# ---- no one-frame pops in her hands (jitter scan): a wrist that jumps for a frame and back is put on the line through
#      its neighbours (never the fist blows on the croc or the stab, which are real impacts; never the hug, locked on him)
_IMP = set(range(100, 161)) | set(range(265, 281)) | set(range(int(marks[5][0]), N + 2))
for _it in range(1):
    _Pd = mocap.target_fk(T_, M2, resM.hips); _fixed = []
    for sd in ('Left', 'Right'):
        W = _Pd[:, T_.map[sd + 'Hand']]; a = np.linalg.norm(W[2:] - 2 * W[1:-1] + W[:-2], axis=1); tg = W.copy(); msk = np.zeros(len(W), bool)
        for i, v in enumerate(a):
            f = i + 2
            if f in _IMP or v < 0.012 or v < 4 * np.median(a[max(0, i - 6):i + 7]): continue
            i0, i1 = max(0, i - 2), min(len(W) - 1, i + 4)
            for j in range(i0 + 1, i1):
                u = (j - i0) / (i1 - i0); tg[j] = W[i0] * (1 - u) + W[i1] * u; msk[j] = True
            _fixed.append((sd[0], f))
        if msk.any():
            Mn = arm_ik_twist(T_, M2, resM.hips, sd, tg, None); M2[msk] = Mn[msk]
    print('HAND despike pass', _it, _fixed, flush=True)
    if not _fixed: break
M2 = clearance(M2, passes=int(os.environ.get('CLRPASS', '9')))
P2 = mocap.target_fk(T_, M2, resM.hips); fh = F(T_PUNCT) - 1
print('STAB reach: wrist target vs got (m)', round(float(np.linalg.norm(P2[fh, ih] - tgt[fh])), 3), 'shoulder->target', round(float(np.linalg.norm(tgt[fh] - P2[fh, ish])), 3),
      'arm len', round(float(np.linalg.norm(P2[fh, T_.map['RightForeArm']] - P2[fh, ish]) + np.linalg.norm(P2[fh, ih] - P2[fh, T_.map['RightForeArm']])), 3), flush=True)
print('KEY tip-eye gap at the hit (m):', round((key_tip_world(F(T_PUNCT)) - eye).length, 3), flush=True)
# ------------------------------------------------------------------ the hug: her hands LOCK on the kid's upper arms (research F)
# Contact point picked once on the contact frame, stored in the kid's arm-bone space, re-read every frame = no sliding.
# Hand turned so the palm faces the arm and the fingers wrap round to his back; she leans in (lower back) to reach;
# each finger closes until it touches his arm (no overlap), then ~5 deg more once she holds him (squeeze).
HOLD_R0 = F(T_WELCOME - 0.4); HOLD_C = F(T_WELCOME + 0.1); HOLD_SQ = HOLD_C + 5
HOLD_W = {}; THUMB_LIFT = {}
def _kb(b, f=None):
    return kidB.matrix_world @ kidB.pose.bones[b].matrix
_act = mom.animation_data.action; mom.animation_data.action = None
for pb in mom.pose.bones: pb.matrix_basis.identity()
bpy.context.view_layer.update()
HLOC = {}
_Vr, _Pr = KG._mesh_world(MOM_BODY)
for side in ('Left', 'Right'):
    fw, palm, t, m1, h = KG.hand_frame(mom, side)
    Rb = (mom.matrix_world @ mom.pose.bones[side + 'Hand'].matrix).to_3x3().normalized()
    hv = [i for i, n in _dom.items() if n.startswith(side + 'Hand') and not any(n.startswith(side + 'Hand' + g) for g in KG.FINGERS)]
    c = h + (m1 - h) * 0.55
    pv = max(hv, key=lambda i: (_Vr[i] - c).dot(palm) - 2.0 * ((_Vr[i] - c) - palm * (_Vr[i] - c).dot(palm)).length)
    Pp = c + palm * (_Vr[pv] - c).dot(palm)                     # palm skin centre
    L = Matrix((fw, palm, t)).transposed()                       # columns fw, palm, t (world, rest)
    HLOC[side] = (np.array(Rb.inverted() @ L), np.array(Rb.inverted() @ (Pp - h)))
mom.animation_data.action = _act
bpy.context.view_layer.update()
# grip spots on the kid, chosen on the contact frame: outer side of each upper arm, 45 % down from the shoulder
sc.frame_set(HOLD_C); bpy.context.view_layer.update()
dgk = bpy.context.evaluated_depsgraph_get(); TK, _ = _tree_from(kidB_m[0], dgk)
kc = kidB.matrix_world @ kidB.pose.bones['Spine01'].head
GRIPLOCK = {}
for side, ks in (('Left', 'Right'), ('Right', 'Left')):
    a0 = kidB.matrix_world @ kidB.pose.bones[ks + 'Arm'].head; a1 = kidB.matrix_world @ kidB.pose.bones[ks + 'ForeArm'].head
    A = a0 + (a1 - a0) * float(os.environ.get('GRIPF', '0.45')); ax_ = (a1 - a0).normalized()   # lower on the arm: her forearms stay under his big head
    out = A - kc; out = out - ax_ * out.dot(ax_); out.z = 0; out.normalize()
    hit = TK.ray_cast(A + out * 0.25, -out, 0.3)
    Sp, nS = (hit[0], hit[1]) if hit[0] is not None else (A + out * 0.03, out)
    Mb = _kb(ks + 'Arm').inverted()
    GRIPLOCK[side] = (ks + 'Arm', Mb @ Sp, (Mb.to_3x3() @ nS).normalized(), (Mb.to_3x3() @ ax_).normalized())
    print('HOLD spot', side, 'on kid', ks, 'Sp', tuple(round(v, 3) for v in Sp), flush=True)
def _seg_dist(p, a0, a1):
    d = a1 - a0; t = max(0.0, min(1.0, (p - a0).dot(d) / max(d.length_squared, 1e-9)))
    return (p - (a0 + d * t)).length
HOLD_R = {}
for side, ks in (('Left', 'Right'), ('Right', 'Left')):
    sc.frame_set(HOLD_C)
    a0 = kidB.matrix_world @ kidB.pose.bones[ks + 'Arm'].head; a1 = kidB.matrix_world @ kidB.pose.bones[ks + 'ForeArm'].head
    HOLD_R[side] = _seg_dist(_kb(GRIPLOCK[side][0]) @ GRIPLOCK[side][1], a0, a1)
print('HOLD arm radius (outer sleeve) cm', {k: round(v * 100, 2) for k, v in HOLD_R.items()}, flush=True)
def arm_cap(side, f=None):
    ks = 'Right' if side == 'Left' else 'Left'
    if f is not None: sc.frame_set(f)
    return (kidB.matrix_world @ kidB.pose.bones[ks + 'Arm'].head, kidB.matrix_world @ kidB.pose.bones[ks + 'ForeArm'].head, HOLD_R[side])
def cap_d(p, cap): return _seg_dist(p, cap[0], cap[1]) - cap[2]
def lock_target(side, f):
    bn, Sl, nl, al = GRIPLOCK[side]
    sc.frame_set(f); Mb = _kb(bn)
    return Mb @ Sl, (Mb.to_3x3() @ nl).normalized(), (Mb.to_3x3() @ al).normalized()
LOCK = {s_: {f: lock_target(s_, f) for f in range(HOLD_R0, N + 1)} for s_ in ('Left', 'Right')}
kfw = (kc - (mom.matrix_world @ mom.pose.bones['Hips'].head)); kfw.z = 0; kfw.normalize()   # mom -> kid
def hands_on_thighs(M2, LIFT=None, EOUT=None):
    """kneeling: her hands rest ON her thighs (palms on top, a few cm above the knee) until she reaches for him -
    hanging arms would sink into the thighs of a kneeling body."""
    P = mocap.target_fk(T_, M2, resM.hips)
    a = int(marks[5][0]) + int(1.1 * FPS) - 4; b = F(T_WELCOME - 0.4) + 2
    for side in ('Left', 'Right'):
        iu, il, ihs = T_.map[side + 'UpLeg'], T_.map[side + 'Leg'], T_.map[side + 'Hand']
        tg = P[:, ihs].copy()
        for f in range(max(1, a - 10), min(N, b + 8) + 1):
            i = f - 1
            w = smooth(f, a - 10, a) * (1 - smooth(f, b - 2, b + 8))
            if w <= 0: continue
            th = P[i, il] - P[i, iu]; thn = th / np.linalg.norm(th)
            up_ = np.array([0, 0, 1.0]) - thn * thn[2]; up_ /= np.linalg.norm(up_)        # 'up' off the top of the thigh
            lift_ = 0.128 + (LIFT[side][i] if LIFT else 0.0)
            spot = P[i, iu] + th * 0.55 + up_ * lift_                                      # wrist above the top of the thigh (+ measured lift)
            # the kneeling (back) leg's thigh points down: a hand there would end up behind her hip. Real people put that
            # hand on the raised front knee too - so blend over to the other thigh, just above its knee, side by side
            ot = 'Right' if side == 'Left' else 'Left'
            th_o = P[i, T_.map[ot + 'Leg']] - P[i, T_.map[ot + 'UpLeg']]; thn_o = th_o / np.linalg.norm(th_o)
            sb = smooth(-thn[2], 0.5, 0.8) * (1 - smooth(-thn_o[2], 0.5, 0.8))
            if sb > 0:
                # that arm simply hangs relaxed beside her hip, the hand just outside the upright thigh (palm towards it)
                lat_h = P[i, iu] - P[i, T_.map[ot + 'UpLeg']]; lat_h[2] = 0; lat_h /= max(np.linalg.norm(lat_h), 1e-6)
                spot_h = P[i, iu] + th * 0.30 + lat_h * (0.135 + (LIFT[side][i] if LIFT else 0.0))
                spot = spot * (1 - sb) + spot_h * sb
                fwd_h = thn * (1 - sb) + np.array([0, 0, -1.0]) * sb; fwd_h /= np.linalg.norm(fwd_h)
                thn = fwd_h; up_ = up_ * (1 - sb) + lat_h * sb; up_ -= thn * up_.dot(thn); up_ /= np.linalg.norm(up_)
            tg[i] = tg[i] * (1 - w) + spot * w
            # hand flat ON the thigh: fingers along the thigh towards the knee, palm down onto it
            Ll, Pl = HLOC[side]; pal = -up_; tt = np.cross(thn, pal); Lw_ = np.column_stack([thn, pal, tt])
            if np.linalg.det(Lw_) * np.linalg.det(Ll) < 0: Lw_[:, 2] *= -1
            Rh = Lw_ @ np.linalg.inv(Ll); U, _, Vt = np.linalg.svd(Rh); Rh = U @ Vt
            Rw = Rh @ M2[i, ihs].T
            Rw = np.array(Quaternion().slerp(Matrix(Rw.tolist()).to_quaternion(), w).to_matrix())
            for j in _desc(ihs): M2[i, j] = Rw @ M2[i, j]
            tg[i] = tg[i] - (M2[i, ihs] @ Pl - (M2[i, ihs] @ Pl).dot(up_) * up_) * w * 0.0
        po = None
        if EOUT is not None:
            sgn = 1.0 if side == 'Right' else -1.0
            lat_ = P[:, T_.map['RightUpLeg']] - P[:, T_.map['LeftUpLeg']]; lat_[:, 2] = 0
            lat_ /= np.maximum(np.linalg.norm(lat_, axis=1, keepdims=True), 1e-6)
            po = lat_ * sgn * EOUT[side][:len(P), None] if len(EOUT[side]) >= len(P) else lat_ * sgn * np.pad(EOUT[side], (0, len(P) - len(EOUT[side])))[:, None]
        M2 = arm_ik_twist(T_, M2, resM.hips, side, tg, po)
    print('HANDS on thighs while kneeling, frames', a, b, flush=True)
    return M2
def _hand_in_thigh(fa, fb):
    """measured in the scene: how deep each hand sinks into its own thigh (ray parity = really inside)"""
    out = {'Left': np.zeros(N), 'Right': np.zeros(N)}; outf = {'Left': np.zeros(N), 'Right': np.zeros(N)}
    def _hits(T, p, d):
        n = 0; q = p.copy()
        for _ in range(12):
            h = T.ray_cast(q, d, 1.0)
            if h[0] is None: break
            n += 1; q = h[0] + d * 1e-4
        return n
    for f in range(fa, fb + 1):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        e = MOM_BODY.evaluated_get(dg); m = e.to_mesh(); mw = MOM_BODY.matrix_world
        V = [mw @ v.co for v in m.vertices]; PL = [list(pl.vertices) for pl in m.polygons]; e.to_mesh_clear()
        for side in ('Left', 'Right'):
            a_ = mom.matrix_world @ mom.pose.bones[side + 'UpLeg'].head; b_ = mom.matrix_world @ mom.pose.bones[side + 'Leg'].head
            ax_ = (b_ - a_).normalized(); upd = (Vector((0, 0, 1)) - ax_ * ax_.z).normalized(); lat = ax_.cross(upd)
            st = THIGHV['Left'] | THIGHV['Right']; T = _BVH.FromPolygons(V, [pl for pl in PL if all(i in st for i in pl)])   # a hand may rest on the other (front) knee
            w = 0.0; wf = 0.0
            for i in HANDV[side]:
                p_ = V[i]
                if _hits(T, p_, upd) % 2 and _hits(T, p_, lat) % 2 and _hits(T, p_, -lat) % 2:
                    if i in FOREARMSET[side]: wf = max(wf, T.find_nearest(p_)[3])
                    else: w = max(w, T.find_nearest(p_)[3])
            if w == 0.0:                                              # skin crossing the thigh's skin (shallow, not inside): lift too
                hp_ = [pl for pl in PL if all(i in HSET[side] for i in pl)]
                if hp_ and T.overlap(_BVH.FromPolygons(V, hp_)): w = 0.002
            out[side][f - 1] = w; outf[side][f - 1] = wf
    return out, outf
THIGHV = {s_: set(i for i, n in _dom.items() if n.startswith(s_ + 'UpLeg')) for s_ in ('Left', 'Right')}
HANDV = {s_: [i for i, n in _dom.items() if n.startswith(s_ + 'Hand') or n.startswith(s_ + 'ForeArm')] for s_ in ('Left', 'Right')}   # forearm too: it rests across the thigh as she goes down
FOREARMSET = {s_: set(i for i, n in _dom.items() if n.startswith(s_ + 'ForeArm')) for s_ in ('Left', 'Right')}
HSET = {s_: set(i for i, n in _dom.items() if n.startswith(s_ + 'Hand')) for s_ in ('Left', 'Right')}
_M2base = M2.copy(); LIFT = {'Left': np.zeros(N), 'Right': np.zeros(N)}; EOUT = {'Left': np.zeros(N), 'Right': np.zeros(N)}
_fa = int(marks[5][0]) + int(1.1 * FPS) - 14; _fb = F(T_WELCOME - 0.4) + 5    # after this the hands reach for him (hold_pass arcs them over the thighs)
for _it in range(16):
    M2 = hands_on_thighs(_M2base.copy(), LIFT, EOUT); write_mom(M2)
    D_, DF_ = _hand_in_thigh(_fa, _fb)
    print('HANDS-in-thigh pass', _it, 'worst mm hand L/R', round(D_['Left'].max() * 1000), round(D_['Right'].max() * 1000),
          'forearm L/R', round(DF_['Left'].max() * 1000), round(DF_['Right'].max() * 1000), flush=True)
    print('   worst frames L hand', [int(i) + 1 for i in np.argsort(-D_['Left'])[:6] if D_['Left'][i] > 0], flush=True)
    if max(D_['Left'].max(), D_['Right'].max(), DF_['Left'].max(), DF_['Right'].max()) < 0.002: break
    for s_ in EOUT:                                                   # forearm across the thigh: elbow a little out to her side
        add = np.where(DF_[s_] > 0, DF_[s_] + 0.004, 0.0); sm = add.copy()
        for k in (1, 2, 3, 4):
            sm = np.maximum(sm, np.roll(add, k) * (1 - k / 5)); sm = np.maximum(sm, np.roll(add, -k) * (1 - k / 5))
        EOUT[s_] += sm
    for s_ in LIFT:
        add = np.where(D_[s_] > 0, D_[s_] + 0.006, 0.0); sm = add.copy()
        for k in (1, 2, 3):                                           # spread a little over the neighbouring frames (no pops)
            sm = np.maximum(sm, np.roll(add, k) * (1 - k / 4)); sm = np.maximum(sm, np.roll(add, -k) * (1 - k / 4))
        LIFT[s_] += sm
# ---- head clearance while she pounds it: she keeps her head UP (looking at the croc), never her face on its head/jaw.
#      Measured: head/neck/chest skin vs the croc; the upper body straightens from the lower back just enough (+6 cm),
#      fists held where the clip puts them (arm IK), so the pounding still lands.
HEADV = [i for i, n in _dom.items() if n.startswith('Head') or n.startswith('Neck') or n.startswith('Spine2') or 'Eye' in n or 'Jaw' in n or 'Lip' in n or 'Brow' in n or 'Cheek' in n][::3]
def _head_gap(frames):
    out = {}
    for f in frames:
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        if croc_m[0].hide_render: continue
        Tc_ = _tree_from(croc_m[0], dg)[0]
        e = MOM_BODY.evaluated_get(dg); m = e.to_mesh(); mw = MOM_BODY.matrix_world
        best = (1.0, None, None)
        for i in HEADV:
            p_ = mw @ m.vertices[i].co; loc, nrm, _, d = Tc_.find_nearest(p_, 0.3)
            if loc is None: continue
            sd = -d if ((p_ - loc).dot(nrm) < 0 and d < 0.10) else d
            if sd < best[0]: best = (sd, p_.copy(), nrm.copy())
        e.to_mesh_clear()
        if best[1] is not None and best[0] < 0.06: out[f] = best
    return out
HC_FR = list(range(max(1, int(marks[1][0])), F(T_SHARP) + 1))
_P0hc = mocap.target_fk(T_, M2, resM.hips); _M2hc = M2.copy(); HCANG = np.zeros(len(M2)); HCAX = np.zeros((len(M2), 3))
for _it in range(4):
    G_ = _head_gap(HC_FR)
    print('HEAD-CLEAR pass', _it, 'frames', len(G_), 'worst cm', round(min([g[0] for g in G_.values()] + [1.0]) * 100, 1), sorted(G_)[:30], flush=True)
    if not G_: break
    add = np.zeros(len(M2))
    for f, (sd, p_, nrm) in G_.items():
        root = _P0hc[f - 1, T_.map['Spine1']]
        r = np.array(p_) - root; rl = max(np.linalg.norm(r), 0.2)
        ax = np.cross(r, np.array(nrm)); 
        if np.linalg.norm(ax) < 1e-6: continue
        ax /= np.linalg.norm(ax)
        HCAX[f - 1] = ax if np.linalg.norm(HCAX[f - 1]) == 0 else HCAX[f - 1]
        add[f - 1] = (0.06 - sd) / rl
    sm = add.copy()
    for k in range(1, 7):
        sm = np.maximum(sm, np.roll(add, k) * (1 - k / 7)); sm = np.maximum(sm, np.roll(add, -k) * (1 - k / 7))
    HCANG = np.minimum(HCANG + sm, math.radians(35))
    # axis for frames that only got a spread angle: nearest frame's axis
    idx = [i for i in range(len(M2)) if np.linalg.norm(HCAX[i]) > 0]
    M2 = _M2hc.copy()
    for i in range(len(M2)):
        if HCANG[i] <= 0 or not idx: continue
        ax = HCAX[min(idx, key=lambda j: abs(j - i))]
        K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
        Rb_ = np.eye(3) + math.sin(HCANG[i]) * K + (1 - math.cos(HCANG[i])) * K @ K
        for j in UPPER: M2[i, j] = Rb_ @ M2[i, j]
    for s_ in ('Left', 'Right'):
        M2 = arm_ik_twist(T_, M2, resM.hips, s_, _P0hc[:, T_.map[s_ + 'Hand']])
    write_mom(M2)
# ---- pound zone: her hammer fists come down on the BACK of its head / neck (behind the eyes, behind the jaw hinge),
#      never forward over the open jaws, and never below the skin when they are over its head (ray down = the top).
PZ_X = {'Left': float(np.array(eye_pts[min(eye_pts)])[0]) - 0.04, 'Right': float(np.array(eye_pts[min(eye_pts)])[0]) - 0.16}
_pz_on, _pz_off = int(marks[1][0]) - 4, F(5.1) + 8
_Ppz = mocap.target_fk(T_, M2, resM.hips); _tgpz = {s_: _Ppz[:, T_.map[s_ + 'Hand']].copy() for s_ in ('Left', 'Right')}
# the drummer beats on drums in front of his hips: move each fist's beat (bottoms of the strokes) onto the top of the croc's
# head, beside her, following its head as it thrashes - the stroke shape (lift, beat, rebound) stays the mocap's
_sw0, _sw1 = int(marks[1][0]) + 8, F(5.0)
_cy = np.array([0.0] * (len(M2) + 1)); _cz = np.array([0.0] * (len(M2) + 1))
for f in range(max(1, _pz_on), min(len(M2), _pz_off) + 1):
    sc.frame_set(f); _a = croc.matrix_world @ croc.pose.bones['atama'].head; _cy[f] = _a.y; _cz[f] = _a.z
for s_ in ('Left', 'Right'):
    z_ = _tgpz[s_][:, 2]
    bots = [f for f in range(_sw0 + 3, _sw1 - 3) if z_[f - 1] <= min(z_[f - 4:f + 3])]
    if not bots: continue
    _Bb = np.mean([_tgpz[s_][f - 1] for f in bots], axis=0)
    for f in range(max(1, _pz_on), min(len(M2), _pz_off) + 1):
        w = smooth(f, _pz_on, _sw0) * (1 - smooth(f, _sw1, _pz_off))
        want = np.array([_Bb[0], _cy[f] + 0.16, _cz[f] + 0.17 + 0.06])     # near half of the top of its head, fist ON the scales
        _tgpz[s_][f - 1] = _tgpz[s_][f - 1] + (want - _Bb) * np.array([0.0, 1.0, 1.0]) * w
    print('STRIKES', s_, 'beats', len(bots), 'mean beat', np.round(_Bb, 2), flush=True)
_npz = 0
for f in range(max(1, _pz_on), min(len(M2), _pz_off) + 1):
    w = smooth(f, _pz_on, _pz_on + 8) * (1 - smooth(f, _pz_off - 8, _pz_off))
    if w <= 0: continue
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); Tc_ = _tree_from(croc_m[0], dg)[0]
    for s_ in ('Left', 'Right'):
        p0 = _tgpz[s_][f - 1].copy(); p = p0.copy(); lim = PZ_X[s_]
        wc = 1.0
        if Tc_ is not None:      # only a fist that is NEAR the croc is kept off its jaws (one held at her side stays where it is)
            _n = Tc_.find_nearest(Vector(p0), 0.5)
            wc = 1.0 - smooth(_n[3], 0.08, 0.22) if _n[0] is not None else 0.0
            _ya = (croc.matrix_world @ croc.pose.bones['atama'].head).y          # or level with its head (inside the open jaws faces are far away)
            wc = max(wc, 1.0 - smooth(abs(p0[1] - _ya), 0.30, 0.45))
            _za = (croc.matrix_world @ croc.pose.bones['atama'].head).z + 0.17     # top of its head
            wc *= 1.0 - smooth(p0[2] - _za, 0.08, 0.22)                             # a fist raised for the next blow is free (no crossed arms)
        if p[0] > lim - 0.06: p[0] = p0[0] + ((lim - 0.06) + 0.06 * math.tanh((p0[0] - (lim - 0.06)) / 0.06) - p0[0]) * wc      # soft stop before the jaws
        if Tc_ is not None:
            h = Tc_.ray_cast(Vector((p[0], p[1], 2.5)), Vector((0, 0, -1)), 3.0)
            if h[0] is not None and h[0].z > 0.5 and p[2] < h[0].z + 0.05:
                # over its head: the fist stops ON the top (strike) - lift only when it is above the head from her side
                p[2] = max(p[2], h[0].z + 0.05)
        p = p0 + (p - p0) * w
        if np.linalg.norm(p - p0) > 1e-4: _npz += 1
        _tgpz[s_][f - 1] = p
# between blows the fist WINDS UP (owner: no arm stretched out at nothing): it rises close above her shoulder, elbow bent, a little
# toward the croc, then comes down on it - the dig clip swings a straight arm out front there (shovel handle)
_BOTS = {}
for s_ in ('Left', 'Right'):
    z_ = _Ppz[:, T_.map[s_ + 'Hand'], 2]
    _BOTS[s_] = [f for f in range(_pz_on + 3, _pz_off - 3) if z_[f - 1] <= z_[max(0, f - 8):f + 7].min() + 1e-9 and z_[max(0, f - 14):f + 13].max() - z_[f - 1] > 0.12]
for s_ in ('Left', 'Right'):
    if not _BOTS[s_]: continue
    sh_i = T_.map[s_ + 'Arm']
    for f in range(_pz_on, _pz_off + 1):
        if f - 1 >= len(M2): break
        dmin = min(abs(f - b_) for b_ in _BOTS[s_])
        w = smooth(dmin, 3, 9) * smooth(f, _pz_on, _pz_on + 8) * (1 - smooth(f, _pz_off - 10, _pz_off))
        if w <= 0: continue
        sc.frame_set(f); ca = croc.matrix_world @ croc.pose.bones['atama'].head
        shp = _Ppz[f - 1, sh_i]; fw_ = np.array(ca) - shp; fw_[2] = 0; fw_ /= np.linalg.norm(fw_) + 1e-9
        wp = shp + np.array([0, 0, 0.24]) + fw_ * 0.14
        _tgpz[s_][f - 1] = _tgpz[s_][f - 1] * (1 - w) + wp * w
    print('WINDUP', s_, 'blows', _BOTS[s_], flush=True)
for s_ in ('Left', 'Right'):
    M2 = arm_ik_twist(T_, M2, resM.hips, s_, _tgpz[s_])
write_mom(M2)
print('POUND-ZONE limits x', {k: round(v, 2) for k, v in PZ_X.items()}, 'hand-frames moved', _npz, flush=True)
# ---- measured contact fit: nothing of her arms goes INTO the croc, her own thighs or her torso (fists stop on the scales,
#      the keys fist stays beside the thigh, elbows sit just off her sides). Measured in the scene, fixed, measured again.
TORSOV = set(i for i, n in _dom.items() if n.startswith('Spine') or n.startswith('Hips') or n.startswith('Neck'))
FOREV = {s_: [i for i, n in _dom.items() if n.startswith(s_ + 'ForeArm')] for s_ in ('Left', 'Right')}
HANDONLY = {s_: [i for i, n in _dom.items() if n.startswith(s_ + 'Hand')] for s_ in ('Left', 'Right')}
HANDSET = {s_: set(i for i, n in _dom.items() if n.startswith(s_ + 'Hand')) for s_ in ('Left', 'Right')}
def _parity_in(T, p_, dirs):
    for d in dirs:
        n = 0; q = p_.copy()
        for _ in range(12):
            h = T.ray_cast(q, d, 3.0)
            if h[0] is None: break
            n += 1; q = h[0] + d * 1e-4
        if n % 2 == 0: return False
    return True
_DIRS = (Vector((0, 0, 1)), Vector((0.6, 0.8, 0)), Vector((-0.8, 0.6, 0)))
def _up_exit(T, p_):
    """distance straight up to the croc's skin above p_ (None when there is none within 20 cm)"""
    h = T.ray_cast(p_, Vector((0, 0, 1)), 0.20)
    return h[3] if h[0] is not None else None
def _need(T, pts, margin=0.003, open_mesh=False):
    """push needed to get pts out of T (+ margin): (amount, direction). open_mesh: inside = behind the nearest face (croc skin is not closed)"""
    best = 0.0; dsum = Vector()
    for p_ in pts:
        loc, nrm, _, d = T.find_nearest(p_, 0.3)
        if loc is None: continue
        if open_mesh:
            if (p_ - loc).dot(nrm) < 0 and d < 0.12:                                # deeper = an inner face (mouth, belly): not a real hit
                hz = _up_exit(T, p_)                                                  # fists come down ON its back: lift them straight up out of it
                if hz is not None and hz < 1.5 * d + 0.02: need = hz + margin; dv = Vector((0, 0, 1))   # on top: straight up
                else: need = d + margin; dv = nrm                                                         # under/beside its head: out the nearest way
            elif d < margin: need = margin - d; dv = Vector((0, 0, 1)) if nrm.z > 0.3 else nrm
            else: continue
            if need > best: best = need
            dsum += dv * need
            continue
        if d < 0.03 and _parity_in(T, p_, _DIRS): need = d + margin; dv = (loc - p_).normalized() if d > 1e-6 else nrm
        elif d < margin: need = margin - d; dv = (p_ - loc).normalized() if d > 1e-6 else nrm
        elif d >= 0.03 and _parity_in(T, p_, _DIRS): need = d + margin; dv = (loc - p_).normalized()
        else: continue
        if need > best: best = need
        dsum += dv * need
    return best, (dsum.normalized() if dsum.length > 0 else Vector())
FITWHY = {}
def _measure_fit(frames):
    W = {s_: {} for s_ in ('Left', 'Right')}; E = {s_: {} for s_ in ('Left', 'Right')}
    stab = set(range(f_in - 2, f_out + 3))
    for f in frames:
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
        e = MOM_BODY.evaluated_get(dg); m = e.to_mesh(); mw = MOM_BODY.matrix_world
        V = [mw @ v.co for v in m.vertices]; PL = [list(pl.vertices) for pl in m.polygons]; e.to_mesh_clear()
        Tc_ = _tree_from(croc_m[0], dg)[0] if not croc_m[0].hide_render else None
        KW = _tree_from(keys, dg)[1][::6] if (keys_held(f) and not keys.hide_render) else []
        Tt = _BVH.FromPolygons(V, [pl for pl in PL if all(i in TORSOV for i in pl)])
        for side in ('Left', 'Right'):
            Tth = _BVH.FromPolygons(V, [pl for pl in PL if all(i in THIGHV[side] for i in pl)])
            hp = [V[i] for i in HANDONLY[side]] + [V[i] for i in FOREV[side][len(FOREV[side]) // 2:]]
            if side == 'Right': hp = hp + KW
            a1, d1 = _need(Tth, hp, margin=0.008) if f < _fa - 4 else (0.0, Vector())   # hand / keys / lower forearm vs her thigh (kneeling: done above)
            a2, d2 = (_need(Tc_, [V[i] for i in HANDONLY[side]] + ([] if f in stab else KW), open_mesh=True) if Tc_ else (0.0, Vector()))   # fists stop ON the croc
            a2f, d2f = (_need(Tc_, [V[i] for i in FOREV[side]], open_mesh=True) if Tc_ else (0.0, Vector()))   # a forearm on it: lift the elbow off
            a, d = (a1, d1) if a1 >= a2 else (a2, d2)
            ot_ = 'Right' if side == 'Left' else 'Left'           # fists beating side by side: never through each other
            Tho = _BVH.FromPolygons(V, [pl for pl in PL if all(i in HANDSET[ot_] for i in pl)])
            a4, d4 = _need(Tho, [V[i] for i in HANDONLY[side]])
            if a4 > 0:
                a4 *= 0.6; FITWHY[(side, f)] = ('hands', round(a4 * 1000))
                if a4 > a: a, d = a4, d4
            if a > 0: W[side][f] = np.array(d * a)
            FITWHY[(side, f)] = ('thigh' if a1 >= a2 else 'croc', round(a1 * 1000), round(a2 * 1000))
            a3, d3 = _need(Tt, [V[i] for i in FOREV[side]], margin=0.006)
            FITWHY[(side, f)] = FITWHY.get((side, f), ()) + ('torso', round(a3 * 1000))             # forearm vs her torso: swing the elbow out to her SIDE (never behind her)
            if a3 > 0:
                lat3 = (mom.matrix_world @ mom.pose.bones['RightUpLeg'].head) - (mom.matrix_world @ mom.pose.bones['LeftUpLeg'].head); lat3.z = 0; lat3.normalize()
                fwd3 = Vector((0, 0, 1)).cross(lat3).normalized()            # her front (right x up)
                dh = Vector((d3.x, d3.y, 0.0))
                if side == 'Left': lat3 = -lat3
                # out of her body sideways or forwards (an arm across her front moves forward) - never backwards behind her
                if dh.dot(fwd3) < 0: dh -= fwd3 * dh.dot(fwd3)
                if dh.dot(lat3) < 0 and dh.dot(fwd3) < 1e-3: dh = lat3.copy()
                dh = dh.normalized() if dh.length > 1e-6 else lat3
                E[side][f] = np.array(dh * a3 * 2.2)
                W[side][f] = W[side].get(f, np.zeros(3)) + np.array(dh * a3 * 1.0)   # the lower forearm by her hip: the hand moves out a little too
            if a2f > 0:
                E[side][f] = E[side].get(f, np.zeros(3)) + np.array(d2f * a2f)
                FITWHY[(side, f)] = FITWHY.get((side, f), ()) + ('croc-forearm', round(a2f * 1000))
    return W, E
FIT_FR = [f for f in range(1, HOLD_R0 - 10)]
_Pb = mocap.target_fk(T_, M2, resM.hips); _M2fit = M2.copy()
_LM = len(M2); OFF = {s_: np.zeros((_LM, 3)) for s_ in ('Left', 'Right')}; POFF = {s_: np.zeros((_LM, 3)) for s_ in ('Left', 'Right')}
for _it in range(int(os.environ.get('FITPASS', '22'))):
    W_, E_ = _measure_fit(FIT_FR)
    nb = sum(len(W_[s_]) + len(E_[s_]) for s_ in W_)
    wm = max([float(np.linalg.norm(v)) for s_ in W_ for v in list(W_[s_].values()) + list(E_[s_].values())] + [0.0])
    print('FIT pass', _it, 'arm-frames touching/inside', nb, 'worst mm', round(wm * 1000), 'frames', sorted(set(f for s_ in W_ for f in list(W_[s_]) + list(E_[s_])))[:40], flush=True)
    _wk = sorted(((max([v for v in FITWHY.get(k, ()) if isinstance(v, int)] + [0]), k, FITWHY.get(k)) for k in FITWHY), reverse=True)[:6]
    print('   worst', [(k[0][0], k[1], why) for _, k, why in _wk], flush=True); FITWHY.clear()
    if nb == 0: break
    FIT_FR = sorted(set(f2 for s_ in W_ for f in list(W_[s_]) + list(E_[s_]) for f2 in range(f - 4, f + 5) if 1 <= f2 < HOLD_R0 - 10))
    for s_ in ('Left', 'Right'):
        for src, dst, g in ((W_[s_], OFF[s_], 1.0), (E_[s_], POFF[s_], 1.0)):
            add = np.zeros((_LM, 3))
            for f, v in src.items(): add[f - 1] = v * g
            sm = add.copy()
            for k in (1, 2, 3, 4):
                for sh_ in (k, -k):
                    r = np.roll(add, sh_, axis=0) * (1 - k / 5)
                    msk = np.linalg.norm(r, axis=1) > np.linalg.norm(sm, axis=1); sm[msk] = r[msk]
            dst += sm
    M2 = _M2fit.copy()
    for s_ in ('Left', 'Right'):
        ihs_ = T_.map[s_ + 'Hand']
        M2 = arm_ik_twist(T_, M2, resM.hips, s_, _Pb[:, ihs_] + OFF[s_], POFF[s_])
    write_mom(M2)
# ---- STRIKES LAND (owner: "hands stretched out holding nothing"): at the bottom of every blow the fist TOUCHES the croc's head
#      (measured: hand mesh to croc skin), moved there with a bell over +-5 frames so the stroke keeps the mocap's shape.
_SL0, _SL1 = int(marks[1][0]) + 2, F(5.1)
_Pst = mocap.target_fk(T_, M2, resM.hips); _M2st = M2.copy()
STRIKE_BOTTOMS = {}
for s_ in ('Left', 'Right'):
    z_ = _Pst[:, T_.map[s_ + 'Hand'], 2]
    STRIKE_BOTTOMS[s_] = [f for f in range(_SL0 + 3, _SL1 - 3) if z_[f - 1] <= z_[max(0, f - 8):f + 7].min() + 1e-9
                          and z_[max(0, f - 14):f + 13].max() - z_[f - 1] > 0.12]
print('STRIKE bottoms', STRIKE_BOTTOMS, flush=True)
def _fist_gap(s_, f):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); Tc_ = _tree_from(croc_m[0], dg)[0]
    e = MOM_BODY.evaluated_get(dg); m = e.to_mesh(); mw = MOM_BODY.matrix_world
    best = (9.0, None)
    for i in HANDONLY[s_][::2]:
        p_ = mw @ m.vertices[i].co; loc, nrm, _, d = Tc_.find_nearest(p_, 1.0)
        if loc is not None and d < best[0]: best = (d, np.array(loc - p_))
    e.to_mesh_clear(); return best
_SOFF = {s_: np.zeros((len(M2), 3)) for s_ in ('Left', 'Right')}
_ARML = {s_: float(np.linalg.norm(_Pst[0, T_.map[s_ + 'ForeArm']] - _Pst[0, T_.map[s_ + 'Arm']]) + np.linalg.norm(_Pst[0, T_.map[s_ + 'Hand']] - _Pst[0, T_.map[s_ + 'ForeArm']])) for s_ in ('Left', 'Right')}
def _bent_targets(s_):
    # the owner: no arms stretched out holding nothing - between blows the elbow stays bent (hand kept within 90% of the arm's reach)
    tg = _Pst[:, T_.map[s_ + 'Hand']] + _SOFF[s_]; sh = _Pst[:, T_.map[s_ + 'Arm']]
    for f in range(_SL0 - 6, min(_SL1 + 6, len(tg))):
        w = smooth(f, _SL0 - 6, _SL0) * (1 - smooth(f, _SL1, _SL1 + 6))
        if min([abs(f - fb) for fb in STRIKE_BOTTOMS[s_]] or [99]) <= 1: w = 0.0       # a blow touching the head may straighten the arm
        r = tg[f - 1] - sh[f - 1]; n_ = np.linalg.norm(r); lim = 0.9 * _ARML[s_]
        if n_ > lim and w > 0: tg[f - 1] = sh[f - 1] + r / n_ * (n_ + (lim - n_) * w)
    return tg
for _it in range(5):
    worst = 0.0
    for s_ in ('Left', 'Right'):
        for fb in STRIKE_BOTTOMS[s_]:
            d, v = _fist_gap(s_, fb)
            worst = max(worst, d)
            if v is None or d < 0.006: continue
            v = v / max(d, 1e-6) * (d - 0.004)
            _sh = _Pst[fb - 1, T_.map[s_ + 'Arm']]; _hp = _Pst[fb - 1, T_.map[s_ + 'Hand']] + _SOFF[s_][fb - 1]
            if np.linalg.norm(_hp + v - _sh) > 0.9 * _ARML[s_]:          # out of her reach: she hits the nearest part of the head she CAN reach
                sc.frame_set(fb); _Tc = _tree_from(croc_m[0], bpy.context.evaluated_depsgraph_get())[0]
                _ls = np.array(_Tc.find_nearest(Vector(_sh), 2.0)[0])
                _tg = _ls + (_sh - _ls) / max(np.linalg.norm(_sh - _ls), 1e-6) * 0.03      # hand-bone point 3 cm off the skin
                if np.linalg.norm(_tg - _sh) < 0.9 * _ARML[s_]: v = _tg - _hp
            for k in range(-5, 6):
                j = fb - 1 + k
                if 0 <= j < len(M2): _SOFF[s_][j] += v * math.cos(k / 6 * math.pi / 2) ** 2
    print('STRIKE land pass', _it, 'worst fist gap at a blow (cm)', round(worst * 100, 1), flush=True)
    if worst < 0.008: break
    M2 = _M2st.copy()
    for s_ in ('Left', 'Right'):
        M2 = arm_ik_twist(T_, M2, resM.hips, s_, _bent_targets(s_))
    write_mom(M2)
M2 = _M2st.copy()
for s_ in ('Left', 'Right'):
    M2 = arm_ik_twist(T_, M2, resM.hips, s_, _bent_targets(s_))
write_mom(M2)
HPOLE = {}
HCORR = {'Left': {}, 'Right': {}}; HROT = {'Left': {}, 'Right': {}}; HRH = {'Left': {}, 'Right': {}}
def hold_pass(M, lean):
    M = M.copy(); P = mocap.target_fk(T_, M, resM.hips)
    HPOLE.update({'Right': np.zeros((len(M), 3)), 'Left': np.zeros((len(M), 3))})
    tg = {'Right': P[:, ih].copy(), 'Left': P[:, il_].copy()}
    for f in range(HOLD_R0, N + 1):
        i = f - 1; w = smooth(f, HOLD_R0, HOLD_C)
        Rpre = {s_: M[i, T_.map[s_ + 'Hand']].copy() for s_ in ('Left', 'Right')}   # hand turn before the lean: it starts from here (a hand on the thigh is not tipped into it)
        # lean in from the lower back, towards the kid
        ang = lean[i]
        if ang > 0:
            axb = np.cross([0, 0, 1.0], np.array(kfw)); axb /= np.linalg.norm(axb)
            K = np.array([[0, -axb[2], axb[1]], [axb[2], 0, -axb[0]], [-axb[1], axb[0], 0]])
            Rb_ = np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K
            for j in UPPER: M[i, j] = Rb_ @ M[i, j]
        for side in ('Left', 'Right'):
            Sp, nS, aS = LOCK[side][f]
            ihs = T_.map[side + 'Hand']; Ll, Pl = HLOC[side]
            fwd = np.array(nS.cross(aS)); fwd /= np.linalg.norm(fwd)
            if fwd.dot(np.array(kfw)) < 0: fwd = -fwd                  # fingers wrap round to his back
            pal = -np.array(nS)
            tt = np.cross(fwd, pal); Lw_ = np.column_stack([fwd, pal, tt])
            if np.linalg.det(Lw_) * np.linalg.det(Ll) < 0: Lw_[:, 2] *= -1
            Rh = Lw_ @ np.linalg.inv(Ll)                                  # wanted world rotation of the hand bone
            U, _, Vt = np.linalg.svd(Rh); Rh = U @ Vt
            HRH[side][f] = Rh.copy()                                     # the hand turn we want (checked in the scene later)
            Rh = HROT[side].get(f, np.eye(3)) @ Rh                       # + correction for the posture clean-up in write_mom
            Rgoal = np.array(Matrix(Rpre[side].tolist()).to_quaternion().slerp(Matrix(Rh.tolist()).to_quaternion(), w).to_matrix())
            Rw = Rgoal @ M[i, ihs].T
            for j in _desc(ihs): M[i, j] = Rw @ M[i, j]
            wr = np.array(Sp) + np.array(nS) * 0.006 - (M[i, ihs] @ Pl) + HCORR[side].get(f, np.zeros(3))
            tg[side][i] = tg[side][i] * (1 - w) + wr * w + np.array([0, 0, 1.0]) * float(os.environ.get('REACHARC', '0.18')) * math.sin(math.pi * (1 - (1 - w) ** 2))   # hand lifts off the thigh and arcs over to him (never slides through the leg)
            # elbows out to her sides and a little down: her arms go AROUND his head, never through it
            sh_ = P[i, T_.map[side + 'Arm']]; v_ = sh_ - np.array(kc); v_ = v_ - np.array(kfw) * v_.dot(np.array(kfw)); v_[2] = 0
            if np.linalg.norm(v_) > 1e-6: HPOLE[side][i] = (v_ / np.linalg.norm(v_) * float(os.environ.get('HPOLEK', '0.06')) + np.array([0, 0, -0.01])) * smooth(f, HOLD_R0 - 6, HOLD_R0 + 4)
    for _ in range(3):
        M = arm_ik_twist(T_, M, resM.hips, 'Right', tg['Right'], HPOLE['Right'])
        M = arm_ik_twist(T_, M, resM.hips, 'Left', tg['Left'], HPOLE['Left'])
    return M, tg
# lean needed per frame: enough that the wrist target is within 95 % of the arm's reach
lean = np.zeros(len(M2))
for it in range(7):
    Mh, tgh = hold_pass(M2, lean)
    Ph = mocap.target_fk(T_, Mh, resM.hips); short = 0.0
    for f in range(HOLD_R0, N + 1):
        i = f - 1; need = 0.0
        for side in ('Left', 'Right'):
            ish_ = T_.map[side + 'Arm']; d = np.linalg.norm(tgh[side][i] - Ph[i, ish_]) - 0.95 * ARM_LEN
            need = max(need, d)
        if need > 0: lean[i] = min(lean[i] + 1.6 * need / 0.45, math.radians(float(os.environ.get('LEANMAX', '38')))); short = max(short, need)
    lean = np.convolve(np.pad(lean, 6, mode='edge'), np.ones(13) / 13, mode='valid')
    print('HOLD lean pass', it, 'max lean deg', round(math.degrees(lean.max()), 1), 'reach short (m)', round(short, 3), flush=True)
M_HB = M2.copy()                      # pose before the hug edits: every hold pass starts from it (no double lean)
M2, _ = hold_pass(M_HB, lean)
write_mom(M2)
# palm ON his arm: measure the palm-to-arm vector in the scene every 3rd frame, add it to the wrist target, repeat
def _palm_vec(side, f, TKf):
    h = mom.matrix_world @ mom.pose.bones[side + 'Hand'].head; Rb = (mom.matrix_world @ mom.pose.bones[side + 'Hand'].matrix).to_3x3().normalized()
    p = h + Rb @ Vector(HLOC[side][1]); Sp_, nS_, _ = LOCK[side][f]
    tgt_ = Sp_ + nS_ * 0.006
    return np.array(tgt_ - p), float((tgt_ - p).length)
for it in range(7):
    smp = list(range(HOLD_C, N + 1)); worst = 0.0; worst_r = 0.0; worst_at = None
    vec = {'Left': {}, 'Right': {}}; rot = {'Left': {}, 'Right': {}}
    for f in smp:
        sc.frame_set(f); bpy.context.view_layer.update(); TKf = None
        for side in ('Left', 'Right'):
            v, g = _palm_vec(side, f, TKf); vec[side][f] = v
            if abs(g) > worst: worst = abs(g); worst_at = (side, f)
            Ra = np.array((mom.matrix_world @ mom.pose.bones[side + 'Hand'].matrix).to_3x3().normalized())
            C = HRH[side][f] @ Ra.T; rot[side][f] = Matrix(C.tolist()).to_quaternion()
            worst_r = max(worst_r, math.degrees(rot[side][f].angle))
    print('HOLD palm correction pass', it, 'palm off its spot (cm)', round(worst * 100, 2), 'hand turn off (deg)', round(worst_r, 1), 'worst at', worst_at, flush=True)
    if worst < 0.004 and worst_r < 3: break
    for side in ('Left', 'Right'):
        for f in range(HOLD_R0, N + 1):
            a = max([x for x in smp if x <= f] or [smp[0]]); b = min([x for x in smp if x >= f] or [smp[-1]]); u = 0 if b == a else (f - a) / (b - a)
            v = vec[side][a] * (1 - u) + vec[side][b] * u
            w_ = smooth(f, HOLD_R0, HOLD_C)
            HCORR[side][f] = HCORR[side].get(f, np.zeros(3)) + v * w_
            q = rot[side][a].slerp(rot[side][b], u); q = Quaternion().slerp(q, w_)
            HROT[side][f] = np.array(q.to_matrix()) @ HROT[side].get(f, np.eye(3))
    M2, _ = hold_pass(M_HB, lean)
    write_mom(M2)
# palm gap measured in the scene -> correct the lock spot along the arm normal (2 passes)
def palm_gap(side, f):
    sc.frame_set(f); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    TKf, _ = _tree_from(kidB_m[0], dg)
    h = mom.matrix_world @ mom.pose.bones[side + 'Hand'].head; Rb = (mom.matrix_world @ mom.pose.bones[side + 'Hand'].matrix).to_3x3().normalized()
    p = h + Rb @ Vector(HLOC[side][1])
    return cap_d(p, arm_cap(side))
# ---- fingers: close each until it touches his arm (binary search, no overlap), every 4th frame, interpolated
FVL = {s_: KG.finger_vertices(MOM_BODY, s_) for s_ in ('Left', 'Right')}
_PLall = [list(pl.vertices) for pl in MOM_BODY.data.polygons]
FPL = {}
for s_ in FVL:
    FPL[s_] = {}
    for Fg, ids in FVL[s_].items():
        st_ = set(ids); FPL[s_][Fg] = [pl for pl in _PLall if all(i in st_ for i in pl)]
def finger_close(f):
    sc.frame_set(f); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    TKf, _ = _tree_from(kidB_m[0], dg); res = {}
    for side in ('Left', 'Right'):
        res[side] = {}
        for Fg in KG.FINGERS:
            lo, hi = (-0.5 if Fg == 'Thumb' else 0.0), 1.2       # the thumb may open away from the palm if it rests on his sleeve
            for _ in range(8):
                mid = (lo + hi) / 2
                for k, ang in (KG.THUMB if Fg == 'Thumb' else KG.FIST).items():
                    pb = mom.pose.bones.get(f"{side}Hand{Fg}{k}")
                    if pb: pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = Quaternion(CURL[pb.name], math.radians(ang * mid))
                bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
                e = MOM_BODY.evaluated_get(dg); m = e.to_mesh(); mw = MOM_BODY.matrix_world
                Vf = [mw @ v.co for v in m.vertices]
                Tf = _BVH.FromPolygons(Vf, FPL[side][Fg]) if FPL[side][Fg] else None
                ins = bool(Tf and TKf.overlap(Tf))
                e.to_mesh_clear()
                if ins: hi = mid
                else: lo = mid
            res[side][Fg] = lo - (0.15 if Fg == 'Thumb' else 0.05)    # just short of the first touch: resting on, not into (thumb: its big pad needs more room)
        # thumb still inside his sleeve even fully open: lift it off the palm plane (thumb base joint), smallest angle that clears
        res[side]['ThumbLift'] = None
        if res[side]['Thumb'] <= -0.49:
            pb1 = mom.pose.bones.get(f"{side}HandThumb1")
            base = {k: mom.pose.bones.get(f"{side}HandThumb{k}") for k in KG.THUMB}
            for k, ang in KG.THUMB.items():
                if base[k]: base[k].rotation_quaternion = Quaternion(CURL[base[k].name], math.radians(ang * -0.5))
            q0 = pb1.rotation_quaternion.copy(); found = None
            for a_ in range(8, 49, 8):
                for ax in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1)):
                    pb1.rotation_quaternion = Quaternion(ax, math.radians(a_)) @ q0
                    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
                    e = MOM_BODY.evaluated_get(dg); m = e.to_mesh(); mw = MOM_BODY.matrix_world
                    Tf = _BVH.FromPolygons([mw @ v.co for v in m.vertices], FPL[side]['Thumb']); e.to_mesh_clear()
                    if not TKf.overlap(Tf): found = (ax, a_ + 4); break
                if found: break
            pb1.rotation_quaternion = q0
            res[side]['ThumbLift'] = found
    return res
if os.environ.get('NOHOLDFINGERS') is None:
    samp = list(range(HOLD_R0, N + 1))                      # every frame: he moves, the touch point moves
    # fingers keyed by fist_all from HOLD_W; sample with the arm pose written but fingers driven here
    _fa = globals().pop('fist_all')
    write_mom(M2)
    got = {}
    _fc_mute = [fc for fc in mom.animation_data.action.fcurves if 'Hand' in fc.data_path and any(g in fc.data_path for g in KG.FINGERS)]
    for fc in _fc_mute: fc.mute = True
    for f in samp:
        got[f] = finger_close(f)
    for fc in _fc_mute: fc.mute = False
    globals()['fist_all'] = _fa
    for side in ('Left', 'Right'):
        for f in range(HOLD_R0 - 4, N + 1):
            a = max([s_ for s_ in samp if s_ <= f] or [samp[0]]); b = min([s_ for s_ in samp if s_ >= f] or [a]); u = 0 if b == a else (f - a) / (b - a)
            fit = {Fg: got[a][side][Fg] * (1 - u) + got[b][side][Fg] * u for Fg in KG.FINGERS}
            if f < HOLD_C:      # hand opens on the way, then closes onto him - never further than the touch
                cg = got[min(s_ for s_ in samp if s_ >= HOLD_C)][side]
                ww = {Fg: min(cg[Fg] * (0.3 + 0.7 * smooth(f, HOLD_R0 - 4, HOLD_C)), fit[Fg]) for Fg in KG.FINGERS}
            else:
                ww = fit
            HOLD_W[(side, f)] = ww
            la, lb = got[a][side]['ThumbLift'], got[b][side]['ThumbLift']
            if la or lb:
                if la and lb and la[0] == lb[0]: THUMB_LIFT[(side, f)] = (la[0], la[1] * (1 - u) + lb[1] * u)
                else: THUMB_LIFT[(side, f)] = max([x for x in (la, lb) if x], key=lambda x: x[1])
    print('HOLD thumb lifts', len(THUMB_LIFT), flush=True)
    print('HOLD fingers', {s_: {Fg: round(got[samp[0]][s_][Fg], 2) for Fg in KG.FINGERS} for s_ in ('Left', 'Right')}, flush=True)
write_mom(M2)
print('HOLD palm gap at contact (cm)', {s_: round(palm_gap(s_, HOLD_C) * 100, 2) for s_ in ('Left', 'Right')},
      'at end', {s_: round(palm_gap(s_, N) * 100, 2) for s_ in ('Left', 'Right')}, flush=True)
# ---- feet on the mud again after every edit (later passes move her a little): the floor fix once more, measured on the
#      final pose, up to the kneel (the kneel and the hug have their own measured contacts)
_hf = floor_fix(mom, mom_objs, resM.hips.copy(), 1, 'mom-final')
_k0 = int(marks[5][0])
_wf = np.array([1 - smooth(f, _k0 - 8, _k0) for f in range(1, len(resM.hips) + 1)])
resM.hips = resM.hips + (_hf - resM.hips) * _wf[:, None]
write_mom(M2)
# ---- a moving foot never skids on the mud (Zack D slide scan): while the foot is still travelling fast (landing,
#      pushing off), it is lifted just clear of the mud; it touches only once it has stopped (measured on the mesh)
_FGS = {sd: [i for i, n in _dom.items() if n.startswith(sd + 'Foot') or n.startswith(sd + 'ToeBase')] for sd in ('Left', 'Right')}
_SKF = list(range(1, _ba + 1)) + list(range(_bb - 10, int(marks[5][0]) + int(1.1 * FPS) + 1))
def _foot_pts(f):
    sc.frame_set(f); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    e = MOM_BODY.evaluated_get(dg); m = e.to_mesh(); mw = MOM_BODY.matrix_world
    out = {sd: np.array([tuple(mw @ m.vertices[j].co) for j in ids]) for sd, ids in _FGS.items()}; e.to_mesh_clear(); return out
for _it in range(3):
    _Pk = mocap.target_fk(T_, M2, resM.hips); lift = {sd: np.zeros(len(M2)) for sd in _FGS}; prev = None; skids = []
    for f in _SKF:
        cur = _foot_pts(f)
        if prev is not None and prev[0] == f - 1:
            for sd in _FGS:
                on0, on1 = prev[1][sd][:, 2] < 0.01, cur[sd][:, 2] < 0.01; both = on0 & on1
                if not both.any(): continue
                mv = float(np.median(np.linalg.norm(cur[sd][both, :2] - prev[1][sd][both, :2], axis=1)))
                if mv > 0.015:                                    # this skin slid along the mud: lift the foot clear on this frame
                    lift[sd][f - 1] = max(lift[sd][f - 1], 0.010 - float(cur[sd][:, 2].min())); skids.append((sd[0], f, round(mv * 100, 1)))
        prev = (f, cur)
    print('SKID pass', _it, 'skin sliding on the mud (side, frame, cm)', skids, flush=True)
    if not skids: break
    for sd in lift:
        if not lift[sd].any(): continue
        sm = np.maximum.reduce([np.roll(lift[sd], k) * (1 - abs(k) / 2) for k in (-1, 0, 1)])   # eased over a frame each side
        tg = _Pk[:, T_.map[sd + 'Foot']].copy(); tg[:, 2] += sm
        Mn = leg_ik_fwd(T_, M2, resM.hips, sd, tg, _Pk); msk = sm > 0; M2[msk] = Mn[msk]
    write_mom(M2)
# ---- last measured self-contact pass, after every arm edit (lean, reach, IK clean-ups all move the arms):
#      from the kneel to the moment her hands land on him, a hand never sinks into her own thigh and a forearm never
#      into her side. Measured on the real mesh, the wrist moved just enough (up off the thigh / out from her side), again.
_SG = {'l_hand': 'LeftHand', 'r_hand': 'RightHand', 'l_thigh': 'LeftUpLeg', 'r_thigh': 'RightUpLeg',
       'l_forearm': 'LeftForeArm', 'r_forearm': 'RightForeArm', 'torso': 'Spine'}
_SGV = {g: set(i for i, n in _dom.items() if n.startswith(pre)) for g, pre in _SG.items()}
_SGP = {g: [list(pl.vertices) for pl in MOM_BODY.data.polygons if all(i in _SGV[g] for i in pl.vertices)] for g in _SG}
_SPAIRS = (('Left', 'l_hand', 'l_thigh', 'up'), ('Right', 'r_hand', 'r_thigh', 'up'), ('Left', 'l_hand', 'r_thigh', 'up'),
           ('Right', 'r_hand', 'l_thigh', 'up'), ('Left', 'l_forearm', 'torso', 'out'), ('Right', 'r_forearm', 'torso', 'out'))
def _self_contacts(f):
    sc.frame_set(f); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    e = MOM_BODY.evaluated_get(dg); m = e.to_mesh(); V = [MOM_BODY.matrix_world @ v.co for v in m.vertices]; e.to_mesh_clear()
    TR = {g: _BVH.FromPolygons(V, _SGP[g]) for g in _SG if _SGP[g]}
    return [(sd, kind) for sd, a_, b_, kind in _SPAIRS if a_ in TR and b_ in TR and TR[a_].overlap(TR[b_])]
_SFR = list(range(int(marks[5][0]) + int(1.1 * FPS) - 14, HOLD_C))
_M2s = M2.copy(); _CORR = {'Left': np.zeros((len(M2), 3)), 'Right': np.zeros((len(M2), 3))}
for _it in range(10):
    _bad = {}
    for f in _SFR:
        for sd, kind in _self_contacts(f): _bad.setdefault((sd, f), set()).add(kind)
    print('SELF final pass', _it, 'frames with a hand/forearm in her body', sorted(set(f for _, f in _bad)), flush=True)
    if not _bad: break
    _Pq = mocap.target_fk(T_, M2, resM.hips)
    for (sd, f), kinds in _bad.items():
        i = f - 1; d = np.zeros(3)
        if 'up' in kinds: d += np.array([0, 0, 0.006])
        if 'out' in kinds:
            lat = _Pq[i, T_.map[sd + 'Arm']] - _Pq[i, T_.map['Spine1']]; lat[2] = 0; lat /= np.linalg.norm(lat) + 1e-9
            d += lat * 0.006
        for k in range(-3, 4):
            j = i + k
            if 0 <= j < len(M2): _CORR[sd][j] += d * (1 - abs(k) / 4) * (1 - smooth(j + 1, HOLD_C - 4, HOLD_C))
    _Pb = mocap.target_fk(T_, _M2s, resM.hips); M2 = _M2s.copy()
    for sd in ('Left', 'Right'):
        msk = np.linalg.norm(_CORR[sd], axis=1) > 1e-6
        if not msk.any(): continue
        Mn = arm_ik_twist(T_, M2, resM.hips, sd, _Pb[:, T_.map[sd + 'Hand']] + _CORR[sd], None); M2[msk] = Mn[msk]
    write_mom(M2)

# ---- the hug: her forearms and upper arms go AROUND his head, never into it. Measured on the real meshes from the
#      moment her hands land on him to the end; the elbow is swung away from his head (the hand stays on his arm).
_KHO = [o for o in kidB_m if o.type == 'MESH' and o.vertex_groups]
_KHO = max(_KHO, key=lambda o: len(o.data.vertices))
_kgn = {g.index: g.name for g in _KHO.vertex_groups}
_KHV = set(v.index for v in _KHO.data.vertices if v.groups and _kgn.get(max(v.groups, key=lambda x: x.weight).group, '') in ('Head', 'Neck'))
_KHP = [list(pl.vertices) for pl in _KHO.data.polygons if all(i in _KHV for i in pl.vertices)]
_AG = {sd: set(i for i, n in _dom.items() if n.startswith(sd + 'ForeArm') or n.startswith(sd + 'Arm')) for sd in ('Left', 'Right')}
_AGP = {sd: [list(pl.vertices) for pl in MOM_BODY.data.polygons if all(i in _AG[sd] for i in pl.vertices)] for sd in ('Left', 'Right')}
def _arm_in_head(f):
    sc.frame_set(f); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    e = MOM_BODY.evaluated_get(dg); m = e.to_mesh(); V = [MOM_BODY.matrix_world @ v.co for v in m.vertices]; e.to_mesh_clear()
    ek = _KHO.evaluated_get(dg); mk = ek.to_mesh(); Vk = [_KHO.matrix_world @ v.co for v in mk.vertices]; ek.to_mesh_clear()
    TK = _BVH.FromPolygons(Vk, _KHP); hc = sum((Vk[i] for i in _KHV), Vector()) / max(len(_KHV), 1)
    return [sd for sd in ('Left', 'Right') if _AGP[sd] and _BVH.FromPolygons(V, _AGP[sd]).overlap(TK)], np.array(hc)
_HFR = list(range(HOLD_C, N + 1)); _M2h = M2.copy(); _HP = {sd: np.zeros((len(M2), 3)) for sd in ('Left', 'Right')}
for _it in range(10):
    _bad = {}; _hc = {}
    for f in _HFR:
        sds, hc = _arm_in_head(f); _hc[f] = hc
        for sd in sds: _bad.setdefault(sd, []).append(f)
    print('HUG arm pass', _it, 'arm in his head', {k: v for k, v in _bad.items()}, flush=True)
    if not _bad: break
    _Pq = mocap.target_fk(T_, M2, resM.hips)
    for sd, frs in _bad.items():
        for f in frs:
            i = f - 1; el_ = _Pq[i, T_.map[sd + 'ForeArm']]; d = el_ - _hc[f]; d[2] = 0; d /= np.linalg.norm(d) + 1e-9
            d = (d + np.array([0, 0, -0.35])) * 0.004 * (1 + _it)           # out from his head and a little down (more if it is still in)
            for k in range(-4, 5):
                j = i + k
                if 0 <= j < len(M2) and j + 1 >= HOLD_C - 4: _HP[sd][j] += d * (1 - abs(k) / 5) * smooth(j + 1, HOLD_C - 4, HOLD_C)
    _Pb = mocap.target_fk(T_, _M2h, resM.hips); M2 = _M2h.copy()
    for sd in ('Left', 'Right'):
        msk = np.linalg.norm(_HP[sd], axis=1) > 1e-7
        if not msk.any(): continue
        Mn = arm_ik_twist(T_, M2, resM.hips, sd, _Pb[:, T_.map[sd + 'Hand']], _HP[sd]); M2[msk] = Mn[msk]
    write_mom(M2)

# ---- kneeling and hugging, both soles stay ON the mud (Zack D pressure scan): a foot whose lowest point floats 2-40 mm
#      is put down by that much (leg IK, measured on the real mesh every 2nd frame, interpolated)
_FG = {sd: [i for i, n in _dom.items() if n.startswith(sd + 'Foot') or n.startswith(sd + 'ToeBase')] for sd in ('Left', 'Right')}
_KF0 = int(marks[5][0]) + int(1.1 * FPS) - 14 + 16
for _it in range(3):
    gap = {sd: np.zeros(len(M2)) for sd in _FG}; smp = list(range(_KF0, N + 1, 2)) + [N]
    for f in smp:
        sc.frame_set(f); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        e = MOM_BODY.evaluated_get(dg); m = e.to_mesh(); V = m.vertices; mw = MOM_BODY.matrix_world
        for sd, ids in _FG.items():
            z = min((mw @ V[i].co).z for i in ids); gap[sd][f - 1] = z - 0.001 if 0.002 < z < 0.04 else 0.0
        e.to_mesh_clear()
    for sd in gap:
        g = gap[sd]; xs = np.array(smp) - 1; g[_KF0 - 1:] = np.interp(np.arange(_KF0 - 1, len(g)), xs, g[xs])
        g *= np.array([smooth(f, _KF0, _KF0 + 6) for f in range(1, len(g) + 1)])
    print('KNEEL sole pass', _it, {sd: round(float(gap[sd].max()) * 100, 2) for sd in gap}, flush=True)
    if max(gap[sd].max() for sd in gap) < 0.003: break
    _Pf = mocap.target_fk(T_, M2, resM.hips)
    for sd in gap:
        if gap[sd].max() < 0.002: continue
        tg = _Pf[:, T_.map[sd + 'Foot']].copy(); tg[:, 2] -= gap[sd]
        Mn = leg_ik_fwd(T_, M2, resM.hips, sd, tg, _Pf); msk = gap[sd] > 0; M2[msk] = Mn[msk]
    write_mom(M2)

# ---- her free (left) hand never passes through the keys in her right hand (measured: keys mesh x left hand + fingers)
_LHV = set(i for i, n in _dom.items() if n.startswith('LeftHand'))
_LHP = [list(pl.vertices) for pl in MOM_BODY.data.polygons if all(i in _LHV for i in pl.vertices)]
_KPp = [list(pl.vertices) for pl in keys.data.polygons]
_M2k = M2.copy(); _KC = np.zeros((len(M2), 3))
for _it in range(6):
    _badk = {}
    for f in range(F_KEYS, F_KDROP + 3):
        sc.frame_set(f); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        e = MOM_BODY.evaluated_get(dg); m = e.to_mesh(); V = [MOM_BODY.matrix_world @ v.co for v in m.vertices]; e.to_mesh_clear()
        KV = [keys.matrix_world @ v.co for v in keys.data.vertices]
        if _BVH.FromPolygons(V, _LHP).overlap(_BVH.FromPolygons(KV, _KPp)):
            hc = sum((V[i] for i in _LHV), Vector()) / len(_LHV); kc_ = sum(KV, Vector()) / len(KV)
            d = np.array(hc - kc_); d /= np.linalg.norm(d) + 1e-9; _badk[f] = d
    print('KEYS x left hand pass', _it, sorted(_badk), flush=True)
    if not _badk: break
    for f, d in _badk.items():
        for k in range(-3, 4):
            j = f - 1 + k
            if 0 <= j < len(M2): _KC[j] += d * 0.008 * (1 - abs(k) / 4)
    _Pb = mocap.target_fk(T_, _M2k, resM.hips); M2 = _M2k.copy(); msk = np.linalg.norm(_KC, axis=1) > 1e-7
    Mn = arm_ik_twist(T_, M2, resM.hips, 'Left', _Pb[:, T_.map['LeftHand']] + _KC, None); M2[msk] = Mn[msk]
    write_mom(M2)

# ------------------------------------------------------------------ gaze: she looks at what she is doing (eyes lead, head follows ~0.1 s later)
def _bw(ob, bn): return ob.matrix_world @ ob.pose.bones[bn].head
def look_point(t, f):
    if t < T_BODY - 0.5:   return (_bw(kidA, 'LeftFoot') + _bw(kidA, 'RightFoot')) / 2        # the kid in the jaws
    if t < T_SHARP - 0.6:  return (_bw(mom, 'LeftHand') + _bw(mom, 'RightHand')) / 2 + Vector((0, 0, -0.03))  # her fists on the croc
    if t < T_GOUGE - 0.45:                                                                      # the keys - unless the hand is behind her (back pocket): then the eye
        hp_ = _bw(mom, 'RightHand'); ch_ = _bw(mom, 'Spine2') if 'Spine2' in mom.pose.bones else _bw(mom, 'Spine1')
        Lh_ = _bw(mom, 'LeftUpLeg'); Rh_ = _bw(mom, 'RightUpLeg'); fw_ = (Lh_ - Rh_).cross(Vector((0, 0, 1))); fw_.z = 0; fw_.normalize()
        w_ = min(1.0, max(0.0, ((hp_ - ch_).dot(fw_) - 0.0) / 0.16)); w_ = w_ * w_ * (3 - 2 * w_)   # smooth blend hand <-> eye (no target jump)
        return eye_world(f).lerp(hp_, w_)
    if t < T_REL + 0.2:    return eye_world(f)                                               # the eye she stabs
    return _bw(kidB, 'Head')                                                                  # the kid
raw = []
for f in range(1, N + 1):
    sc.frame_set(f); raw.append(look_point((f - 1) / FPS, f))
def ease_follow(pts, k):        # two passes of exponential smoothing (stable): ~k frames to settle, eased in and out
    al = 1.0 / max(k, 1.0)
    for _ in range(2):
        out = [pts[0].copy()]
        for p in pts[1:]: out.append(out[-1] + (p - out[-1]) * al)
        pts = out
    return pts
eyeP = ease_follow(raw, 1.6)                    # eyes jump in ~3 frames
headP = [eyeP[max(0, i - 3)] for i in range(N)]
headP = ease_follow(headP, 4.5)                 # head follows 3 frames later over ~10 frames
tE = bpy.data.objects.new('MomEyeTarget', None); tH = bpy.data.objects.new('MomHeadTarget', None)
sc.collection.objects.link(tE); sc.collection.objects.link(tH)
for i in range(N):
    tE.location = eyeP[i]; tE.keyframe_insert('location', frame=i + 1)
    tH.location = headP[i]; tH.keyframe_insert('location', frame=i + 1)
for eb in ('eye.L', 'eye.R'):
    c = mom.pose.bones[eb].constraints.new('DAMPED_TRACK'); c.target = tE; c.track_axis = ('TRACK_' if E_FWD[1] > 0 else 'TRACK_NEGATIVE_') + 'XYZ'[E_FWD[0]]
# head: baked per frame - turn 60 % of the way to the (lagged) target, never more than 35 deg past the mocap, roll kept LEVEL
from mathutils import Quaternion as _Q
NECKC = [mom.pose.bones[n] for n in ('Neck', 'neck02', 'neck03', 'Head') if n in mom.pose.bones]   # the turn is shared by the whole neck (rig limits per bone)
# Rocketbox: the shoulders hang off 'Neck' - turning it would swing both arms (hands off the keys / the kid). Head bones above the shoulders only.
_armpar = {mom.pose.bones[b].parent.name for b in ('LeftShoulder', 'RightShoulder') if b in mom.pose.bones and mom.pose.bones[b].parent}
NECKC = [pb for pb in NECKC if pb.name not in _armpar and not any(c.name in ('LeftShoulder', 'RightShoulder') for c in pb.children_recursive)]
print('GAZE neck bones', [pb.name for pb in NECKC], flush=True)
for pb in NECKC: pb.rotation_mode = 'QUATERNION'
pbH = NECKC[-1]
BAKE = []; BAKE_W = []
for i in range(N):
    f = i + 1; sc.frame_set(f); bpy.context.view_layer.update()
    Mw = mom.matrix_world @ pbH.matrix; R0 = Mw.to_3x3().normalized(); hp = Mw.translation
    z0 = R0.col[H_FWD[0]].normalized() * H_FWD[1]; d = (headP[i] - hp).normalized()
    ang = min(z0.angle(d) * 0.92, math.radians(75))           # the head follows the eyes most of the way (neck turns up to 80 deg)
    ax = z0.cross(d)
    z1 = (_Q(ax.normalized(), ang) @ z0) if ax.length > 1e-6 else z0
    if abs(z1.z) > 0.82:                                   # looking (almost) straight down/up: keep within a real neck's pitch, and the side axis well defined
        hz_ = Vector((z1.x, z1.y, 0.0)); hz_ = hz_.normalized() if hz_.length > 1e-4 else (R0.col[H_FWD[0]] * H_FWD[1]).normalized()
        hz_.z = 0; hz_.normalize(); z1 = (hz_ * math.sqrt(1 - 0.82 ** 2) + Vector((0, 0, math.copysign(0.82, z1.z)))).normalized()
    # shortest turn from where the mocap head points to z1, then a roll about z1 that levels the head (side axis horizontal),
    # the smaller of the two levelling rolls - a proper rotation every frame (no axis sign picking = no flips)
    R1 = z0.rotation_difference(z1).to_matrix() @ R0
    sd = R1.col[H_SIDE].normalized(); tl = Vector((0, 0, 1)).cross(z1)
    if tl.length > 1e-4:
        tl.normalize()
        sp = (sd - z1 * sd.dot(z1)).normalized(); best_ = None
        for tl_ in (tl, -tl):                              # of the two levelling rolls keep the one with the top of the head UP (never upside down)
            rl = math.atan2(z1.dot(sp.cross(tl_)), sp.dot(tl_)); Rc_ = _Q(z1, rl).to_matrix() @ R1
            upz = (Rc_.col[H_UP[0]] * H_UP[1]).z
            if best_ is None or upz > best_[0]: best_ = (upz, Rc_)
        R1 = best_[1]
    qn_ = R1.to_quaternion()
    if BAKE_W:                                             # continuity: a real head turns at most ~7 deg per frame (210 deg/s), never flips
        qp_ = BAKE_W[-1]
        if qp_.dot(qn_) < 0: qn_ = -qn_
        a_ = qp_.rotation_difference(qn_).angle
        if a_ > math.radians(7): qn_ = qp_.slerp(qn_, math.radians(7) / a_)
    BAKE_W.append(qn_.copy())
    Rn = qn_.to_matrix()
    dq = (Rn @ R0.inverted()).to_quaternion()
    part = _Q().slerp(dq, 1.0 / len(NECKC))
    for pb in NECKC:
        M = mom.matrix_world @ pb.matrix
        Mn = (part.to_matrix() @ M.to_3x3().normalized()).to_4x4(); Mn.translation = M.translation
        sc_ = M.to_scale(); Mn = Mn @ Matrix.Diagonal((*sc_, 1.0))
        pb.matrix = mom.matrix_world.inverted() @ Mn
        bpy.context.view_layer.update()
    BAKE.append([pb.rotation_quaternion.copy() for pb in NECKC])
for i, qs in enumerate(BAKE):
    for pb, q in zip(NECKC, qs):
        pb.rotation_quaternion = q; pb.keyframe_insert('rotation_quaternion', frame=i + 1)
# common sense: leaning in over the kid, her face must not go into his (big) head - she tilts her head up just enough
# (chin up, still looking at him), checked against his mesh frame by frame, smoothed, within the neck limit (60 deg up)
_HEADV = {i for i, n in _dom.items() if n == 'Head' or n.startswith('Bip01') or n.startswith('eye')}
_HPL = [list(pl.vertices) for pl in MOM_BODY.data.polygons if all(i in _HEADV for i in pl.vertices)]
def _head_hits(f):
    sc.frame_set(f); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    e = MOM_BODY.evaluated_get(dg); m = e.to_mesh(); V = [MOM_BODY.matrix_world @ v.co for v in m.vertices]; e.to_mesh_clear()
    TK_, _ = _tree_from(kidB_m[0], dg)
    return len(TK_.overlap(_BVH.FromPolygons(V, _HPL)))
def _pitch_up(f, deg):
    sc.frame_set(f); bpy.context.view_layer.update()
    M = mom.matrix_world @ pbH.matrix; R = M.to_3x3().normalized()
    fw = R.col[H_FWD[0]].normalized() * H_FWD[1]; ax = fw.cross(Vector((0, 0, 1)))
    if ax.length < 1e-6: return
    q = _Q(ax.normalized(), math.radians(deg))
    Mn = (q.to_matrix() @ R).to_4x4(); Mn.translation = M.translation; Mn = Mn @ Matrix.Diagonal((*M.to_scale(), 1.0))
    pbH.matrix = mom.matrix_world.inverted() @ Mn; bpy.context.view_layer.update()
# the toddler looks up at her face as he reaches her (eyes on mom - and his hair moves back out of her face)
pbK = kidB.pose.bones['Head']; pbK.rotation_mode = 'QUATERNION'
def _kid_look(f, deg):
    sc.frame_set(f); bpy.context.view_layer.update()
    M = kidB.matrix_world @ pbK.matrix; R = M.to_3x3().normalized()
    fw = (mom.matrix_world @ mom.pose.bones['Head'].head) - M.translation; fw.z = 0
    if fw.length < 1e-6: return
    ax = fw.normalized().cross(Vector((0, 0, 1)))
    Mn = (_Q(ax.normalized(), math.radians(deg)).to_matrix() @ R).to_4x4(); Mn.translation = M.translation
    Mn = Mn @ Matrix.Diagonal((*M.to_scale(), 1.0)); pbK.matrix = kidB.matrix_world.inverted() @ Mn; bpy.context.view_layer.update()
if 'HOLD_R0' in globals():
    f_arr = HOLD_R0 - 30; kneed = {}; kcap = {}
    for f in range(f_arr - 15, N + 1):
        base = 22.0 * smooth(f, f_arr - 15, f_arr + 5)
        sc.frame_set(f); q0 = pbK.rotation_quaternion.copy(); d = base
        _kid_look(f, d)
        while _head_hits(f) and d < 40:
            d += 4; pbK.rotation_quaternion = q0; _kid_look(f, d)
        _lim = False
        while f >= HOLD_C and _arm_in_head(f)[0] and d > 0:      # his head never tips back into her arm round him
            d = max(0.0, d - 4); pbK.rotation_quaternion = q0; _kid_look(f, d); _lim = True
        if _lim: kcap[f] = d
        pbK.rotation_quaternion = q0; bpy.context.view_layer.update(); kneed[f] = d
    fr_ = sorted(kneed); raw_k = np.array([max(kneed.get(g, 0) for g in range(f - 5, f + 6) if g in kneed) for f in fr_])
    sm_k = np.convolve(np.pad(raw_k, 5, mode='edge'), np.ones(11) / 11, mode='valid')
    sm_k = np.convolve(np.pad(sm_k, 5, mode='edge'), np.ones(11) / 11, mode='valid')   # twice: eased in and out (no sudden stop)
    if kcap:                                                        # never above the cap where her arm is (eased into it)
        cap_ = np.array([min(c_ + 2.0 * abs(f - g) for g, c_ in kcap.items()) for f in fr_])   # eased: at most 2 deg a frame
        sm_k = np.minimum(sm_k, cap_)
    for f, d in zip(fr_, sm_k):
        sc.frame_set(f); bpy.context.view_layer.update(); _kid_look(f, float(d)); pbK.keyframe_insert('rotation_quaternion', frame=f)
    print('KID looks up at mom: max deg', round(float(sm_k.max()), 1), flush=True)
if 'HOLD_R0' in globals():
    need = {}
    for f in range(HOLD_R0 - 30, N + 1):
        if _head_hits(f) == 0: continue
        q0 = pbH.rotation_quaternion.copy(); d = 0
        while d < 30:
            d += 5; pbH.rotation_quaternion = q0; _pitch_up(f, d)
            if _head_hits(f) == 0: break
        pbH.rotation_quaternion = q0; bpy.context.view_layer.update(); need[f] = d + 3
    if need:
        fr = list(range(HOLD_R0 - 40, N + 1)); raw_ = np.array([max([need.get(g, 0) for g in range(f - 6, f + 7)]) for f in fr], float)
        sm_ = np.convolve(np.pad(raw_, 6, mode='edge'), np.ones(13) / 13, mode='valid')
        sm_ = np.convolve(np.pad(sm_, 6, mode='edge'), np.ones(13) / 13, mode='valid')   # twice: eased in and out (no sudden stop)
        for f, d in zip(fr, sm_):
            sc.frame_set(f); bpy.context.view_layer.update()
            if d > 0.5: _pitch_up(f, float(d))
            pbH.keyframe_insert('rotation_quaternion', frame=f)
        print('HEAD clear of the kid: frames', len(need), 'max chin-up deg', round(float(sm_.max()), 1),
              'hits after', sum(_head_hits(f) > 0 for f in range(HOLD_R0 - 35, N + 1)), flush=True)
if os.environ.get('GAZEDBG'):
    for f in (75, 140, 228, 262, 320, 450):
        sc.frame_set(f); bpy.context.view_layer.update()
        pb = mom.pose.bones['Head']; m = (mom.matrix_world @ pb.matrix).to_3x3(); hp = mom.matrix_world @ pb.head
        nose = (mom.matrix_world @ mom.pose.bones['eye.L'].head + mom.matrix_world @ mom.pose.bones['eye.R'].head) / 2 - hp
        print('GAZE', f, 'X', [round(v,2) for v in m.col[0]], 'Y', [round(v,2) for v in m.col[1]], 'Z', [round(v,2) for v in m.col[2]], 'eyes-head', [round(v,2) for v in nose], 'tH-head', [round(v,2) for v in (tH.matrix_world.translation - hp)], 'tE', [round(v,2) for v in tE.matrix_world.translation], flush=True)
    sys.stdout.flush(); os._exit(0)
# ------------------------------------------------------------------ lights + camera
S.rim_light((1.4, 1.2, 1.0), from_dir=(0.3, 1, 0.7), power=700)
S.rim_light((2.4, 0.5, 0.6), from_dir=(1, 0.4, 0.6), power=350)
cam = S.camera((3, -1, 1), (2, 0.5, 0.5), 24)
cam.data.sensor_width = 36
def kid_legs(f):
    sc.frame_set(f); return kidA.matrix_world @ kidA.pose.bones['LeftLeg'].head
def mom_pt(f, bone='Spine1', dz=0):
    sc.frame_set(f); return mom.matrix_world @ mom.pose.bones[bone].head + Vector((0, 0, dz))
def croc_pt(f, bone='mune'):
    sc.frame_set(f); return croc.matrix_world @ B[bone].head

# keys: (time, camera location, look-at point, lens)
EYE_HIT = eye_world(F(T_PUNCT))
print("DBG eye", EYE_HIT, "mom hips at hit", mom.matrix_world @ mom.pose.bones["Hips"].head, "rhand", mom.matrix_world @ mom.pose.bones["RightHand"].head, flush=True)
HAND_KEYS = mom_pt(F(T_KEYS), 'RightHand')
# soft white fill on the stabbed eye (it is in the head's shade): fades in/out over ~0.5 s around the stab, no colour tint
_LF = bpy.data.lights.new('EyeFill', 'AREA'); _LF.size = 0.4; _LF.color = (1, 1, 1)
_lfo = bpy.data.objects.new('EyeFill', _LF); sc.collection.objects.link(_lfo)
_lfo.location = EYE_HIT + Vector((0.455, 0.455, 0.28)); _lfo.rotation_euler = (EYE_HIT - _lfo.location).to_track_quat('-Z', 'Y').to_euler()
for _t, _e in ((T_GOUGE - 0.6, 0.0), (T_GOUGE - 0.1, 15.0), (T_PUNCT + 0.6, 15.0), (T_PUNCT + 1.1, 0.0)):
    _LF.energy = _e; _LF.keyframe_insert('energy', frame=F(_t))
KEYS = [
    (0.0,  Vector((3.05, -0.25, 0.62)), Vector((2.35, 0.5, 0.42)), 22),       # tight + low on the kicking legs in the jaws
    (1.25, Vector((3.55, -1.05, 1.05)), Vector((1.95, 0.75, 0.55)), 22),      # pull back: croc + kid, mom running in
    (T_BODY - 0.15, Vector((2.6, -0.95, 1.55)), Vector((1.25, 1.0, 0.65)), 24),   # glide to mom at the croc's back
    (T_MAD + 0.4, Vector((2.15, -0.35, 1.25)), Vector((1.2, 1.05, 0.7)), 28),     # creep in on the pounding
    (T_SHARP - 0.1, None, 'sharp', 28),                                       # glide to mom: face + hand at the pocket
    (T_KEYS + 0.2, None, 'keys', 32),                                          # push in on the keys in her fist (face stays in)
    (T_GOUGE + 0.05, EYE_HIT + Vector((0.70, 0.50, 0.22)), EYE_HIT + Vector((0, 0.0, 0.03)), 36),          # glide round to HER side of the head: the eye she stabs (the far side hides it behind her fist)
    (T_PUNCT + 0.35, EYE_HIT + Vector((0.35, 0.35, 0.03)), EYE_HIT + Vector((0, 0.0, 0.01)), 38),          # push in: the key goes into the eye, clearly in frame
    (T_ONLY - 0.05, EYE_HIT + Vector((0.5, -0.9, 0.55)), EYE_HIT + Vector((-0.4, 0, 0)), 30),  # pull out over the snout
    (T_THICK - 0.1, None, 'back', 26),                                         # line-follow along the armoured back
    (T_SKIN + 0.1, None, 'tail', 24),
    (T_WELCOME + 0.1, None, 'hug_wide', 30),                                  # glide to mom + kid
    (DUR, None, 'hug_close', 38),                                              # slow push-in to the end
]
def resolve(k):
    t, loc, tgt, lens = k
    f = F(t)
    if tgt == 'back':
        c = croc_pt(f, 'hara'); return t, c + Vector((0.9, -2.5, 1.5)), c + Vector((0, 0, 0.2)), lens
    if tgt == 'tail':
        c = croc_pt(f, 'sippo02'); return t, c + Vector((1.2, -2.8, 1.7)), c, lens
    if tgt in ('sharp', 'keys'):
        hd = mom_pt(f, 'Head', 0.08); hn = mom_pt(f, 'RightHand')
        w = 0.5 if tgt == 'sharp' else 0.62
        c = hn * w + hd * (1 - w)
        dv = Vector((0.8, -0.55, 0.12)).normalized()
        return t, c + dv * (1.45 if tgt == 'sharp' else 1.05), c, lens
    if tgt in ('hug_wide', 'hug_close'):
        m = mom_pt(min(f, N), 'Spine1'); kc = Vector((KID_AT.x, KID_AT.y, 0.45))
        mid = (m + kc) / 2; mid.z = 0.62
        side = Vector((fvec.y, -fvec.x, 0)).normalized()
        if side.dot(Vector((0, -1, 0))) < 0: side = -side     # camera on the river side looking up the bank
        dist = 2.6 if tgt == 'hug_wide' else 1.7
        return t, mid + side * dist + Vector((0, 0, 0.55 if tgt == 'hug_wide' else 0.3)), mid, lens
    return t, loc, tgt, lens
KEYS = [resolve(k) for k in KEYS]
for k in KEYS: print('CAM', round(k[0], 2), [round(v, 2) for v in k[1]], [round(v, 2) for v in k[2]], k[3])

def ease(x):   # fast start, soft landing (13.1 easing)
    x = min(max(x, 0), 1); return 1 - (1 - x) ** 3 if x < 1 else 1
def cam_at(t):
    for a, b in zip(KEYS, KEYS[1:]):
        if a[0] <= t <= b[0]:
            u = (t - a[0]) / (b[0] - a[0])
            u = 0.5 - 0.5 * math.cos(math.pi * u) * 1.0 if False else (u * u * (3 - 2 * u)) * 0.35 + ease(u) * 0.65
            loc = a[1].lerp(b[1], u); tgt = a[2].lerp(b[2], u); lens = a[3] + (b[3] - a[3]) * u
            return loc, tgt, lens
    return KEYS[-1][1], KEYS[-1][2], KEYS[-1][3]
prev = None
for f in range(1, N + 1):
    loc, tgt, lens = cam_at((f - 1) / FPS)
    cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler()
    if prev is not None:
        e = cam.rotation_euler; e.make_compatible(prev)
    prev = cam.rotation_euler.copy()
    cam.data.lens = lens
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
    cam.data.keyframe_insert('lens', frame=f)


if os.environ.get('OVLDBG'):
    from mathutils.bvhtree import BVHTree
    def wtree(objs):
        dg = bpy.context.evaluated_depsgraph_get(); vs, fs, own = [], [], []
        for o in objs:
            if o.type != 'MESH' or o.hide_render: continue
            e = o.evaluated_get(dg); m = e.to_mesh(); mw = o.matrix_world; b = len(vs)
            vs += [mw @ v.co for v in m.vertices]
            for p in m.polygons: fs.append([b + i for i in p.vertices]); own.append((o.name, p.center.copy()))
            e.to_mesh_clear()
        return BVHTree.FromPolygons(vs, fs), vs, fs, own
    bones = [b for b in mom.pose.bones if b.bone.use_deform]
    def nearest_bone(p):
        return min(bones, key=lambda b: ((mom.matrix_world @ ((b.head + b.tail) / 2)) - p).length).name
    for f in [int(v) for v in os.environ['OVLDBG'].split(',')]:
        sc.frame_set(f); bpy.context.view_layer.update()
        Tm, vm, fm, om = wtree([o for o in mom_objs if 'hair' not in o.name.lower()])
        Tc, vc, fc, oc = wtree(croc_m)
        Tk, vk, fk, ok = wtree([keys]); TA, vA, fA, oA = wtree(kidA_m)
        from collections import Counter
        cnt = Counter(); 
        for a, b in Tm.overlap(Tc):
            c = sum((vm[i] for i in fm[a]), Vector()) / len(fm[a]); cnt[(om[a][0], nearest_bone(c))] += 1
        print('OVL', f, 'mom-croc', cnt.most_common(6), flush=True)
        if not keys.hide_render:
            cnt = Counter()
            for a, b in Tk.overlap(Tm):
                c = sum((vm[i] for i in fm[b]), Vector()) / len(fm[b]); cnt[nearest_bone(c)] += 1
            print('OVL', f, 'keys-mom', len(Tk.overlap(Tm)), cnt.most_common(6), flush=True)
        if not kidA.hide_render:
            pairs = TA.overlap(Tc)
            kb = [b for b in kidA.pose.bones]
            cnt = Counter()
            for a, b in pairs:
                c = sum((vA[i] for i in fA[a]), Vector()) / len(fA[a])
                cnt[min(kb, key=lambda bb: ((kidA.matrix_world @ ((bb.head + bb.tail) / 2)) - c).length).name] += 1
            print('OVL', f, 'kidA-croc', len(pairs), cnt.most_common(6), flush=True)
    sys.stdout.flush(); os._exit(0)
# ------------------------------------------------------------------ keys drop: let go as her hand opens, fall (gravity), land flat on the mud
def _drop_keys():
    FREL = F_KDROP + 3        # the fingers open first (F_KDROP-1 .. +2), then the keys fall out of the open hand
    kc = keys.constraints[0]
    sc.frame_set(FREL - 1); pa = keys.matrix_world.translation.copy()
    sc.frame_set(FREL + 1); pb = keys.matrix_world.translation.copy()
    sc.frame_set(FREL); bpy.context.view_layer.update()
    Mw = keys.matrix_world.copy(); loc0, q0, s0 = Mw.decompose()
    B0 = keys.matrix_basis.copy()
    kc.influence = 1.0; kc.keyframe_insert('influence', frame=FREL - 1)
    kc.influence = 0.0; kc.keyframe_insert('influence', frame=FREL)
    keys.rotation_mode = 'QUATERNION'
    def put(f, M_):
        keys.matrix_basis = M_
        keys.keyframe_insert('location', frame=f); keys.keyframe_insert('rotation_quaternion', frame=f); keys.keyframe_insert('scale', frame=f)
    put(FREL - 1, B0)
    z_ax = (q0.to_matrix() @ Vector((0, 0, 1)))
    q_flat = (z_ax.rotation_difference(Vector((0, 0, 1 if z_ax.z >= 0 else -1))) @ q0)
    V_ = [v.co for v in keys.data.vertices]
    lowest = min((q_flat.to_matrix() @ Vector((v.x * s0.x, v.y * s0.y, v.z * s0.z))).z for v in V_)
    zf = (0.0 if loc0.y > -0.4 else -0.14 * (-0.4 - loc0.y)) - lowest + 0.0008
    # released as her hand swings down: the keys keep the hand's own velocity (measured), then gravity
    v0 = (pb - pa) * (FPS / 2.0)
    # they leave the open palm (away from it), not through it: a small push straight off the palm
    _hb = mom.pose.bones['RightHand']; _h0 = mom.matrix_world @ _hb.head; _h1 = mom.matrix_world @ _hb.tail
    _ax = (_h1 - _h0).normalized(); _off = loc0 - _h0; _off -= _ax * _off.dot(_ax)
    # which way out of the open hand? measured: try pushes and keep the first whose fall (next 3 frames) touches no part of her
    _MB = {}
    _LATE = list(range(24, N - FREL + 1, 6)) + [N - FREL]
    for k_ in list(range(1, 21)) + _LATE:
        sc.frame_set(FREL + k_); dg_ = bpy.context.evaluated_depsgraph_get(); e_ = MOM_BODY.evaluated_get(dg_); m_ = e_.to_mesh()
        _MB[k_] = _BVH.FromPolygons([MOM_BODY.matrix_world @ v.co for v in m_.vertices], [list(pl.vertices) for pl in m_.polygons]); e_.to_mesh_clear()
    sc.frame_set(FREL); bpy.context.view_layer.update()
    _KV = [v.co.copy() for v in keys.data.vertices]; _KP = [list(pl.vertices) for pl in keys.data.polygons]
    def _hitsfall(vv):
        for k_ in range(1, 21):                                   # the whole fall and where they land (never on her foot / knee)
            t_ = k_ / FPS; L_ = loc0 + vv * t_ + Vector((0, 0, -0.5 * 9.81 * t_ * t_))
            if L_.z < zf: L_ = Vector((L_.x, L_.y, zf))
            Mk_ = Matrix.LocRotScale(L_, q0, s0)
            if _MB[k_].overlap(_BVH.FromPolygons([Mk_ @ c for c in _KV], _KP)): return True
        h_ = max(loc0.z - zf, 0.0); t_ = (vv.z + math.sqrt(vv.z * vv.z + 2 * 9.81 * h_)) / 9.81; L_ = Vector((loc0.x + vv.x * t_, loc0.y + vv.y * t_, zf))   # where they come to rest
        Mk_ = Matrix.LocRotScale(L_, q_flat, s0); KT_ = _BVH.FromPolygons([Mk_ @ c for c in _KV], _KP)
        for k_ in _LATE:                                          # where they lie, for the rest of the video: never under her knee / toes
            if _MB[k_].overlap(KT_): return True
        return False
    _pref = _off.normalized() if _off.length > 1e-4 else Vector((1, 0, 0))
    _cands = [Vector((math.cos(a_), math.sin(a_), 0.0)) for a_ in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
    _cands.sort(key=lambda d_: -d_.dot(_pref))
    _pick = None
    for sp_ in (0.6, 1.0, 1.5):
        for d_ in [_pref] + _cands:
            if not _hitsfall(v0 + d_ * sp_): _pick = d_ * sp_; break
        if _pick is not None: break
    v0 = v0 + (_pick if _pick is not None else _pref * 1.5)
    print('KEYS out of the hand: push', tuple(round(x, 2) for x in (_pick if _pick is not None else _pref * 1.5)), 'clear' if _pick is not None else 'NOT CLEAR', flush=True)
    h0 = max(loc0.z - zf, 0.0)
    t_fall = (v0.z + math.sqrt(v0.z * v0.z + 2 * 9.81 * h0)) / 9.81; nf = max(2, int(math.ceil(t_fall * FPS)))
    for i in range(nf + 1):
        t = min(i / FPS, t_fall); u = t / t_fall if t_fall > 0 else 1.0
        z = loc0.z + v0.z * t - 0.5 * 9.81 * t * t
        put(FREL + i, Matrix.LocRotScale(Vector((loc0.x + v0.x * t, loc0.y + v0.y * t, max(z, zf))), q0.slerp(q_flat, u * u), s0))
    land = Vector((loc0.x + v0.x * t_fall, loc0.y + v0.y * t_fall, zf))
    vh = Vector((v0.x, v0.y, 0.0)); dskid = min(0.06, 0.04 * vh.length); dirh = vh.normalized() if vh.length > 1e-4 else Vector((1, 0, 0))
    for i in range(1, 7):                                          # a short skid on the mud, slowing to a stop
        d = dskid * (1 - (1 - i / 6) ** 2)
        put(FREL + nf + i, Matrix.LocRotScale(land + dirh * d, q_flat, s0))
    print('KEYS release v', tuple(round(x, 2) for x in v0), 'land at', tuple(round(v, 3) for v in land + dirh * dskid), flush=True)
    nf += 6
    for fc in keys.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'CONSTANT' if kp.co[0] <= FREL else 'LINEAR'
    EVENTS['keys_land'] = (FREL + nf - 6 - 1) / FPS; EVENTS['keys_release'] = (FREL - 1) / FPS
    json.dump(EVENTS, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'events.json'), 'w'), indent=1)
    print('KEYS dropped at f', FREL, 'from z', round(loc0.z, 3), 'to', round(zf, 3), 'in', nf, 'frames', flush=True)
    return FREL + nf
F_KLAND = _drop_keys()
# ---- thumbs in the hug: a thumb that still sinks into him swings out off his arm (base joint), the smallest angle that clears,
#      one axis per hand for the whole hug, eased frame to frame - measured on the final pose
def _thumb_fix():
    TVS = {s_: set(i for i, n in _dom.items() if n.startswith(s_ + 'HandThumb')) for s_ in ('Left', 'Right')}
    TPL = {s_: [list(pl.vertices) for pl in MOM_BODY.data.polygons if all(i in TVS[s_] for i in pl.vertices)] for s_ in TVS}
    frs = list(range(HOLD_C, N + 1))
    def hits(f, side):
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        e = MOM_BODY.evaluated_get(dg); m = e.to_mesh(); V = [MOM_BODY.matrix_world @ v.co for v in m.vertices]; e.to_mesh_clear()
        TK_, _ = _tree_from(kidB_m[0], dg)
        return len(TK_.overlap(_BVH.FromPolygons(V, TPL[side])))
    for side in ('Left', 'Right'):
        pb = mom.pose.bones.get(side + 'HandThumb1')
        if pb is None: continue
        bad = []
        for f in frs:
            sc.frame_set(f)
            if hits(f, side): bad.append(f)
        if not bad: print('THUMB', side, 'clear', flush=True); continue
        AX = [Vector(a) for a in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0))]
        def need(f, ax):
            sc.frame_set(f); q0 = pb.rotation_quaternion.copy(); lo, hi = 0.0, 75.0
            pb.rotation_quaternion = Quaternion(ax, math.radians(hi)) @ q0
            if hits(f, side): pb.rotation_quaternion = q0; return None
            for _ in range(5):
                mid = (lo + hi) / 2; pb.rotation_quaternion = Quaternion(ax, math.radians(mid)) @ q0
                if hits(f, side): lo = mid
                else: hi = mid
            pb.rotation_quaternion = q0; return hi
        smp = bad[::max(1, len(bad) // 4)][:5]
        best = None
        for ax in AX:
            r = [need(f, ax) for f in smp]
            if any(x is None for x in r): continue
            if best is None or sum(r) < best[1]: best = (ax, sum(r))
        if best is None: print('THUMB', side, 'no clear axis', bad[:10], flush=True); continue
        ax = best[0]; ang = np.zeros(N + 2)
        for f in bad: ang[f] = (need(f, ax) or 75.0) + 4.0
        sm = ang.copy()
        for k in (1, 2, 3, 4):
            sm = np.maximum(sm, np.roll(ang, k) * (1 - k / 5)); sm = np.maximum(sm, np.roll(ang, -k) * (1 - k / 5))
        sm = np.convolve(np.pad(sm, 2, mode='edge'), np.ones(5) / 5, mode='valid'); sm = np.maximum(sm, ang)
        for f in range(max(1, HOLD_C - 4), N + 1):
            if sm[f] <= 0: continue
            sc.frame_set(f); q0 = pb.rotation_quaternion.copy()
            pb.rotation_quaternion = Quaternion(ax, math.radians(sm[f])) @ q0; pb.keyframe_insert('rotation_quaternion', frame=f, group='grip')
        print('THUMB', side, 'axis', tuple(ax), 'frames', len(bad), 'max deg', round(float(sm.max()), 1), flush=True)
_thumb_fix()
if os.environ.get('SAVE'):
    bpy.ops.wm.save_as_mainfile(filepath=os.environ['SAVE'])
    print('saved', os.environ['SAVE'], flush=True)
# ------------------------------------------------------------------ scripted checks (CLAUDE.md 8 / 10.11)
if os.environ.get('CHECK'):
    import json as _json
    from mathutils.bvhtree import BVHTree
    rep = {}
    resM.M = M2
    for nm, arm, res in (('mom', mom, resM), ('kidB', kidB, rB)):
        try:
            r = mocap.check(arm, res, obstacles=(), every=3, verbose=False)
            rep[nm + '_mocap'] = {k: (v if k == 'slide_cm' else {kk: ((vv[0], round(vv[1], 1), '%d-%d' % (vv[2][0], vv[2][-1])) if isinstance(vv, tuple) else len(vv)) for kk, vv in v.items()} if isinstance(v, dict) else len(v)) for k, v in r.items()}
        except Exception as ex:
            rep[nm + '_mocap'] = 'error %r' % ex
    def floor_z(x, y): return 0.0 if y > -0.4 else -0.14 * (-0.4 - y)
    def pts(objs, step=3):
        dg = bpy.context.evaluated_depsgraph_get(); out = []
        for o in objs:
            if o.type != 'MESH' or o.hide_render: continue
            e = o.evaluated_get(dg); m = e.to_mesh(); mw = o.matrix_world
            out += [mw @ m.vertices[i].co for i in range(0, len(m.vertices), step)]; e.to_mesh_clear()
        return out
    def tree(objs):
        dg = bpy.context.evaluated_depsgraph_get(); vs, fs = [], []
        for o in objs:
            if o.type != 'MESH' or o.hide_render: continue
            e = o.evaluated_get(dg); m = e.to_mesh(); mw = o.matrix_world; b = len(vs)
            vs += [mw @ v.co for v in m.vertices]; fs += [[b + i for i in p.vertices] for p in m.polygons]; e.to_mesh_clear()
        return BVHTree.FromPolygons(vs, fs) if fs else None
    def inside(P, T, tol=0.015, dmax=0.12):
        n = 0; worst = 0
        for p in P:
            loc, nor, _, d = T.find_nearest(p, 0.25)
            if loc is not None and tol < d < dmax and (p - loc).dot(nor) < 0:      # deeper = nearest face is the far side / an inner shell
                n += 1; worst = max(worst, d)
        return n, worst
    rows = []
    def ovl(Ta, Tb):
        return len(Ta.overlap(Tb)) if (Ta and Tb) else 0
    EVERY = int(os.environ.get('EVERY', '2'))
    FVR = KG.finger_vertices(MOM_BODY, 'Right')
    # mesh self-intersection groups on mom (research E3): dominant bone of each vertex
    _vg = {g.index: g.name for g in MOM_BODY.vertex_groups}; GRP = {}
    for v in MOM_BODY.data.vertices:
        if not v.groups: continue
        nm_ = _vg.get(max(v.groups, key=lambda x: x.weight).group, '')
        for gname, pref in (('l_hand', 'LeftHand'), ('r_hand', 'RightHand'), ('l_thigh', 'LeftUpLeg'), ('r_thigh', 'RightUpLeg'),
                            ('l_forearm', 'LeftForeArm'), ('r_forearm', 'RightForeArm'), ('torso', 'Spine')):
            if nm_.startswith(pref): GRP.setdefault(gname, set()).add(v.index)
    SELF_PAIRS = (('l_hand', 'l_thigh'), ('r_hand', 'r_thigh'), ('l_thigh', 'r_thigh'), ('l_forearm', 'torso'), ('r_forearm', 'torso'),
                  ('l_hand', 'r_hand'))
    croc_prev = None; croc_static = []; HK0 = {}
    sc.frame_set(1); rep['heights_m'] = {'mom_rest': 1.70, 'kidB': 0.82}
    for f in range(1, N + 1, EVERY):
        sc.frame_set(f); bpy.context.view_layer.update(); row = {'f': f}
        Tc = tree(croc_m); Tm = tree([o for o in mom_objs if 'hair' not in o.name.lower()])
        Tk = tree(kidB_m); Tkey = tree([keys]); TkA = tree(kidA_m)
        for nm, objs in (('mom', mom_objs), ('kidB', kidB_m)):
            P = pts(objs)
            if not P: continue
            row[nm + '_low_cm'] = round(min(p.z - floor_z(p.x, p.y) for p in P) * 100, 1)
            if Tc: row[nm + '_in_croc'] = inside(P, Tc)
        # triangle overlaps (world space BVH, research: tree.overlap), contact pairs listed separately
        row['ovl_mom_croc'] = ovl(Tm, Tc); row['ovl_kidB_croc'] = ovl(Tk, Tc); row['ovl_kidB_mom'] = ovl(Tk, Tm)
        if row['ovl_mom_croc'] or (row.get('mom_in_croc') or [0])[0]:
            try:
                from collections import Counter as _C
                _dg = bpy.context.evaluated_depsgraph_get(); _cnt = _C()
                for o in mom_objs:
                    e = o.evaluated_get(_dg); m = e.to_mesh(); mw = o.matrix_world
                    for v in list(m.vertices)[::3]:
                        p_ = mw @ v.co; loc, nor, _, d = Tc.find_nearest(p_, 0.25)
                        if loc is not None and 0.015 < d < 0.12 and (p_ - loc).dot(nor) < 0:
                            gb = max(v.groups, key=lambda g: g.weight).group if len(v.groups) else -1
                            _cnt[(o.name[:10], o.vertex_groups[gb].name if gb >= 0 and gb < len(o.vertex_groups) else '?',
                                  min(B, key=lambda pb: ((croc.matrix_world @ ((pb.head + pb.tail) / 2)) - loc).length).name)] += 1
                    e.to_mesh_clear()
                print('MOMxCROC f', f, row['ovl_mom_croc'], _cnt.most_common(4), flush=True)
            except Exception as ex:
                print('MOMxCROC dbg error', ex, flush=True)
        if f >= HOLD_R0:      # the hug: her hands on his arms are the intended contact - check the rest of her body against him
            _hs = {i for i, n in _dom.items() if n.startswith('LeftHand') or n.startswith('RightHand')}
            Tnh, _ = _tree_from(MOM_BODY, bpy.context.evaluated_depsgraph_get(), _hs)
            row['ovl_kidB_mom'] = ovl(Tk, Tnh); row['ovl_kidB_momhands'] = ovl(Tk, Tm) - row['ovl_kidB_mom']
        row['ovl_keys_mom'] = ovl(Tkey, Tm)            # intended contact while held (fist): small numbers = touching
        row['ovl_keys_croc'] = ovl(Tkey, Tc)           # intended only at the stab
        row['ovl_keys_croc_out'] = 0 if f_in - 2 <= f <= f_out + 2 else row['ovl_keys_croc']
        row['ovl_kidA_croc'] = ovl(TkA, Tc)            # legs vs jaws/teeth
        if f <= F(T_PUNCT) and Tc:                     # the jaws HOLD him: upper and lower jaw both on him (owner: no floating in the mouth)
            _dgq = bpy.context.evaluated_depsgraph_get(); _Cv = _tree_from(croc_m[0], _dgq)[1]
            _TU = _BVH.FromPolygons(_Cv, _BITE_PU); _TL = _BVH.FromPolygons(_Cv, _BITE_PL)
            _wq = kidA.matrix_world @ _bite_pose()
            _Pk = [p_ for p_ in pts(kidA_m) if (p_ - _wq).length < 0.13]               # his waist, where the jaws close
            _hq = kidA.matrix_world @ kidA.pose.bones['Hips'].head                  # held, he HANGS: feet well below his hips
            row['kidA_feet_below_hips_cm'] = round(min(_hq.z - (kidA.matrix_world @ kidA.pose.bones[s_ + 'Foot'].head).z for s_ in ('Left', 'Right')) * 100, 1)
            row['kidA_jaw_gap_mm'] = [round(min((_TU.find_nearest(p_, 0.3)[3] or 9) for p_ in _Pk) * 1000, 1),
                                      round(min((_TL.find_nearest(p_, 0.3)[3] or 9) for p_ in _Pk) * 1000, 1)]
        for s_ in ('Left', 'Right'):                   # every blow lands: fist on the croc at the bottom of the stroke
            if f in STRIKE_BOTTOMS.get(s_, []):
                row.setdefault('fist_croc_mm', {})[s_] = round(_fist_gap(s_, f)[0] * 1000, 1); sc.frame_set(f)
        if _SL0 <= f <= _SL1 and Tc:                   # a fist stretched out in the air (no blow, no grip) while she pounds
            for s_ in ('Left', 'Right'):
                _sh = mom.matrix_world @ mom.pose.bones[s_ + 'Arm'].head; _hd = mom.matrix_world @ mom.pose.bones[s_ + 'Hand'].head
                _el = mom.matrix_world @ mom.pose.bones[s_ + 'ForeArm'].head
                _ea = math.degrees((_sh - _el).angle(_hd - _el)) if (_sh - _el).length > 1e-6 and (_hd - _el).length > 1e-6 else 0
                _hz = (mom.matrix_world @ mom.pose.bones['Hips'].head).z
                if _ea > 165 and _hd.z > _hz - 0.15:                                 # research I: straight elbow, arm up/out, nothing there
                    _dd = Tc.find_nearest(_hd, 2.0)[3]
                    if _dd is not None and _dd > 0.05: row.setdefault('fist_air', []).append(s_)
        Pk = pts(kidB_m)
        if Pk and Tm: row['kidB_in_mom'] = inside(Pk, Tm, 0.02)
        Pc = pts(croc_m, 5)
        if Pc and (f - 1) / FPS < T_PUNCT + 0.9:
            row['croc_low_cm'] = round(min(p.z - floor_z(p.x, p.y) for p in Pc) * 100, 1)
        cl = cam.matrix_world.translation
        for nm, T in (('croc', Tc), ('mom', Tm)):
            if T:
                loc, _, _, d = T.find_nearest(cl, 5)
                row['cam_to_' + nm] = round(d, 2) if d is not None else None
        # gaze: eyes on the target, head level (no sideways tilt), head turned towards it
        pe = mom.pose.bones['eye.L']; me = mom.matrix_world @ pe.matrix
        row['eye_err_deg'] = round(math.degrees((me.to_3x3().col[E_FWD[0]].normalized() * E_FWD[1]).angle((tE.matrix_world.translation - me.translation).normalized())), 1)
        mh = (mom.matrix_world @ mom.pose.bones['Head'].matrix).to_3x3()
        _hq = mh.to_quaternion(); row['head_dang_deg'] = round(min(math.degrees(_hq.rotation_difference(globals().get('_HQPREV', _hq)).angle), 360 - math.degrees(_hq.rotation_difference(globals().get('_HQPREV', _hq)).angle)), 1); globals()['_HQPREV'] = _hq   # head turn since the last frame (snaps)
        row['head_roll_deg'] = round(math.degrees(math.asin(max(-1, min(1, mh.col[H_SIDE].normalized().z)))), 1)
        _hf = mh.col[H_FWD[0]].normalized() * H_FWD[1]; _hh = mom.matrix_world @ mom.pose.bones['Head'].head
        # head vs where it is meant to point: the target the eyes jumped to, followed ~0.1 s later (eyes lead, CLAUDE 10.6)
        row['head_err_deg'] = round(math.degrees(_hf.angle((headP[f - 1] - _hh).normalized())), 1)
        row['head_err_raw_deg'] = round(math.degrees(_hf.angle((raw[f - 1] - _hh).normalized())), 1)   # vs the instant target (info)
        # keys held: gap from each finger's skin to the keys (0-3 mm = touching) - UPDATES: hands holding 0-3 mm
        if keys_held(f) and Tkey:
            dg = bpy.context.evaluated_depsgraph_get(); e = MOM_BODY.evaluated_get(dg); m = e.to_mesh(); mw = MOM_BODY.matrix_world
            row['keys_finger_gap_mm'] = {Fg: round(min(Tkey.find_nearest(mw @ m.vertices[i].co, 0.2)[3] or 0.2 for i in ids[::2]) * 1000, 1) for Fg, ids in FVR.items()}
            e.to_mesh_clear()
        # knees on the REAL rig (what renders): signed flexion in the pelvis' sagittal plane, < -8 deg = bent backwards
        _W = lambda b: mom.matrix_world @ mom.pose.bones[b].head
        _fw = (_W('LeftUpLeg') - _W('RightUpLeg')).cross(Vector((0, 0, 1))); _fw.z = 0; _fw.normalize(); _sd_ = _fw.cross(Vector((0, 0, 1)))
        row['knee_deg'] = {}
        for s_ in ('Left', 'Right'):
            u_, v_ = _W(s_ + 'Leg') - _W(s_ + 'UpLeg'), _W(s_ + 'Foot') - _W(s_ + 'Leg')
            row['knee_deg'][s_] = round(math.degrees(math.asin(max(-1, min(1, -u_.cross(v_).dot(_sd_) / (u_.length * v_.length))))), 1)
        # bone positions for the jitter scan (scan_report: frame-to-frame acceleration)
        row['jit'] = {nm + ':' + b: [round(v, 4) for v in (ob.matrix_world @ ob.pose.bones[b].head)] for nm, ob, bs in
                      (('mom', mom, ('Head', 'LeftHand', 'RightHand', 'LeftFoot', 'RightFoot')), ('kidB', kidB, ('Head', 'LeftHand', 'RightHand', 'LeftFoot', 'RightFoot')))
                      for b in bs if b in ob.pose.bones}
        # mom self-intersection (mesh, per body-part group)
        dg = bpy.context.evaluated_depsgraph_get(); e = MOM_BODY.evaluated_get(dg); m = e.to_mesh(); mw = MOM_BODY.matrix_world
        V = [mw @ v.co for v in m.vertices]; PL = [list(pl.vertices) for pl in m.polygons]; e.to_mesh_clear()
        trees = {}
        for g, ids in GRP.items():
            pls = [pl for pl in PL if all(i in ids for i in pl)]
            if pls:
                used = sorted({i for pl in pls for i in pl}); mp = {i: k for k, i in enumerate(used)}
                trees[g] = BVHTree.FromPolygons([V[i] for i in used], [[mp[i] for i in pl] for pl in pls])
        row['self_ovl'] = {a_ + ' x ' + b_: len(trees[a_].overlap(trees[b_])) for a_, b_ in SELF_PAIRS if a_ in trees and b_ in trees}
        # croc never still (research G8): largest bone change since the last frame
        cur = {b.name: b.matrix.copy() for b in croc.pose.bones}; cur['_root'] = croc.matrix_world.copy()
        if croc_prev is not None and EVERY == 1:
            dmax = max((cur[k].translation - croc_prev[k].translation).length * 100 for k in cur)
            amax = max(math.degrees(cur[k].to_quaternion().rotation_difference(croc_prev[k].to_quaternion()).angle) for k in cur)
            row['croc_motion'] = [round(dmax, 3), round(amax, 3)]
            row['croc_nmov'] = sum(1 for k in cur if (cur[k].translation - croc_prev[k].translation).length * 100 > 0.05 or
                                   math.degrees(cur[k].to_quaternion().rotation_difference(croc_prev[k].to_quaternion()).angle) > 0.1)
        croc_prev = cur
        # research F9: her hands on the kid during the hug - fingertip/palm gap, fingers inside him, palm in his arm-bone space (slide)
        if f >= HOLD_C:
            dg = bpy.context.evaluated_depsgraph_get(); TKf, _ = _tree_from(kidB_m[0], dg)
            gap = {}; pen = {}
            e = MOM_BODY.evaluated_get(dg); m = e.to_mesh(); mw = MOM_BODY.matrix_world
            for side in ('Left', 'Right'):
                h = mom.matrix_world @ mom.pose.bones[side + 'Hand'].head; Rb = (mom.matrix_world @ mom.pose.bones[side + 'Hand'].matrix).to_3x3().normalized()
                pp = h + Rb @ Vector(HLOC[side][1]); cap = arm_cap(side)
                gap[side[0] + '_palm'] = round(max(0.0, cap_d(pp, cap)) * 100, 2)
                for Fg in ('Index', 'Middle', 'Ring', 'Pinky', 'Thumb'):
                    dd = [TKf.find_nearest(mw @ m.vertices[vi].co, 0.3)[3] or 0.3 for vi in FVL[side][Fg][::2]]
                    gap[side[0] + '_' + Fg] = round(min(dd) * 100, 2)
                    Vf = [mw @ v.co for v in m.vertices]
                    Tf = BVHTree.FromPolygons(Vf, FPL[side][Fg]) if FPL[side][Fg] else None
                    pen[side[0] + '_' + Fg] = len(TKf.overlap(Tf)) if Tf else 0          # triangles of this finger crossing his mesh
                bn = GRIPLOCK[side][0]
                HK0.setdefault(side, _kb(bn).inverted() @ pp)
                rep.setdefault('hk_slide', {}).setdefault(side, []).append(round((_kb(bn) @ HK0[side] - pp).length * 100, 2))
            e.to_mesh_clear()
            row['hk_gap_cm'] = gap; row['hk_pen_mm'] = pen
        # face: summed shape-key values (research E4: the face must change between beats)
        row['face_sum'] = round(sum(k.value for k in MOM_BODY.data.shape_keys.key_blocks if k.name.startswith('AK_')), 3)
        row['face_max'] = round(max((k.value for k in MOM_BODY.data.shape_keys.key_blocks if k.name.startswith('AK_') and 'Blink' not in k.name), default=0), 3)
        rows.append(row)
    # face timeline at the beats (weights of the face controls keyed on mom)
    rep['face_beat_frames'] = {n: F(t) for t, n in ((0.3, 'fear'), (T_BODY, 'effort'), (5.2, 'worry'), (T_SHARP, 'determined'), (T_GOUGE + 0.1, 'strike'),
                                                   (T_REL + 0.3, 'concern'), (T_WELCOME, 'relief'), (DUR - 0.3, 'smile'))}
    rep['face_beats'] = {'%.2f' % t: n for t, n in ((0.0, 'fear'), (T_BODY, 'effort'), (T_MAD + 0.1, 'effort+worry'), (5.2, 'worry'),
                          (T_SHARP, 'determined'), (T_GOUGE, 'strike'), (T_REL + 0.1, 'concern'), (T_THICK, 'concern->relief'), (T_WELCOME, 'relief smile'))}
    if 'hk_slide' in rep:
        rep['hk_slide_cm'] = {s_: max(v) for s_, v in rep['hk_slide'].items()}; del rep['hk_slide']
    rep['frames'] = rows
    _json.dump(rep, open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'qa_scan.json'), 'w'), indent=1, default=str)
    print('CHECK written', flush=True); sys.stdout.flush(); os._exit(0)

# ------------------------------------------------------------------ render
if os.environ.get('CAMTRY'):      # debug: several camera offsets around the eye at the stab frame
    cam.animation_data_clear(); cam.data.animation_data_clear()
    os.makedirs(OUT, exist_ok=True)
    sc.frame_set(F(T_PUNCT))
    e = eye_world(F(T_PUNCT))
    for i, o in enumerate(os.environ['CAMTRY'].split(';')):
        off = Vector([float(v) for v in o.split(',')])
        cam.location = e + off; cam.rotation_euler = (e + Vector((0, 0, 0.05)) - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 30
        sc.render.filepath = os.path.join(OUT, 'try%d.png' % i); bpy.ops.render.render(write_still=True)
    sys.stdout.flush(); os._exit(0)
if os.environ.get('FACECAM'):     # debug: close-up of mom's face (expression check stills)
    cam.animation_data_clear(); cam.data.animation_data_clear()
    def _fc(scene, *a):
        h = mom.matrix_world @ mom.pose.bones['Head'].head + Vector((0, 0, 0.07))
        fw = (mom.matrix_world @ mom.pose.bones['Head'].matrix).to_3x3().col[2].normalized(); fw.z = 0; fw.normalize()
        cam.location = h + fw * 0.7 + Vector((0, 0, -0.22)); cam.rotation_euler = (h - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 60
    bpy.app.handlers.frame_change_post.append(_fc)
if os.environ.get('HANDCAM'):     # debug: close-up of the right hand + key (grip check stills)
    cam.animation_data_clear(); cam.data.animation_data_clear()
    off = Vector([float(v) for v in os.environ['HANDCAM'].split(',')])
    def _hc(scene, *a):
        h = mom.matrix_world @ mom.pose.bones['RightHand'].head
        cam.location = h + off; cam.rotation_euler = (h - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 50
    bpy.app.handlers.frame_change_post.append(_hc)
os.makedirs(OUT, exist_ok=True)
if os.environ.get('LIST'):
    frames = [int(v) for v in os.environ['LIST'].split(',')]
else:
    f0 = int(argv[1]) if len(argv) > 1 else 1; f1 = int(argv[2]) if len(argv) > 2 else N
    frames = range(f0, f1 + 1)
EXT = 'jpg' if os.environ.get('FMT') == 'JPEG' else 'png'
if EXT == 'jpg':
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 93
for f in frames:
    p = os.path.join(OUT, 'f%04d.%s' % (f, EXT))
    if os.path.exists(p): continue
    sc.frame_set(f)
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    print('frame', f, flush=True)
sys.stdout.flush(); os._exit(0)
