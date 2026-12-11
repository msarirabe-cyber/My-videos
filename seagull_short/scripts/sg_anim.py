"""Seagull short - animation + render.  usage:
  python sg_anim.py -- beach|jungle FIRST LAST OUTDIR [W H SAMPLES]
Timeline 24 fps, voice starts at frame 1.  beach = frames 1-180, jungle = frames 168-302 (dissolve 172-177 in post).
Words (seagull_words.json): seagull 0.3 | picnic/beach 1.2-2.3 | don't chase it away 2.5-3.5 | rather look it dead in the eye 3.6-5.6 |
this will scare it away 5.7-7.1 | because in the wild 7.3-8.2 | a stare down means one thing 8.3-9.9 | a predator 10.3-11.0"""
import bpy, sys, os, math
sys.path[:0] = ['/home/user/My-videos/mocap', '/home/user/My-videos/assets/characters/cc_cast', '/home/user/My-videos/seagull_short/scripts']
import mocap, load_cc, sg_set as S
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:]
MODE, F0, F1, OUT = a[0], int(a[1]), int(a[2]), a[3]
W, H, SAMP = (int(a[4]), int(a[5]), int(a[6])) if len(a) > 6 else (720, 1280, 24)
FPS = 24
def fr(t): return int(round(t * FPS)) + 1
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
cam, sun = S.render_setup(W, H, SAMP)
sc.frame_start, sc.frame_end = F0, F1

def key_cam(keys):
    """keys: (frame, loc, target, lens) - camera location/rotation keyed, Bezier eased (lands soft)"""
    tgt = S.link(bpy.data.objects.new('cam_tgt', None))
    tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
    for f, loc, t, lens in keys:
        cam.location = loc; cam.keyframe_insert('location', frame=f)
        tgt.location = t; tgt.keyframe_insert('location', frame=f)
        cam.data.lens = lens; cam.data.keyframe_insert('lens', frame=f)
    for o in (cam, tgt, cam.data):
        for fc in o.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = 'BEZIER'; k.easing = 'AUTO'
    return tgt

def key_path(obj, keys):
    for f, loc in keys:
        obj.location = loc; obj.keyframe_insert('location', frame=f)

if MODE == 'beach':
    S.world('secluded_beach', 1.0, rot=4.71); S.ground('coast_sand_01', tint=(1.0, 0.95, 0.85), shore=6); S.sea()
    sun.rotation_euler = (math.radians(55), 0, math.radians(160))
    fill = S.link(bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'AREA'))); fill.data.energy = 250; fill.data.size = 3
    fill.location = (1.5, -3.5, 2.0); fill.rotation_euler = (Vector((0, 0.3, 0.7)) - fill.location).to_track_quat('-Z', 'Y').to_euler()
    S.blanket((0, 0)); S.basket((-0.6, 0.25), rot=0.3)
    box, fries = S.fries((0.25, -0.3), rot=-0.2)
    gull, garm = S.gull(at=(3.0, -3.0, 2.6), heading=-10)
    # Jake, shirtless in board shorts, sitting on the blanket (CMU 82_05 sitting on the ground, slowed to a calm idle)
    root, arm, ms = load_cc.load(f'{S.ROOT}/assets/characters/cc_cast/jake/source/Jake.fbx', 1.78, (0, 0.45, 0))
    load_cc.swimwear(arm, ms)
    seq = mocap.Sequence(fps=FPS); seq.add('sit_ground', start=0.0, end=1.6, speed=0.2)
    res = mocap.apply(arm, seq, start_frame=1, at=(0, 0.45), heading=0)
    sc.frame_set(1)
    head0 = arm.matrix_world @ arm.pose.bones['CC_Base_Head'].head
    # gull flight: glides in from high right, hovers over the fries facing Jake, flinches at "scare", flies off up-left
    HOV = Vector((0.1, -0.85, 0.8))
    key_path(gull, [(1, (2.4, -2.6, 2.2)), (fr(1.4), (0.9, -1.3, 1.25)), (fr(2.0), HOV + Vector((0.05, 0, 0.05))),
                    (fr(3.0), HOV + Vector((-0.04, 0.02, -0.03))), (fr(4.0), HOV + Vector((0.03, -0.02, 0.04))),
                    (fr(5.0), HOV + Vector((-0.03, 0.01, -0.02))), (fr(5.9), HOV), (fr(6.25), HOV + Vector((0.1, -0.35, 0.15))),
                    (fr(7.0), (1.4, -2.6, 2.4)), (fr(7.6), (2.6, -4.2, 3.6))])
    gull.rotation_euler[2] = math.radians(-10); gull.keyframe_insert('rotation_euler', index=2, frame=1)
    gull.rotation_euler[2] = math.radians(-15); gull.keyframe_insert('rotation_euler', index=2, frame=fr(6.0))
    gull.rotation_euler[2] = math.radians(-150); gull.keyframe_insert('rotation_euler', index=2, frame=fr(6.7))
    gh = S.link(bpy.data.objects.new('gull_head', None)); gh.parent = gull; gh.location = (0, 1.0, 0.1)   # look-at target on the gull's head
    # eyes on the gull the whole time (the stare), head pose stays mocap
    for e in ('CC_Base_L_Eye', 'CC_Base_R_Eye'):
        c = arm.pose.bones[e].constraints.new('DAMPED_TRACK'); c.target = gh; c.track_axis = 'TRACK_NEGATIVE_Y'
    # face: neutral -> annoyed (gull arrives) -> hard stare (no blinking) -> small satisfied smile
    keys = sorted({k.name for o in ms if o.data.shape_keys for k in o.data.shape_keys.key_blocks[1:]})
    ANN = {'Brow_Drop_L': 0.8, 'Brow_Drop_R': 0.8, 'Mouth_Frown_L': 0.8, 'Mouth_Frown_R': 0.8, 'Nose_Scrunch': 0.4}
    STARE = {'Brow_Drop_L': 1.0, 'Brow_Drop_R': 1.0, 'Eye_Squint_L': 0.8, 'Eye_Squint_R': 0.8, 'Mouth_Lips_Tight': 0.8}
    SMILE = {'Mouth_Smile_L': 0.6, 'Mouth_Smile_R': 0.6, 'Cheek_Raise_L': 0.3, 'Cheek_Raise_R': 0.3}
    def face_at(t, vals):
        load_cc.face(ms, {k: vals.get(k, 0.0) for k in keys}, frame=fr(t))
    for t, v in ((0, {}), (1.3, {}), (1.8, ANN), (3.5, ANN), (4.0, STARE), (6.3, STARE), (6.8, SMILE), (8.0, SMILE)):
        face_at(t, v)
    for t in (0.7, 2.9):                                     # blinks (none during the stare)
        for dt, v in ((0, 0.0), (2, 1.0), (4, 0.0)):
            load_cc.face(ms, {'Eye_Blink': v}, frame=fr(t) + dt)
    def gpos(t):
        f = fr(t); return Vector([next(fc for fc in gull.animation_data.action.fcurves if fc.data_path == 'location' and fc.array_index == i).evaluate(f) for i in range(3)])
    hd = head0
    key_cam([
        (1, gpos(0) + Vector((0.9, -1.1, 0.15)), gpos(0), 30),                                  # tight on the gull flying in
        (fr(1.0), gpos(1.0) + Vector((0.9, -1.4, 0.2)), gpos(1.0), 30),                         # follow it down
        (fr(2.2), Vector((2.0, -3.4, 1.15)), Vector((0.1, -0.15, 0.6)), 28),                    # pull back: picnic on the beach
        (fr(3.4), Vector((-0.45, 1.35, 1.35)), HOV, 35),                                        # over Jake's shoulder onto the gull (don't chase it)
        (fr(4.1), hd + Vector((0.35, -0.95, 0.05)), hd + Vector((0, 0, 0.04)), 45),             # round to his face
        (fr(5.4), hd + Vector((0.12, -0.42, 0.03)), hd + Vector((0, 0, 0.05)), 55),             # push in: dead in the eye
        (fr(6.1), hd + Vector((0.25, 0.25, 0.12)), HOV, 40),                                    # his eyeline onto the gull (scare)
        (fr(6.9), hd + Vector((0.6, 0.1, 0.4)), gpos(6.9), 32),                                 # follow it away
        (fr(7.5), hd + Vector((0.9, 0.0, 0.7)), gpos(7.5), 30),
    ])
    sc.frame_set(1)
