"""Checkpoint-1 stills for the seagull short.  run: python stills.py -- <outdir> beach|jungle"""
import bpy, sys, os, math
sys.path[:0] = ['/home/user/My-videos/mocap', '/home/user/My-videos/assets/characters/cc_cast', '/home/user/My-videos/seagull_short/scripts']
import mocap, load_cc, sg_set as S
from mathutils import Vector
out, mode = sys.argv[-2], sys.argv[-1]; os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
cam, sun = S.render_setup(540, 960, 32)
def shot(name, loc, tgt, lens):
    S.aim(cam, loc, tgt, lens); sc.render.filepath = f'{out}/{name}.png'; bpy.ops.render.render(write_still=True)

if mode == 'beach':
    S.world('secluded_beach', 1.0, rot=4.71); S.ground('coast_sand_01', tint=(1.0, 0.95, 0.85), shore=6); S.sea()
    sun.rotation_euler = (math.radians(55), 0, math.radians(160))   # low sun from behind-left: rim light
    fill = S.link(bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'AREA'))); fill.data.energy = 250; fill.data.size = 3
    fill.location = (1.5, -3.5, 2.0); fill.rotation_euler = (Vector((0, 0.3, 0.7)) - fill.location).to_track_quat('-Z', 'Y').to_euler()
    S.blanket((0, 0)); S.basket((-0.6, 0.25), rot=0.3)
    box, fr = S.fries((0.25, -0.3), rot=-0.2)
    S.gull(at=(0.3, -0.55, 0.95), heading=-10)
    root, arm, ms = load_cc.load(f'{S.ROOT}/assets/characters/cc_cast/jake/source/Jake.fbx', 1.78, (0, 0.45, 0))
    load_cc.swimwear(arm, ms)
    seq = mocap.Sequence(fps=24); seq.add('sit_ground', start=0.0, end=2.0)
    res = mocap.apply(arm, seq, start_frame=1, at=(0, 0.45), heading=0)
    sc.frame_set(12)
    print('JAKE height check', [round(x, 3) for x in S.bounds(ms)[0]], [round(x, 3) for x in S.bounds(ms)[1]])
    shot('01_wide', (1.6, -3.4, 1.0), (0.1, -0.1, 0.55), 30)
    shot('02_props', (0.55, -1.0, 0.45), (0.0, -0.1, 0.1), 40)
    shot('03_gull', (1.3, -2.2, 1.1), (0.3, -0.55, 0.95), 50)
    head = arm.matrix_world @ arm.pose.bones['CC_Base_Head'].head
    keys = [k.name for o in ms if o.data.shape_keys for k in o.data.shape_keys.key_blocks[1:]]
    shot('07_body', (0.9, -2.6, 0.7), (0, 0.3, 0.45), 40)
    tgt = S.link(bpy.data.objects.new('look', None)); tgt.location = head + Vector((0.1, -0.6, 0.02))
    for e in ('CC_Base_L_Eye', 'CC_Base_R_Eye'):
        if e in arm.pose.bones:
            pb = arm.pose.bones[e]; M = (arm.matrix_world @ pb.matrix).to_3x3().normalized()
            fwd = (tgt.location - (arm.matrix_world @ pb.head)).normalized()
            axes = {'TRACK_X': M.col[0], 'TRACK_Y': M.col[1], 'TRACK_Z': M.col[2], 'TRACK_NEGATIVE_X': -M.col[0], 'TRACK_NEGATIVE_Y': -M.col[1], 'TRACK_NEGATIVE_Z': -M.col[2]}
            ax = max(axes, key=lambda k: axes[k].dot(fwd)); print('EYE AXIS', e, ax, round(axes[ax].dot(fwd), 2))
            c = pb.constraints.new('DAMPED_TRACK'); c.target = tgt; c.track_axis = ax
    def zero(): load_cc.face(ms, {k: 0.0 for k in keys})
    for nm, vals in (('neutral', {}),
                     ('annoyed', {'Brow_Drop_L': 1.0, 'Brow_Drop_R': 1.0, 'Mouth_Frown_L': 1.0, 'Mouth_Frown_R': 1.0, 'Nose_Scrunch': 0.6, 'Mouth_Snarl_Upper_L': 0.4, 'Mouth_Snarl_Upper_R': 0.4}),
                     ('stare', {'Brow_Drop_L': 1.0, 'Brow_Drop_R': 1.0, 'Eye_Squint_L': 0.7, 'Eye_Squint_R': 0.7, 'Mouth_Lips_Tight': 0.8, 'Nose_Flanks_Raise': 0.3})):
        zero(); load_cc.face(ms, vals)
        shot(f'04_face_{nm}', head + Vector((0.1, -0.6, 0.02)), head + Vector((0, 0, 0.05)), 55)
else:
    S.world('mossy_forest', 1.0); S.ground('forest_leaves_02', scale=10)
    sun.data.energy = 1.5
    ctrl, arm, ms = S.panther(at=(0, 0, 0), heading=0)
    for f in (1, 120, 240):
        sc.frame_set(f)
        pel = arm.matrix_world @ arm.pose.bones['Bip001 Pelvis'].head; hd = arm.matrix_world @ arm.pose.bones['Bip001 Head'].head
        c = (pel + hd) / 2; print('PANTHER', f, 'pelvis', [round(x, 2) for x in pel], 'head', [round(x, 2) for x in hd])
        side = (hd - pel).normalized().cross(Vector((0, 0, 1)))
        shot(f'05_panther_{f:03d}', c + side * 3.2 + Vector((0, 0, 0.6)) + (hd - pel).normalized() * 1.2, c, 40)
    sc.frame_set(1)
    head = arm.matrix_world @ arm.pose.bones['Bip001 Head'].head
    shot('06_panther_face', head + Vector((0.3, -1.0, 0.05)), head, 60)
os._exit(0)
