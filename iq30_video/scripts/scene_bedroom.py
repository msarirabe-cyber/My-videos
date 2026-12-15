"""iq30 scene 2, shots 1-3 (bedroom): asleep -> alarm -> sits up scared -> (cut) throws the clock out of the window.
usage: bpy ... scene_bedroom.py -- OUTDIR MODE(raw|ps1) F0 F1 [--check]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math, json, random
import numpy as np
from build import *
import mocap
args = sys.argv[sys.argv.index('--') + 1:]; OUT, MODE, F0, F1 = args[0], args[1], int(args[2]), int(args[3])
FPS = 24
def fr(t): return int(round(t * FPS)) + 1
CUT2, CUT3, END = fr(1.90), fr(4.90), fr(6.70)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = END
B = build_bedroom()
dg = lambda: bpy.context.evaluated_depsgraph_get()
def down(x, y, z=2.0):
    h = sc.ray_cast(dg(), Vector((x, y, z)), Vector((0, 0, -1))); return h[1].z
blo, bhi = B['bed_box']
bed_cy = (blo.y + bhi.y) / 2
mattress = down(-1.4, bed_cy, 1.4); print('MATTRESS', mattress)

def hide_after(objs, f, show_before=True):
    for o in objs:
        for fr_, v in ((1, not show_before), (f, show_before)):
            o.hide_render = v; o.keyframe_insert('hide_render', frame=fr_)
        for fc in o.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
def visible_between(objs, a, b):
    for o in objs:
        for f_, v in ((1, True), (a, False), (b, True)):
            o.hide_render = v; o.keyframe_insert('hide_render', frame=f_)
        for fc in o.animation_data.action.fcurves:
            if fc.data_path == 'hide_render':
                for k in fc.keyframe_points: k.interpolation = 'CONSTANT'

# ---------------- "You" in bed (shots 1-2) ----------------
you, ym, yobj = load_char('you')
HEAD = [b.name for b in you.pose.bones if mocap.canonical(b.name) == 'Head'][0]
HIPS = [b.name for b in you.pose.bones if mocap.canonical(b.name) == 'Hips'][0]
def bed_seq():
    s = mocap.Sequence(fps=FPS)
    s.add('lie_back_get_up', start=0.05, end=1.4, speed=0.5)            # asleep, 2.7 s
    s.add('lie_back_get_up', start=1.5, end=2.6, blend=0.2, hold=1.3)   # jolts awake and sits up
    return s
at = (-1.25, bed_cy); hd = 0.0
HEAD_X = float(os.environ.get('HEAD_X', -1.92))
for it in range(3):
    res = mocap.apply(you, bed_seq(), start_frame=1, at=at, heading=hd, floor_z=mattress, plant_feet=False)
    sc.frame_set(2); h = you.matrix_world @ you.pose.bones[HEAD].head; p = you.matrix_world @ you.pose.bones[HIPS].head
    ang = math.degrees(math.atan2(h.y - p.y, h.x - p.x)); print('LIE it', it, 'dir', ang, 'head', h, 'hips', p)
    if it == 0: hd += 180.0 - ang          # head must point to -X (headboard)
    else: at = (at[0] + (HEAD_X - h.x), at[1] + (bed_cy - 0.2 - (h.y + p.y) / 2))
res_bed = res
sc.frame_set(2); lo_, hi_ = bbox(ym); you.location.z += (mattress + 0.01) - lo_.z; bpy.context.view_layer.update()
sc.frame_set(2); lo_, hi_ = bbox(ym); print('BED lie box', lo_, hi_)
mocap.fix_floor(you, res_bed) if hasattr(mocap, 'fix_floor') else None
# owner 2026-12-02: no shaking while he lies in bed - strong smoothing while asleep, light after
smooth_action(you, 1, CUT3, lambda f: 5.0 if f < fr(2.9) else (2.0 if f < fr(3.1) else 1.5))
upright(you, range(fr(3.3), CUT3 + 1))   # not while lying: 'sideways' is undefined for a lying body and made the head jump
level_head(you, range(fr(3.0), CUT3 + 1), lambda f: min(1.0, max(0.0, ((f - 1) / FPS - 3.0) / 0.35)) * 0.85)
for f in (2, fr(2.95), fr(4.5)):
    sc.frame_set(f); lo, hi = bbox(ym); print('BED body f', f, lo, hi)
import numpy as _np
_P = []
for f in range(1, fr(2.9)):
    sc.frame_set(f); _P.append([_np.array(you.matrix_world @ you.pose.bones[n].head) for n in (HEAD, HIPS)])
_P = _np.array(_P); _a = _np.linalg.norm(_np.diff(_P, 2, axis=0), axis=2) * 1000
print('JITTER mm/frame^2 head max %.2f mean %.2f | hips max %.2f' % (_a[:, 0].max(), _a[:, 0].mean(), _a[:, 1].max()))
if '--jit' in sys.argv: os._exit(0)
faces.key(ym, 1, 'eyes closed'); faces.key(ym, fr(2.95), 'blink'); faces.key(ym, fr(2.95) + 2, 'scared')
faces.key(ym, fr(4.45), 'blink'); faces.key(ym, fr(4.45) + 4, 'scared')
visible_between(yobj, 1, CUT3)

# ---------------- the alarm clock on the nightstand (shots 1-2) ----------------
cr = B['clock_root']; base = cr.location.copy()
rnd = random.Random(3)
for f in range(1, CUT3 + 1):
    t = (f - 1) / FPS
    if t >= 2.06:   # electric buzz: tiny 1 mm vibration
        cr.location = base + Vector((rnd.uniform(-1, 1) * 0.001, rnd.uniform(-1, 1) * 0.001, 0))
    else: cr.location = base
    cr.keyframe_insert('location', frame=f)
segm = bpy.data.materials['clock_seg']; em = segm.node_tree.nodes['Principled BSDF'].inputs['Emission Strength']
for f in range(1, END + 1):
    t = (f - 1) / FPS
    on = t < 2.06 or (int((t - 2.06) / 0.25) % 2 == 0)      # display flashes while ringing
    em.default_value = 2.2 if on else 0.25; em.keyframe_insert('default_value', frame=f)
for fc in segm.node_tree.animation_data.action.fcurves:
    for k in fc.keyframe_points: k.interpolation = 'CONSTANT'
visible_between(B['clock'] + [cr], 1, CUT3)

# ---------------- "You" at the window (shot 3) ----------------
you2, ym2, yobj2 = load_char('you')
W_AT = (0.35, -2.05)
def throw_seq():
    s = mocap.Sequence(fps=FPS); s.add('throw', start=2.3 + float(os.environ.get('TSHIFT', 0.28)), end=4.9); return s
hd2 = 0.0
for it in range(2):
    res2 = mocap.apply(you2, throw_seq(), start_frame=CUT3, at=W_AT, heading=hd2, floor_z=B['floor_z'])
    # which hand throws, and where does it go at release (peak speed)
    hands = {s: [b.name for b in you2.pose.bones if mocap.canonical(b.name) == s + 'Hand'][0] for s in ('Left', 'Right')}
    P = {s: [] for s in hands}
    for f in range(CUT3, CUT3 + int(2.2 * FPS)):
        sc.frame_set(f)
        for s, n in hands.items(): P[s].append(np.array(you2.matrix_world @ you2.pose.bones[n].head))
    sp = {s: np.linalg.norm(np.diff(np.array(v), axis=0), axis=1) * FPS for s, v in P.items()}
    TH = max(sp, key=lambda s: sp[s].max()); ri = int(np.argmax(sp[TH])); REL = CUT3 + ri + 1
    v = (P[TH][ri + 1] - P[TH][ri - 1]) / 2 * FPS
    ang = math.degrees(math.atan2(v[1], v[0])); print('THROW hand', TH, 'release frame', REL, 't', (REL - 1) / FPS, 'vel', v, 'dir', ang)
    hd2 += -90.0 - ang     # throw toward -Y (out of the window)
upright(you2, range(CUT3, END + 1))
faces.key(ym2, 1, 'scared')
visible_between(yobj2, CUT3, 10 ** 6)
HAND = hands[TH]; side = 'R' if TH == 'Right' else 'L'
fingers = [b.name for b in you2.pose.bones if 'Fingers_' + side in b.name and not b.name.endswith('_end')]
print('FINGERS', fingers)

# held clock: a second clock copy parented to the throwing hand until release, then ballistic
hc_r, hc = make_digital_clock('HCLOCK'); body = [o for o in hc if o.name == 'HCLOCK'][0]
sc.frame_set(CUT3)
pb = you2.pose.bones[HAND]; fb = you2.pose.bones[fingers[0]]
def hand_frame():
    W = you2.matrix_world; w = W @ pb.head; f0 = W @ fb.head; f1 = W @ you2.pose.bones[fingers[-1]].tail
    along = (f1 - w).normalized(); side_ax = (W @ pb.matrix).col[0].xyz.normalized()
    nrm = along.cross(side_ax).normalized()
    return w, f0, along, side_ax, nrm
CLAMP = 0.0
def held_matrix():
    w, f0, along, side_ax, nrm = hand_frame()
    # clock lies across the palm: long side along the fingers, back of the clock on the palm (palm side = -nrm)
    x = along; z = -nrm; y = z.cross(x)
    Mrot = Matrix((x, y, z)).transposed().to_4x4()
    c = (w + f0) / 2 - nrm * (0.012 + 0.008)
    return Matrix.Translation(c) @ Mrot
# clock local axes: X long (15 cm), Y thickness (screen faces -Y), Z height -> map X->along, Y->-palm normal... reorder:
FIX = Matrix.Rotation(math.radians(90), 4, 'X')
hc_r.parent = None
mats = {}
for f in range(CUT3, REL + 1):
    sc.frame_set(f); mats[f] = held_matrix() @ FIX
# ballistic after release
p0 = mats[REL].translation.copy(); vel = Vector(v) * 1.1; g = Vector((0, 0, -9.81)); spin = Vector((7.0, 2.0, 1.0))
R0 = mats[REL].to_quaternion()
for f in range(CUT3, END + 1):
    if f <= REL: M = mats[f]
    else:
        t = (f - REL) / FPS; pos = p0 + vel * t + 0.5 * g * t * t
        rot = (Matrix.Rotation(spin.length * t, 4, spin.normalized()) @ R0.to_matrix().to_4x4())
        M = Matrix.Translation(pos) @ rot
    hc_r.matrix_world = M; hc_r.keyframe_insert('location', frame=f); hc_r.rotation_mode = 'QUATERNION'; hc_r.keyframe_insert('rotation_quaternion', frame=f)
visible_between([hc_r] + hc, CUT3, 10 ** 6)
# finger grip until release, then open
for f in range(CUT3, END + 1):
    sc.frame_set(f)
    for n in fingers:
        b = you2.pose.bones[n]; b.rotation_mode = 'XYZ'
        b.rotation_euler = (math.radians(55 if f <= REL else 10), 0, 0) if 'Lower' in n else (math.radians(45 if f <= REL else 8), 0, 0)
        b.keyframe_insert('rotation_euler', frame=f)

# ---------------- cameras (hard cuts) ----------------
cam = camera((0, 0, 0), (0, -1, 0), 28)
def ease(u): u = max(0.0, min(1.0, u)); return 1 - (1 - u) ** 3   # fast start, soft landing
def ss(u): u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)
def put_cam(f, loc, look, lens):
    cam.location = loc; cam.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f); cam.data.keyframe_insert('lens', frame=f)
sc.frame_set(2); head0 = you.matrix_world @ you.pose.bones[HEAD].head
cl_c = sum((bbox(B['clock'])[0], bbox(B['clock'])[1]), Vector()) / 2
cdir = Vector((math.sin(math.radians(115)), -math.cos(math.radians(115)), 0))
for f in range(1, END + 1):
    t = (f - 1) / FPS
    if f < CUT2:      # shot 1: slow push-in from the window side toward him asleep
        u = ease(t / 1.9)
        a, b = head0 + Vector((1.35, 1.5, 0.8)), head0 + Vector((0.8, 0.95, 0.5))
        put_cam(f, a.lerp(b, u), head0 + Vector((0.3, 0.0, -0.12)), 30)
    elif f < CUT3:    # shot 2: on the clock, slide, then crane up to his face
        sc.frame_set(f); hnow = you.matrix_world @ you.pose.bones[HEAD].head
        c0 = cl_c + cdir * 0.42 + Vector((0, 0, 0.07)); c1 = c0 + Vector((0.0, -0.06, 0.0))
        if t < 2.9: put_cam(f, c0.lerp(c1, ss((t - 1.9) / 1.0)), cl_c, 45)
        else:
            u = ease((t - 2.9) / 0.75)
            face_cam = hnow + Vector((0.55, 1.25, 0.05)) + Vector((-0.05, -0.12, 0.0)) * ss((t - 3.65) / 1.25)
            put_cam(f, c1.lerp(face_cam, u), cl_c.lerp(hnow + Vector((0, 0, -0.12)), u), 45 - 10 * u)
    else:             # shot 3: over the shoulder at the window, then follow the clock out
        sc.frame_set(f); hp = you2.matrix_world @ you2.pose.bones[HEAD].head
        cpos = hc_r.matrix_world.translation.copy(); cpos.z = max(cpos.z, 1.05)
        loc = Vector((W_AT[0] + 0.55, W_AT[1] + 1.25, 1.85)) + Vector((0.0, 0.25, 0.05)) * ss((t - 4.9) / 1.8)
        look = (hp + Vector((0, -1.2, -0.2))).lerp(cpos, ss((f - REL) / 8.0)) if f > REL else hp + Vector((0, -1.2, -0.2))
        put_cam(f, loc, look, 30)
if '--side' in sys.argv: cam.animation_data_clear(); cam.data.animation_data_clear()
for d_ in (cam, cam.data):
    if d_.animation_data:
        for fc in d_.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'
# outside: plain morning sky beyond the window
pass   # sky: outside_view() HDRI
json.dump({'release_frame': REL, 'throw_hand': TH, 'cuts': [CUT2, CUT3, END]}, open(OUT + '/bedroom_info.json', 'w'))

if '--check' in sys.argv:
    side = '--side' in sys.argv
    for f in (1, 30, CUT2, fr(2.5), fr(3.3), fr(4.0), CUT3 - 1, CUT3, CUT3 + 6, REL, REL + 6, END - 1):
        sc.frame_set(f)
        if side:
            if f < CUT3: camera((-1.2, 1.2, 1.4), (-1.3, -1.7, 0.8), 18)
            else: camera((2.2, -1.0, 1.5), (0.3, -2.3, 1.1), 22)
        render(f'{OUT}/chk_{f:03d}.png', 480, 270, 8)
    os._exit(0)
if MODE == 'ps1':
    ps1.textures(B['vis'], 128); ps1.decimate(B['vis'], 0.5); ps1.wobble(B['vis'] + B['bed'] + B['ns'])
    ps1.textures(B['bed'] + B['ns'], 128)
STEP = int(os.environ.get('STEP', 1))
IW = int(os.environ.get('IW', 480)); OW = int(os.environ.get('OW', 960))
for f in ([int(x) for x in os.environ['FRAMES'].split(',')] if os.environ.get('FRAMES') else range(F0, F1 + 1, STEP)):
    if os.path.exists(f'{OUT}/ps1_{f:04d}.png'): continue
    sc.frame_set(f)
    if MODE == 'raw': render(f'{OUT}/raw_{f:04d}.png', 960, 540, 16)
    else:
        render(f'{OUT}/lo_{f:04d}.png', IW, IW * 9 // 16, 8); ps1.post(f'{OUT}/lo_{f:04d}.png', f'{OUT}/ps1_{f:04d}.png', (OW, OW * 9 // 16))
os._exit(0)
