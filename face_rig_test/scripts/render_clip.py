"""3-second clip: CMU idle mocap -> shocked face on the beat (1.3 s) -> back to neutral.
Renders 720x1280 PNG frames (upscaled to 1080x1920 by ffmpeg afterwards).  CHAR=char_a|char_b"""
import bpy, sys, os, math, importlib, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import look
from mathutils import Vector, Quaternion
CH = os.environ.get('CHAR', 'char_a'); ch = importlib.import_module(CH)
R = float(os.environ.get('RES', '0.6667')); SAMPLES = int(os.environ.get('SAMPLES', '16'))
FR = os.environ.get('FRAMES')
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'outputs', {'char_a': 'A_makehuman', 'char_b': 'B_coolman'}[CH], 'clip_frames')
os.makedirs(OUT, exist_ok=True)
ch.load(); mocap, res = ch.apply_mocap()
sc = bpy.context.scene; sc.frame_start, sc.frame_end = 1, 90
look.render_settings(int(1080 * R), int(1920 * R), SAMPLES); look.stage(); look.lights((0, 0, 1.45))
# ---- face track (beat = frame 40) ----
# mocap keys every bone on every frame; drop those keys on the face bones so the expression keys rule
FACE = {'jaw', 'eye.L', 'eye.R'} | {b.name for b in ch.rig.pose.bones if b.name.startswith('lid_pivot')}
if CH == 'char_b': FACE |= set(k for e in ch.EXPR.values() for k in e[0])
_act = ch.rig.animation_data.action
for fc in list(_act.fcurves):
    if '"' in fc.data_path and fc.data_path.split('"')[1] in FACE: _act.fcurves.remove(fc)
ch.key_mix(1, {'neutral': 1})
ch.key_mix(11, {'neutral': 1}); ch.key_mix(13, {'blink': 1}); ch.key_mix(15, {'blink': 1}); ch.key_mix(18, {'neutral': 1})
ch.key_mix(36, {'neutral': 1})
ch.key_mix(41, {'shocked': 1.0})          # eyes/brows/jaw snap open in 5 frames
ch.key_mix(44, {'shocked': 1.05})
ch.key_mix(64, {'shocked': 0.95})          # hold ~0.8 s
ch.key_mix(76, {'neutral': 1})             # ease back to neutral
ch.key_mix(80, {'neutral': 1}); ch.key_mix(82, {'blink': 1}); ch.key_mix(85, {'neutral': 1})
ch.key_mix(90, {'neutral': 1})
# ---- head pulls back a little with the shock (small head move on top of the mocap) ----
hb = ch.head_bone(); act = ch.rig.animation_data.action
dp = f'pose.bones["{hb.name}"].rotation_quaternion'
fcs = [act.fcurves.find(dp, index=i) for i in range(4)]
def head_back(deg):
    # find the sign that tips the head back (+y) for this rig
    q0 = hb.rotation_quaternion.copy()
    return Quaternion(Vector((1, 0, 0)), math.radians(deg))
sc.frame_set(40); t0 = (ch.rig.matrix_world @ hb.tail).y
hb.rotation_quaternion = hb.rotation_quaternion @ Quaternion(Vector((1, 0, 0)), math.radians(5)); bpy.context.view_layer.update()
sign = 1 if (ch.rig.matrix_world @ hb.tail).y > t0 else -1
def env(f):
    if f <= 36 or f >= 78: return 0.0
    if f < 42: x = (f - 36) / 6; return x * x * (3 - 2 * x)
    if f <= 62: return 1.0
    x = (78 - f) / 16; return x * x * (3 - 2 * x)
if all(fcs):
    vals = {f: Quaternion([fc.evaluate(f) for fc in fcs]) for f in range(1, 91)}
    for f in range(37, 78):
        q = vals[f] @ Quaternion(Vector((1, 0, 0)), math.radians(6 * sign * env(f)))
        for i, fc in enumerate(fcs): fc.keyframe_points.insert(f, q[i], options={'FAST'})
    for fc in fcs: fc.update()
# ---- camera: chest-up, slow push, quicker push on the beat; follows the (smoothed) face ----
cam = look.camera((0, -1, 1.5), (0, 0, 1.5), lens=35)
E_, F_, U_, S_ = [], [], [], []
for f in range(1, 91):
    sc.frame_set(f); e, fw, up, side = ch.face_frame()
    E_.append(np.array(e)); F_.append(np.array(fw))
E_ = np.array(E_); F_ = np.array(F_)
def smooth(a, s=6):
    k = np.exp(-0.5 * (np.arange(-3 * s, 3 * s + 1) / s) ** 2); k /= k.sum()
    p = np.pad(a, ((3 * s, 3 * s), (0, 0)), mode='edge')
    return np.stack([np.convolve(p[:, i], k, mode='valid') for i in range(a.shape[1])], 1)
Es = smooth(E_, 8); Fs = smooth(F_, 12); Fs[:, 2] = 0; Fs /= np.linalg.norm(Fs, axis=1)[:, None]
def ease(x): x = min(1, max(0, x)); return x * x * (3 - 2 * x)
for i, f in enumerate(range(1, 91)):
    t = f
    d = 0.82 - 0.10 * ease((t - 1) / 38) - 0.20 * ease((t - 38) / 12) - 0.05 * ease((t - 50) / 40)
    sidev = np.cross(Fs[i], [0, 0, 1]); sidev /= np.linalg.norm(sidev)
    tgt = Es[i] + np.array([0, 0, -0.075 + 0.04 * ease((t - 38) / 12)])
    pos = tgt + Fs[i] * d + sidev * (0.18 * d) + np.array([0, 0, 0.02])
    look.aim(cam, Vector(pos), Vector(tgt))
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, '..', 'clip_scene.blend'))
frames = range(1, 91) if not FR else [int(x) for x in FR.split(',')]
for f in frames:
    sc.frame_set(f); sc.render.filepath = os.path.join(OUT, f'{f:04d}.png'); bpy.ops.render.render(write_still=True)
print('DONE')
