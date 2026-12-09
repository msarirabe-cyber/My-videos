"""SHOTS 5+6 (beach). 5: f187-227 FOCUS the subscribe guy - blond man in a suit, waist-deep, smiling, talking; on
"subscri" the red SUBSCRIBE button pops up beside him; slow pull-back reveals a fin rising behind him at the end.
6: f228-267 FOCUS the swallow - low at the waterline: the shark bursts out behind him, mouth wide, swallows him whole
(face flips to scream for the last 4 frames before), the button falls into the water, the shark crashes back down,
big splash toward the lens. Ends still moving."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nylib import *
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['5', 'blend']
SHOT, MODE = int(args[0]), args[1]
F0, F1 = SHOTS[SHOT]; FA, FB = SHOTS[5][0], SHOTS[6][1]; OUT = X + '/shot%d' % SHOT
sc = new_scene(F0, F1)
env = beach_set(seed=3)
# --- the blond man, waist-deep, facing the camera side (-Y), talking (mocap: talk_explain)
arm, ms, ex, res = person('blond', [dict(clip='talk_explain', start=1.0, end=6.0)], FA, (0.0, 0.0), 30, floor_z=0.0)
smooth_arm(arm, 2.0, strong=8.0)   # filter mocap jitter (hands are under water; keep them calm)
build.level_head(arm, range(FA, FB + 1))
tie = tie_on_chest(arm, ms, FA)
CAMP = Vector((0.3, -3.0, 1.5))
#build.look_at(arm, range(FA, FB + 1), lambda f: CAMP, lambda f: 1.0, max_pitch=15)
face_key(ms, FA, 'smile')
# talking mouth on the words (7.78-9.18 s): smile <-> big grin flaps
words = [(7.78, 7.92), (7.92, 8.02), (8.02, 8.30), (8.30, 8.48), (8.48, 8.66), (8.66, 8.90), (8.90, 9.40)]
for a, b in words:
    face_key(ms, fr(a), 'big grin'); face_key(ms, max(fr(a) + 2, fr(b) - 1), 'smile')
F_GULP = 247
face_key(ms, F_GULP - 4, 'scream')
hb = [b for b in arm.pose.bones if mocap.canonical(b.name) == 'Head'][0]
sc.frame_set(FA); HEAD = arm.matrix_world @ hb.head
# --- subscribe button: pops beside him (screen right) on "subscri", falls into the water in shot 6
btn, bparts = subscribe_button()
BP = Vector((0.85, -0.3, 1.5)); btn.rotation_euler = (0, 0, math.radians(8))
for f, s_ in ((FA, 0.0), (F_SUBSCRI - 1, 0.0), (F_SUBSCRI + 2, 0.9), (F_SUBSCRI + 4, 0.74), (F_SUBSCRI + 6, 0.78)):
    btn.scale = (s_, s_, s_); btn.keyframe_insert('scale', frame=f)
btn.location = BP; btn.keyframe_insert('location', frame=FA)
F_DROP = 241
btn.keyframe_insert('location', frame=F_DROP); btn.keyframe_insert('rotation_euler', frame=F_DROP)
for f in range(F_DROP + 1, FB + 1):
    t = (f - F_DROP) / FPS; z = BP.z - 0.5 * 9.81 * t * t
    btn.location = (BP.x + 0.25 * t, BP.y, max(z, SEA_Z - 0.6)); btn.rotation_euler = (math.radians(-70 * t), math.radians(30 * t), math.radians(8))
    btn.keyframe_insert('location', frame=f); btn.keyframe_insert('rotation_euler', frame=f)
    if z < SEA_Z - 0.6: break
F_BTN_SPLASH = F_DROP + int(FPS * math.sqrt(2 * (BP.z - SEA_Z) / 9.81))
# --- the shark (7.5 m)
shk, sms = load_shark('SHARK', 7.5)
sw = masked_action('Shark Swim', drop=('Main Control',)).name
att = masked_action('AttackJumpNotMoving', drop=('Main Control',)).name
# shot 5: swims toward him under water, the dorsal fin rises through the surface at the end
# shot 6: attack: mouth opens (action 1-45) f230-244, gulp shut (45-50) f244-247, then hold closed
shark_clips(shk, [(sw, FA, 1, 80, 1.0, 0), (att, 229, 1, 45, 45 / 15.0, 2), (att, 244, 45, 50, 5 / 3.0, 0)])
# mouth point in the shark's local frame (upper jaw tip), measured at rest placement
shk.location = (0, 0, 0); shk.rotation_euler = (0, 0, 0); sc.frame_set(244); bpy.context.view_layer.update()
MOUTH = shk.matrix_world.inverted() @ ((shk.matrix_world @ shk.pose.bones['Upper Jaw'].tail + shk.matrix_world @ shk.pose.bones['Lower Jaw'].tail) / 2)
print('MOUTH local', MOUTH)
def place(f, M, pitch):
    R = Euler((math.radians(pitch), 0, 0)).to_matrix()
    shk.location = Vector(M) - R @ (MOUTH * 1.0) * 1.0 if False else Vector(M) - (R @ (Matrix.Diagonal(shk.scale) @ MOUTH))
    shk.rotation_euler = (math.radians(pitch), 0, 0)
    shk.keyframe_insert('location', frame=f); shk.keyframe_insert('rotation_euler', frame=f)
# key path of the mouth (world) + pitch (+ = nose down)
KEYS = [(FA, (-3.6, 16.0, -1.6), 0), (215, (-3.2, 9.5, -1.45), 0), (227, (-2.8, 7.0, -0.6), -5),
        (229, (0, 4.4, -0.4), -55), (233, (0, 2.6, 1.6), -48), (238, (0, 1.2, 3.0), -15), (242, (0, 0.35, 2.75), 30),
        (245, (0, 0.0, 1.45), 62), (247, (0, -0.05, 0.95), 70), (251, (0, -0.9, 0.35), 55), (255, (0, -1.9, -0.6), 40),
        (260, (0, -2.7, -1.8), 28), (FB, (0, -3.3, -2.8), 22)]
import bisect
kf = [k[0] for k in KEYS]
def path(f):
    i = max(0, min(len(KEYS) - 2, bisect.bisect_right(kf, f) - 1)); a, b = KEYS[i], KEYS[i + 1]
    u = (f - a[0]) / (b[0] - a[0]); u = u * u * (3 - 2 * u) if i > 2 else u
    return Vector(a[1]).lerp(Vector(b[1]), u), a[2] + (b[2] - a[2]) * u
for f in range(FA, FB + 1):
    M, p = path(f); place(f, M, p)
for fc in shk.animation_data.action.fcurves:
    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
# --- he is swallowed whole: gone once the jaws are shut around him (F_GULP); nothing of him after that
for o in ms + [tie]:
    o.hide_render = False; o.keyframe_insert('hide_render', frame=FA); o.hide_render = True; o.keyframe_insert('hide_render', frame=F_GULP - 1)   # gone the frame the jaws close over his chest
# --- water: breach burst, drips off the shark, button splash, crash splash toward the lens, foam
rng = np.random.default_rng(7); specs = []
for i in range(90):   # breach behind him
    a = rng.uniform(0, 6.28); sp = rng.uniform(1.5, 5.0)
    specs.append((229 + int(rng.integers(0, 4)), (rng.uniform(-0.6, 0.6), 4.2 + rng.uniform(-0.5, 0.5), SEA_Z), (math.cos(a) * sp * 0.5, math.sin(a) * sp * 0.5, rng.uniform(1.5, 3.0)), rng.uniform(0.02, 0.045), 40))
for i in range(18):   # drips falling off the shark body (not near his head) while it is out of the water
    f = int(rng.integers(233, 250)); sc.frame_set(f)
    p = shk.matrix_world @ shk.pose.bones[str(rng.choice(['Spine 2', 'Spine 1']))].head + Vector((rng.uniform(-0.5, 0.5), 0, -0.3))
    specs.append((f, tuple(p), (0, 0, -0.5), rng.uniform(0.02, 0.04), 30))
for i in range(130):   # crash: spray flying up out of the splash crown (no drops toward the lens)
    a = rng.uniform(0, 6.28); sp = rng.uniform(0.4, 1.4)
    specs.append((250 + int(rng.integers(0, 6)), (rng.uniform(-0.8, 0.8), -0.6 + rng.uniform(-0.5, 0.5), SEA_Z), (math.cos(a) * sp, math.sin(a) * sp * 0.5 + 0.3, rng.uniform(2.5, 4.8)), rng.uniform(0.03, 0.07), 36))
for i in range(14):   # button hits the water
    a = rng.uniform(0, 6.28); specs.append((F_BTN_SPLASH, (BP.x + 0.1, BP.y, SEA_Z), (math.cos(a) * 0.8, math.sin(a) * 0.8, rng.uniform(1.5, 2.8)), 0.025, 20))
dr = drops('DROP', specs)
crowns = [splash_crown('CROWN_C', 249, (0, -0.2), 0.45, 1.05, 1.0, 18), splash_crown('CROWN_T', 256, (0, 1.2), 0.3, 0.7, 0.6, 12)]
foams = [foam_ring('FOAM_B', 229, (0, 4.2), 0.4, 2.6, 30), foam_ring('FOAM_C', 250, (0, -0.9), 0.5, 3.2, 17), foam_ring('FOAM_K', F_BTN_SPLASH, (BP.x + 0.1, BP.y), 0.1, 0.6, 15)]
sc['swallow'] = json.dumps([[arm.name, 241, F_GULP - 1]])
# --- light: bright day + rim behind him
rim = bpy.data.objects.new('RIM', bpy.data.lights.new('RIM', 'AREA')); sc.collection.objects.link(rim)
rim.data.energy = 220; rim.data.size = 2; rim.location = (0.8, 2.5, 2.8); rim.visible_glossy = False
rim.rotation_euler = (Vector(HEAD) - rim.location).to_track_quat('-Z', 'Y').to_euler()
# --- cameras
if SHOT == 5:
    def cam(f):
        u = ease_out((f - F0) / (F1 - F0), 1.6)
        d = 1.5 + 1.7 * u
        look = Vector(HEAD) + Vector((0.55 * u, 0, -0.12 - 0.15 * u))
        return Vector((0.25 + 0.2 * u, -d, HEAD.z - 0.05 - 0.2 * u)), look, 35.0 - 3 * u
else:
    SH = []
    for f in range(F0, F1 + 1):
        sc.frame_set(f); SH.append(np.array(shk.matrix_world @ shk.pose.bones['Head'].head))
    SH = mocap.smooth(np.array(SH), 2.0)
    def cam(f):
        i = f - F0; v = (f - F0) / (F1 - F0)
        tgt = Vector(SH[i]); hz = Vector((0, 0.2, 1.5))
        w = ease(min(1, i / 8)) * (1 - ease((f - 249) / 8.0))
        look = hz.lerp(Vector((tgt.x, tgt.y, max(tgt.z, 1.0))), 0.6 * w)
        roll = 10 * math.sin(math.pi * min(1, i / 30))
        look = Vector((0, 0.1, 1.45)).lerp(Vector((tgt.x, tgt.y, max(tgt.z, 1.2))), 0.55 * w)
        return Vector((0.35, -2.9 - 0.6 * v, SEA_Z + 0.2)), look, 19.0, roll
make_cam(cam, F0, F1)
if MODE == 'blend':
    sc.frame_start, sc.frame_end = F0, F1; bpy.ops.wm.save_as_mainfile(filepath=OUT + '.blend')
else:
    ps1.textures([o for o in env if o.type == 'MESH'], 128)
    ps1.textures(dr + foams, 32); ps1.wobble(ms + bparts, 0.006)   # button face is already pixel art (nearest)
    fl = None if MODE == 'final' else [int(x) for x in MODE.split(',')]
    render_frames(OUT, F0, F1, samples=16, frames=fl)
os._exit(0)