else:
    S.world('mossy_forest', 1.0); S.ground('forest_leaves_02', scale=10)
    sun.data.energy = 1.5
    pan, parm, pms = S.panther(at=(0, 0, 0), heading=0)
    # panther clip from its frame 150: walks -> crouches into a stalk; it faces -Y (the camera side)
    act = parm.animation_data.action
    OFF = 150 - 168
    for o in [parm] + pms:
        if o.animation_data and o.animation_data.action:
            for fc in o.animation_data.action.fcurves:
                for k in fc.keyframe_points: k.co[0] -= OFF; k.handle_left[0] -= OFF; k.handle_right[0] -= OFF
    def phead(f):
        sc.frame_set(f); return parm.matrix_world @ parm.pose.bones['Bip001 Head'].head
    def ppel(f):
        sc.frame_set(f); return parm.matrix_world @ parm.pose.bones['Bip001 Pelvis'].head
    h1, h2, h3, h4 = phead(168), phead(fr(8.4)), phead(fr(10.3)), phead(302)
    p1 = ppel(168)
    key_cam([
        (168, (p1 + h1) / 2 + Vector((3.2, -1.2, 0.35)), (p1 + h1) / 2, 35),                    # in the wild: side tracking, low
        (fr(7.8), (p1 + h1) / 2 + Vector((2.6, -2.0, 0.3)), (ppel(fr(7.8)) + phead(fr(7.8))) / 2, 35),
        (fr(8.6), h2 + Vector((0.35, -1.6, 0.0)), h2, 42),                                      # glide round to its face: the stare
        (fr(9.8), h2 + Vector((0.2, -1.2, -0.05)), h2, 45),
        (fr(10.5), h3 + Vector((0.12, -0.75, -0.08)), h3 + Vector((0, 0, 0.02)), 55),           # predator: push in, low angle
        (302, h4 + Vector((0.05, -0.55, -0.06)), h4 + Vector((0, 0, 0.02)), 60),                # ending creep-in
    ])
os.makedirs(OUT, exist_ok=True)
for f in range(F0, F1 + 1):
    p = f'{OUT}/f{f:04d}.png'
    if os.path.exists(p): continue
    sc.frame_set(f); sc.render.filepath = p; bpy.ops.render.render(write_still=True)
os._exit(0)
