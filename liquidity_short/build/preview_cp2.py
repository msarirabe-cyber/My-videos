"""Checkpoint 2 preview: first 6 s (frames 1-180 @30fps), tiny resolution.
python -I preview_cp2.py <assets dir> <frames out dir> <res_x> <res_y> <samples>
Timings from Whisper (words.json):
  A  0.00-2.10  "This rich dude owns a mansion,"            sky dive -> rich dude at the door, arms spread
  B1 2.10-3.80  "but he isn't really rich."                 orbit/push-in, proud pose freezes -> shrug
  B2 3.80-5.20  "You see, if he walks into a store"         street tracking shot, he walks to the pet shop
  B3 5.20-6.60  "to buy a pigeon,"                          inside: pigeon cage in front, door opens (bell), he walks in
"""
import sys, os, math, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy
from mathutils import Vector
import liq_scene as L, liq_assets as LA
import mocap, scene_utils as su

A, OUT, RX, RY, SPP = sys.argv[-5], sys.argv[-4], int(sys.argv[-3]), int(sys.argv[-2]), int(sys.argv[-1])
os.makedirs(OUT, exist_ok=True)
FPS = 30
F = lambda t: int(round(t * FPS)) + 1          # seconds -> frame

su.clear()
scn = bpy.context.scene
scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = SPP; scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = RX, RY
scn.render.fps = FPS; scn.render.use_motion_blur = False
scn.render.use_persistent_data = True
scn.render.use_simplify = True; scn.render.simplify_subdivision_render = 0
scn.cycles.texture_limit_render = '512'
scn.cycles.max_bounces = 4
scn.view_settings.view_transform = 'AgX'; scn.view_settings.look = 'AgX - Medium High Contrast'; scn.view_settings.exposure = -0.35
scn.frame_start, scn.frame_end = 1, 180

LA.set_root(A)
LA.world_hdri(0.9)
L.build_mansion()
L.for_sale_sign()
shop = L.build_petshop()
S = L.SHOP
DOOR = S + Vector((2.9, -4.0, 0))

# ---------------------------------------------------------------- characters (mocap only)
# rich dude #1: on the porch at the mansion door (porch top z = 1.2)
r1, arm1, m1 = L.load_character(os.path.join(A, 'rich'), 1.82, (0, -1.7, 1.2), 'RichMansion')
L.dress_rich(arm1, m1)
seq = mocap.Sequence(FPS)
seq.add('cheer', start=2.7, end=3.95, speed=0.5)                # arms rise and spread wide by the time the camera lands (0 - 2.1 s)
seq.add('shrug', start=0.15, end=1.7, blend=0.4, hold=0.6)      # pride drains: palms-up shrug (2.1 - 3.8 s)
res1 = mocap.apply(arm1, seq, start_frame=1, at=(0, -1.7), heading=0, floor_z=1.2)

# rich dude #2: on the street, walks across the sidewalk to the shop door and in (steady CMU walk)
START2 = Vector((DOOR.x - 2.2, -8.6, 0))
r2, arm2, m2 = L.load_character(os.path.join(A, 'rich'), 1.82, (0, 0, 0), 'RichStreet')
L.dress_rich(arm2, m2)
seq2 = mocap.Sequence(FPS)
seq2.add('walk_basic', start=0.0, end=3.9, speed=1.2)
seq2.add('walk_basic', start=0.3, end=3.9, blend=0.4, speed=1.2)
res2 = mocap.apply(arm2, seq2, start_frame=F(1.4), at=(0, 0), heading=0)   # walks toward -Y from the origin
# turn the whole (foot-planted) motion so it heads for the shop door, then move it to the start point
d = (DOOR + Vector((0, 1.0, 0))) - START2
phi = math.atan2(d.x, -d.y)
from mathutils import Quaternion
qz = Quaternion((0, 0, 1), phi)
r2.rotation_mode = 'QUATERNION'
r2.rotation_quaternion = qz @ r2.rotation_quaternion
r2.location = START2 + qz @ Vector(r2.location)
bpy.context.view_layer.update()
_hb = arm2.pose.bones[L.bone_name(arm2, 'Hips')]
for _f in (115, 140, 156, 169, 180):
    scn.frame_set(_f); print('HIPS', _f, [round(v, 2) for v in arm2.matrix_world @ _hb.head], 'door', [round(v,2) for v in DOOR])

# ---------------------------------------------------------------- pigeon (repo model, small real movements)
cage = shop['cage']
cz = cage.matrix_world.translation + Vector((0, 0, cage['floor_z']))
prig, pig, PH = L.load_pigeon(os.path.join(A, 'pigeon_rc'), 0.27, cz, heading_deg=-35)
hb, nb = prig.pose.bones['head'], prig.pose.bones['neck']
for f in range(1, 181, 3):
    t = (f - 1) / FPS
    bob = 0.18 * max(0.0, math.sin(2 * math.pi * 1.6 * t)) ** 3          # quick pecking-style head bob
    tilt = math.radians(28) * min(1, max(0, (t - 5.7) / 0.25))           # tilts its head on "pigeon"
    nb.rotation_euler = (bob, 0, 0); nb.keyframe_insert('rotation_euler', frame=f)
    hb.rotation_euler = (-bob * 0.5, tilt, math.radians(8) * math.sin(t * 2.3)); hb.keyframe_insert('rotation_euler', frame=f)

