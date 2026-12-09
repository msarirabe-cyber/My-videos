"""SHOT 1 (f1-78, 0.00-3.25 s) FOCUS: the New Yorker's face. NYC sidewalk; fast-then-easing push-in from chest (heart tee)
to his face; neutral -> EVIL GRIN on "New Yorker" (f42); teeth SNAP f60-62. Taxi drives by behind him."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nylib import *
import sets34
MODE = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'blend'
F0, F1 = SHOTS[1]; OUT = X + '/shot1'
sc = new_scene(F0, F1)
st = sets34.build_street(seed=3)
set_objs = st['ground'] + st['buildings'] + st['apt']
ps1x = []
# the New Yorker on the left sidewalk, near the curb, facing the camera (-X, toward the buildings)
AT = (-4.3, 12.0)
arm, ms, ex, res = person('newyorker', [dict(clip='idle_standing', start=0.3, end=4.0, speed=0.7)], F0, AT, -90, floor_z=sets34.CURB_H)
# owner 2026-12-09: mouth open for the first second of the video (output starts at picture frame 7 -> 7..30)
face_key(ms, F0, 'talk'); face_key(ms, 31, 'neutral')
faces.blinks(ms, F0, F_NEWYORKER - 6, skip=[(F0, 31)]) if hasattr(faces, 'blinks') else None
face_key(ms, F_NEWYORKER, 'evil grin')
face_key(ms, 60, 'neutral'); face_key(ms, 63, 'evil grin')       # teeth snap (jaws shut 3 frames)
# head/eye point
build.level_head(arm, range(F0, F1 + 1))
sc.frame_set(F0); hb = [b for b in arm.pose.bones if mocap.canonical(b.name) == 'Head'][0]
HEAD = (arm.matrix_world @ hb.head) * 0.55 + (arm.matrix_world @ hb.tail) * 0.45
# taxi: yellow coupe on the near lane, driving along +Y behind him; a parked car further on
taxi = build34.load_car('coupe2', 'TAXI', color=(1.0, 0.78, 0.06), loc=(1.75, -4.0, 0.0), heading=0.0)
for f, y in ((F0, 6.0), (F1, 26.0)):
    taxi.location.y = y; taxi.keyframe_insert('location', frame=f)
for fc in taxi.animation_data.action.fcurves:
    for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'
car2 = build34.load_car('wagon', 'CAR2', color=(0.35, 0.45, 0.6), loc=(-2.6, 26.0, 0.0), heading=0.0)
others = [taxi, car2]
# light: bright daylight + rim light behind him
world((0.62, 0.72, 0.9), 1.0); sun((48, 0, 120), 3.4, (1.0, 0.95, 0.86))
rim = bpy.data.objects.new('RIM', bpy.data.lights.new('RIM', 'AREA')); sc.collection.objects.link(rim)
rim.data.energy = 120; rim.data.size = 1.5; rim.location = (AT[0] + 1.5, AT[1] + 1.2, 2.6)
rim.rotation_euler = (Vector(HEAD) - rim.location).to_track_quat('-Z', 'Y').to_euler()
# camera: starts at chest/medium (heart tee in frame), push in fast then easing to the face, slightly low
def cam(f):
    u = ease_out((f - F0) / 52.0, 2.6); v = (f - F0) / (F1 - F0)
    face = Vector(HEAD) + Vector((-0.02, 0, 0.06))
    chest = Vector(HEAD) + Vector((0, 0, -0.26))
    look = chest.lerp(face, u)
    d = 1.45 + (0.6 - 1.45) * u - 0.06 * v
    side = 0.25 - 0.12 * v
    pos = Vector((HEAD.x - d, HEAD.y + side, HEAD.z - 0.12 - 0.02 * u))
    lens = 32 + 10 * u
    return pos, look, lens
build.look_at(arm, range(F0, F1 + 1), lambda f: cam(f)[0], lambda f: 1.0, max_pitch=20)
# second pass: follow the actual face position (smoothed) so the face stays centred
FACE = []
for f in range(F0, F1 + 1):
    sc.frame_set(f); FACE.append(np.array((arm.matrix_world @ hb.head) * 0.55 + (arm.matrix_world @ hb.tail) * 0.45))
FACE = mocap.smooth(np.array(FACE), 4.0)
def cam2(f):
    pos, look, lens = cam(f); off = Vector(FACE[f - F0]) - Vector(HEAD)
    return pos + off * 0.9, look + off, lens
make_cam(cam2, F0, F1)
if MODE == 'blend':
    sc.frame_start, sc.frame_end = F0, F1; bpy.ops.wm.save_as_mainfile(filepath=OUT + '.blend')
else:
    build.ps1_apply([o for o in set_objs if o.type == 'MESH'], 128, 0.5)
    ps1.textures(others, 32); ps1.wobble(others + ms, 0.006)
    fl = None if MODE == 'final' else [int(x) for x in MODE.split(',')]
    render_frames(OUT, F0, F1, samples=16, frames=fl)
os._exit(0)
