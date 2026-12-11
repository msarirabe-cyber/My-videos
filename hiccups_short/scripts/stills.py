"""Checkpoint-1 stills.  run: /root/bvenv/bin/python stills.py -- <outdir> [only_prefix]"""
import bpy, sys, os, math
sys.path.insert(0, '/home/user/My-videos/hiccups_short/scripts')
import h_set as S
import mocap, load_cc
from mathutils import Vector
out = sys.argv[sys.argv.index('--') + 1]; only = sys.argv[sys.argv.index('--') + 2] if len(sys.argv) > sys.argv.index('--') + 2 else ''
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
cam = S.render_setup(540, 960, 48)
S.world(0.06); rest, _ = S.restaurant(); S.lights()
T = S.TABLE
tz = S.table_top_z(T.x, T.y) or T.z
print('TABLE TOP', round(tz, 3))
g = S.glass(Vector((T.x + 0.12, T.y - 0.18, tz)))
S.plate(Vector((T.x + 0.02, T.y - 0.25, tz))); S.plate(Vector((T.x - 0.02, T.y + 0.27, tz)))


def shot(name, loc, tgt, lens):
    if only and not name.startswith(only): return
    S.aim(cam, loc, tgt, lens); sc.render.filepath = f'{out}/{name}.png'; bpy.ops.render.render(write_still=True)


def place(path, h, at, heading, name):
    root, arm, ms = load_cc.load(path, h, (at[0], at[1], 0), name=name)
    seq = mocap.Sequence(fps=24); seq.add('idle_standing', start=0.0, end=2.0)
    mocap.apply(arm, seq, start_frame=1, at=(at[0], at[1]), heading=heading, fix_arm_collisions=(name != 'MJ'))
    S.level_head(arm, [12]); sc.frame_set(12); return arm, ms


def eyes_to(arm, p):
    tgt = bpy.data.objects.get('look_' + arm.name) or S.link(bpy.data.objects.new('look_' + arm.name, None)); tgt.location = p
    for e in ('CC_Base_L_Eye', 'CC_Base_R_Eye'):
        pb = arm.pose.bones[e]
        if not pb.constraints:
            M = (arm.matrix_world @ pb.matrix).to_3x3().normalized(); fwd = (p - (arm.matrix_world @ pb.head)).normalized()
            axes = {'TRACK_X': M.col[0], 'TRACK_Y': M.col[1], 'TRACK_Z': M.col[2], 'TRACK_NEGATIVE_X': -M.col[0], 'TRACK_NEGATIVE_Y': -M.col[1], 'TRACK_NEGATIVE_Z': -M.col[2]}
            c = pb.constraints.new('DAMPED_TRACK'); c.target = tgt; c.track_axis = max(axes, key=lambda k: axes[k].dot(fwd))


CC = '/home/user/My-videos/assets/characters/cc_cast'
# clear turnaround spot: floor free in a 0.7 m radius and a clear line from the camera 3.3 m in front (-Y)
dg = bpy.context.evaluated_depsgraph_get(); SPOT = None
import itertools
for x, y in itertools.product([i * 0.25 for i in range(-28, 6)], [j * 0.25 for j in range(-52, 4)]):
    p = Vector((x, y, 0.9)); ok = True
    for dx, dy in ((0, 0), (0.6, 0), (-0.6, 0), (0, 0.6), (0, -0.6), (0.45, 0.45), (-0.45, 0.45), (0.45, -0.45), (-0.45, -0.45)):
        hit, loc, *_ = sc.ray_cast(dg, Vector((x + dx, y + dy, 2.2)), Vector((0, 0, -1)))
        if not hit or loc.z > 0.02: ok = False; break
    if not ok: continue
    c = p + Vector((0, -3.3, 0.1)); d = p - c
    hit, loc, *_ = sc.ray_cast(dg, c, d.normalized(), distance=d.length + 0.7)
    if hit: continue
    hit, loc, *_ = sc.ray_cast(dg, c, Vector((0, 0, -1)))
    if not hit or loc.z > 0.02: continue
    SPOT = (x, y); break
print('SPOT', SPOT)
# the date: Jake on the window side of the table facing MJ (stand-in idle poses beside the chairs for the set still)
jake_at, mj_at = (T.x + 0.55, T.y - 0.75), (T.x - 0.6, T.y + 0.75)
jake, jms = place(f'{CC}/jake/source/Jake.fbx', 1.78, jake_at, 150, 'Jake')
mj, mms = place(f'{CC}/mj/source/MJ.fbx', 1.66, mj_at, -30, 'MJ')
for n, ms in (('JAKE', jms), ('MJ', mms)):
    lo, hi = S.bounds(ms); print(n, 'height', round(hi.z - lo.z, 3), 'feet', round(lo.z, 3))

shot('01_set_wide', T + Vector((2.6, -2.4, 0.9)), T + Vector((-0.2, 0.2, 0.15)), 18)
shot('02_table_props', Vector((g.location.x + 0.55, g.location.y - 0.75, tz + 0.38)), Vector((T.x + 0.03, T.y - 0.08, tz + 0.04)), 28)
shot('03_glass_macro', Vector((g.location.x + 0.2, g.location.y - 0.32, tz + 0.12)), g.location + Vector((0, 0, 0.045)), 50)