# ---------------------------------------------------------------- door + bell
piv = shop['door_pivot']
piv.rotation_euler = (0, 0, 0); piv.keyframe_insert('rotation_euler', frame=F(4.8))
piv.rotation_euler = (0, 0, math.radians(95)); piv.keyframe_insert('rotation_euler', frame=F(5.25))
bell = shop['bell']
for k, f in enumerate(range(F(4.8), F(6.6), 2)):
    a = math.radians(25) * math.exp(-(k * 2) / 18) * (1 if k % 2 == 0 else -1)
    bell.rotation_euler = (a, 0, 0); bell.keyframe_insert('rotation_euler', frame=f)

# ---------------------------------------------------------------- cameras
def make_cam(name, keys, lens_keys):
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name)); scn.collection.objects.link(cam)
    tgt = bpy.data.objects.new(name + '_tgt', None); scn.collection.objects.link(tgt)
    c = cam.constraints.new('TRACK_TO'); c.target = tgt; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    cam.data.clip_end = 3000
    for t, loc, look in keys:
        cam.location = loc; cam.keyframe_insert('location', frame=F(t))
        tgt.location = look; tgt.keyframe_insert('location', frame=F(t))
    for t, lens in lens_keys:
        cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=F(t))
    for ob in (cam, tgt, cam.data):
        if ob.animation_data:
            for fc in ob.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = 'BEZIER'; kp.easing = 'AUTO'
    return cam


V = Vector
camA = make_cam('CamA', [
    (0.0, V((-14, -72, 46)), V((0, -6, 4))),        # high in the sky, whole mansion + drive in frame
    (0.9, V((-6, -31, 14)), V((0, -15, 1.5))),      # diving over the palms at the fountain
    (1.5, V((-2.4, -17.5, 4.4)), V((0, -2, 2.6))),  # skimming past the fountain toward the door
    (2.1, V((0.3, -8.2, 2.75)), V((0, -1.7, 2.45))),  # lands on the rich dude (between the columns)
], [(0.0, 22), (1.5, 24), (2.1, 30)])
camB1 = make_cam('CamB1', [
    (2.1, V((-0.55, -4.1, 2.55)), V((0, -1.7, 2.7))),  # under the portico: small arc + push-in to his face
    (3.8, V((0.45, -3.25, 2.8)), V((0, -1.7, 2.82))),
], [(2.1, 32), (3.8, 45)])
# street tracking: follow the walker's hips from the side
camB2 = make_cam('CamB2', [
    (3.8, V((397.9, -7.3, 1.6)), V((401.8, -5.6, 1.15))),   # side-on tracking shot along his path to the door
    (5.2, V((399.4, -6.2, 1.7)), V((402.8, -3.6, 1.2))),
], [(3.8, 26), (5.2, 26)])
cc = shop['counter']
camB3 = make_cam('CamB3', [
    (5.2, S + V((-1.9, 1.55, 1.5)), S + V((2.9, -4.0, 1.25))),    # behind the cage, door in the background
    (6.6, S + V((-1.6, 1.2, 1.45)), S + V((2.4, -3.6, 1.2))),     # creeps in
], [(5.2, 24), (6.6, 27)])
for m in L.CITY:   # the distant city only exists for the street shots
    m.hide_render = True; m.keyframe_insert('hide_render', frame=1)
    m.hide_render = False; m.keyframe_insert('hide_render', frame=F(3.8))
for cam, t in ((camA, 0.0), (camB1, 2.1), (camB2, 3.8), (camB3, 5.2)):
    m = scn.timeline_markers.new(cam.name, frame=F(t)); m.camera = cam
scn.camera = camA

# ---------------------------------------------------------------- render
scn.render.image_settings.file_format = 'PNG'
scn.render.filepath = os.path.join(OUT, 'f')
t0 = time.time()
if os.environ.get('FRAMES'):
    for f in map(int, os.environ['FRAMES'].split(',')):
        scn.frame_set(f); scn.render.filepath = os.path.join(OUT, f'f{f:04d}'); bpy.ops.render.render(write_still=True)
else:
    for f in range(1, 181):
        scn.frame_set(f); scn.render.filepath = os.path.join(OUT, f'f{f:04d}'); bpy.ops.render.render(write_still=True)
print('DOOR', [round(v,2) for v in shop['door'].matrix_world.translation], 'piv', list(piv.rotation_euler)); print('RENDER_SECONDS', round(time.time() - t0, 1), flush=True)