# turnarounds: turn the CHARACTER, camera fixed (front / side / back)
def move_to(arm, at):
    if arm.animation_data: arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0)
    bpy.context.view_layer.update()
    hp = arm.matrix_world @ arm.pose.bones['CC_Base_Hip'].head
    arm.location.x += at[0] - hp.x; arm.location.y += at[1] - hp.y; bpy.context.view_layer.update()
for arm, ms, h, nm, home in ((jake, jms, 1.78, 'jake', jake_at), (mj, mms, 1.66, 'mj', mj_at)):
    at = SPOT; other = mj if arm is jake else jake
    for o in [other] + [c for c in other.children]: o.hide_render = True
    for view, hd in (('front', 0), ('side', 90), ('back', 180)):
        seq = mocap.Sequence(fps=24); seq.add('idle_standing', start=0.0, end=2.0)
        move_to(arm, at)
        mocap.apply(arm, seq, start_frame=1, at=at, heading=hd, fix_arm_collisions=(arm.name != 'MJ')); S.level_head(arm, [12]); sc.frame_set(12)
        c = Vector((at[0], at[1], h * 0.52))
        shot(f'04_{nm}_{view}', c + Vector((0, -3.3, 0.1)), c, 30)
    seq = mocap.Sequence(fps=24); seq.add('idle_standing', start=0.0, end=2.0); move_to(arm, at)
    mocap.apply(arm, seq, start_frame=1, at=at, heading=0, fix_arm_collisions=(arm.name != 'MJ')); S.level_head(arm, [12]); sc.frame_set(12)
    for o in [other] + [c for c in other.children]: o.hide_render = False

# face sheets (front heading 0 -> faces -Y)
B = lambda v, *ks: {f'{k}_{sd}': v for k in ks for sd in 'LR'}
FACES = {
    'jake': [('neutral', {}),
             ('hiccup_jolt', {**B(1.0, 'Eye_Wide', 'Brow_Raise'), 'Mouth_Lips_Part': 1.0, 'Nose_Nostrils_Flare': 0.6, 'JAW': 9}),
             ('embarrassed', {**B(1.0, 'Brow_Raise_Inner', 'Cheek_Raise'), 'Mouth_Smile': 1.0, 'Mouth_Lips_Tight': 0.6, **B(0.35, 'Eye_Squint')}),
             ('upside_down_gulp', {**B(1.0, 'Cheek_Blow', 'Brow_Drop'), **B(0.7, 'Eye_Squint'), 'Mouth_Lips_Tight': 0.8}),
             ('relieved_grin', {'Mouth_Smile': 1.0, **B(1.0, 'Cheek_Raise'), **B(0.6, 'Brow_Raise'), 'Mouth_Open': 0.6, 'JAW': 5}),
             ('blink', {'Eye_Blink': 1.0})],
    'mj': [('neutral', {}),
           ('amused', {'Mouth_Smile': 1.0, **B(1.0, 'Cheek_Raise'), 'Brow_Raise_L': 0.9, 'Brow_Raise_Inner_R': 0.6, 'Mouth_Smile_L': 0.5}),
           ('surprised', {**B(1.0, 'Eye_Wide', 'Brow_Raise'), 'Mouth_Lips_Part': 1.0, 'JAW': 11}),
           ('laugh', {'Mouth_Smile': 1.0, **B(1.0, 'Cheek_Raise'), **B(0.6, 'Eye_Squint'), 'Mouth_Open': 0.8, 'JAW': 10}),
           ('confused', {'Brow_Drop_L': 1.0, 'Brow_Raise_R': 1.0, 'Mouth_Frown_L': 0.8, 'Mouth_L': 0.6, 'Eye_Squint_L': 0.5}),
           ('blink', {'Eye_Blink': 1.0, **B(1.0, 'Eye_Blink')})]}
for arm, ms, nm in ((jake, jms, 'jake'), (mj, mms, 'mj')):
    other = mj if arm is jake else jake
    for o in [other] + list(other.children): o.hide_render = True
    head = arm.matrix_world @ arm.pose.bones['CC_Base_Head'].head
    eye = head + Vector((0, 0, 0.06)); camp = eye + Vector((0.08, -1.0, 0.03))
    eyes_to(arm, camp)
    keys = [k.name for o in ms if o.data.shape_keys for k in o.data.shape_keys.key_blocks[1:]]
    for fn, vals in FACES[nm]:
        load_cc.face(ms, {k: 0.0 for k in keys}); vals = dict(vals); jaw = vals.pop('JAW', 0)
        jb = arm.pose.bones['CC_Base_JawRoot']; jb.rotation_mode = 'XYZ'; jb.rotation_euler = (0, 0, math.radians(jaw))
        load_cc.face(ms, vals)
        shot(f'05_{nm}_face_{fn}', camp, eye, 75)
    load_cc.face(ms, {k: 0.0 for k in keys})
    for o in [other] + list(other.children): o.hide_render = False
os._exit(0)
