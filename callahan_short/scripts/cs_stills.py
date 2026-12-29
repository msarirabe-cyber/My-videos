"""Stills checkpoint for callahan_short. usage: python cs_stills.py -- OUTDIR [names...]"""
import bpy, sys, os, math
sys.path.insert(0, '/home/claude/my-videos/callahan_short/scripts'); sys.path.insert(0, '/home/claude/my-videos/mocap')
sys.path.insert(0, '/home/claude/my-videos/assets/characters/cc_cast')
from mathutils import Vector
import cs_set as S
args = sys.argv[sys.argv.index('--') + 1:]; OUT = args[0]; ONLY = set(args[1:])
os.makedirs(OUT, exist_ok=True)
JAKE = '/home/claude/my-videos/assets/characters/cc_cast/jake/source/Jake.fbx'

def fresh(res=(540, 960), samples=32):
    bpy.ops.wm.read_factory_settings(use_empty=True); S.render_setup(res, samples)

def cam(loc, tgt, lens=35):
    c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); bpy.context.scene.collection.objects.link(c)
    c.data.lens = lens; c.data.clip_start = 0.02; c.data.clip_end = 8000; c.location = loc
    c.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.scene.camera = c; return c

def shot(name):
    bpy.context.scene.render.filepath = f'{OUT}/{name}.png'; bpy.ops.render.render(write_still=True)
    print('STILL', name, flush=True)

def jake(at=(0, 0, 0), heading=0, clip='idle', t0=1.0, t1=3.0, floor_z=0.0, speed=1.0):
    import load_cc, mocap
    root, arm, ms = load_cc.load(JAKE, 1.80, at)
    if os.environ.get('OUTFIT', 'sail') == 'sail': ms_extra = S.sail_outfit(arm, ms, thin=float(os.environ.get('THIN', '0.012')))
    seq = mocap.Sequence(fps=24); seq.add(clip, start=t0, end=t1, speed=speed)
    res = mocap.apply(arm, seq, start_frame=1, at=(at[0], at[1]), heading=heading, floor_z=floor_z)
    bpy.context.scene.frame_set(12)
    return arm, ms, res

def want(n): return not ONLY or n in ONLY

if want('jake_views'):
    for i, (nm, ang) in enumerate((('front', 0), ('side', 90), ('back', 180))):
        fresh((540, 960), 32); S.world(40, 150, 0.35)
        bpy.ops.mesh.primitive_plane_add(size=30); g = bpy.context.object; g.data.materials.append(S.mat('deck_grey', (0.08, 0.075, 0.07), 0.8))
        arm, ms, res = jake((0, 0, 0), 0, 'idle_still', 1.0, 4.0)
        a = math.radians(ang); d = 3.6
        cam((math.sin(a) * -d * -1 if False else -math.sin(a) * d, -math.cos(a) * d, 1.15), (0, 0, 0.95), 50)
        shot(f'01_jake_{nm}')

if want('jake_face'):
    import load_cc
    for nm, vals in (('neutral', {}), ('shock', {'Brow_Raise_L': 0.6, 'Brow_Raise_R': 0.6, 'Brow_Raise_Inner_L': 0.5, 'Brow_Raise_Inner_R': 0.5,
                                                   'Eye_Wide_L': 0.55, 'Eye_Wide_R': 0.55, 'Mouth_Open': 0.5, 'Open': 0.35})):
        fresh((540, 960), 32); S.world(40, 150, 0.35)
        arm, ms, res = jake((0, 0, 0), 0, 'idle_still', 1.0, 4.0)
        load_cc.face(ms, vals)
        hb = [b for b in arm.pose.bones if b.name.endswith('Head')][0]
        hp = arm.matrix_world @ ((hb.head + hb.tail) / 2); fwd = (arm.matrix_world.to_3x3() @ (hb.matrix.to_3x3() @ __import__('mathutils').Vector((0, 0, 1)))).normalized()
        print('HEAD', hp, fwd, flush=True)
        cam((hp.x + fwd.x * 0.7 + 0.08, hp.y + fwd.y * 0.7, hp.z + 0.03), (hp.x, hp.y, hp.z), 55)
        shot(f'02_face_{nm}')

if want('sinking'):
    fresh(); S.world(35, 150, 0.22); S.ocean()
    root, new = S.sailboat((0, 0, 0))
    piv = bpy.data.objects.new('boat_pivot', None); bpy.context.scene.collection.objects.link(piv); bpy.context.view_layer.update()
    mw = root.matrix_world.copy(); root.parent = piv; root.matrix_world = mw
    piv.rotation_euler = (math.radians(-9), math.radians(24), math.radians(8)); piv.location.z = -0.35
    cam((7, -10, 2.4), (0, 0, 1.9), 28); shot('03_sailboat_sinking')

if want('raft'):
    fresh(); S.world(35, 150, 0.22); S.ocean()
    r, new = S.raft((4, 0, 0))
    floor = S.floor_z(4.0, 0.0); print('RAFT FLOOR', floor, [round(S.floor_z(x, 0.0) or -9, 3) for x in (3.4, 3.7, 4.3, 4.6)], flush=True)
    arm, ms, res = jake((3.55, 0.0, floor), 90, 'sit_ground', 0.0, 1.6, floor_z=floor, speed=0.2)
    for (x, y) in ((4.3, 0.3), (4.38, 0.2)): S.tin((x, y, S.floor_z(x, y)))
    S.food_bag((4.35, -0.3, S.floor_z(4.35, -0.3)))
    cam((6.6, -3.4, 2.6), (4, 0, 0.5), 30); shot('04_raft_jake')

if want('still'):
    fresh(); S.world(35, 150, 0.22); S.ocean()
    r, new = S.raft((4, 0, 0)); S.solar_still((5.4, -0.95, -0.02))
    cam((6.3, -2.0, 0.75), (5.35, -0.95, 0.2), 40); shot('05_solar_still')

if want('fish'):
    fresh(); S.world(35, 150, 0.22)
    S.fish((0, 0, 0.0), 0.8)
    bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, -0.6)); g = bpy.context.object; g.data.materials.append(S.mat('bg', (0.02, 0.12, 0.2), 0.6))
    cam((1.4, -0.9, 0.35), (0, 0, 0), 45); shot('06_fish')

if want('fishing_boat'):
    fresh(); S.world(35, 150, 0.22); S.ocean()
    S.fishing_boat((0, 0, 0))
    cam((12, -14, 4), (0, 0, 2), 30); shot('07_fishing_boat')

if want('gulls'):
    fresh(); S.world(35, 150, 0.22); S.ocean()
    r, new = S.raft((4, 0, 0))
    for i in range(5):
        a = i * 1.25; S.seagull((4 + 3 * math.cos(a), 3 * math.sin(a), 6 + 0.4 * i), 0.9)
    cam((9, -9, 3), (4, 0, 6), 28); shot('08_gulls')

if want('props'):
    fresh((540, 960), 48); S.world(40, 150, 0.35)
    bpy.ops.mesh.primitive_plane_add(size=6); g = bpy.context.object; g.data.materials.append(S.mat('raft_floor', (0.01, 0.09, 0.1), 0.7))
    S.tin((-0.1, 0.05, 0)); S.tin((0.0, 0.12, 0)); S.food_bag((-0.25, -0.12, 0))
    S.fork((0.18, -0.12, 0.004), (0, 0, 0.6))
    cam((0.42, -0.5, 0.3), (0.0, -0.02, 0.05), 40); shot('09_props_tins_fork')

FACES = {
 'shock':   {'Brow_Raise_L': 0.9, 'Brow_Raise_R': 0.9, 'Brow_Raise_Inner_L': 0.8, 'Brow_Raise_Inner_R': 0.8, 'Eye_Wide_L': 0.85, 'Eye_Wide_R': 0.85, 'Mouth_Open': 0.75, 'Open': 0.5},
 'yell':    {'Brow_Raise_Inner_L': 0.9, 'Brow_Raise_Inner_R': 0.9, 'Brow_Drop_L': 0.3, 'Brow_Drop_R': 0.3, 'Eye_Wide_L': 0.6, 'Eye_Wide_R': 0.6, 'Mouth_Open': 0.9, 'Open': 0.6, 'Mouth_Widen': 0.5, 'Nose_Scrunch': 0.3},
 'worried': {'Brow_Raise_Inner_L': 1.0, 'Brow_Raise_Inner_R': 1.0, 'Mouth_Frown': 0.8, 'Mouth_Down': 0.3, 'Eye_Wide_L': 0.3, 'Eye_Wide_R': 0.3},
 'strain':  {'Brow_Drop_L': 0.8, 'Brow_Drop_R': 0.8, 'Eye_Squint_L': 0.6, 'Eye_Squint_R': 0.6, 'Mouth_Lips_Tight': 0.7, 'Nose_Scrunch': 0.5, 'Mouth_Frown': 0.4},
 'exhausted': {'Eye_Blink': 0.45, 'Brow_Raise_Inner_L': 0.6, 'Brow_Raise_Inner_R': 0.6, 'Mouth_Lips_Part': 0.5, 'Mouth_Frown': 0.5, 'Cheek_Suck': 0.6},
 'joy':     {'Mouth_Smile': 1.0, 'Mouth_Smile_L': 0.7, 'Mouth_Smile_R': 0.7, 'Mouth_Widen': 0.35, 'Cheek_Raise_L': 1.0, 'Cheek_Raise_R': 1.0, 'Eye_Squint_L': 0.5, 'Eye_Squint_R': 0.5, 'Brow_Raise_L': 0.5, 'Brow_Raise_R': 0.5, 'Mouth_Top_Lip_Up': 0.3},
}
JAW = {'shock': 14, 'yell': 18, 'joy': 4, 'exhausted': 4}
def jaw(arm, deg):
    jb = next((b for b in arm.pose.bones if 'JawRoot' in b.name), None)
    if jb and deg:
        jb.rotation_mode = 'XYZ'; jb.rotation_euler[JAW_AXIS] = math.radians(deg * JAW_SIGN)
    bpy.context.view_layer.update()
JAW_AXIS = int(os.environ.get('JAW_AXIS', '2')); JAW_SIGN = float(os.environ.get('JAW_SIGN', '1'))
def face_fwd(arm):
    """true facing direction of the face: perpendicular to the line between the eyes, horizontal-ish, toward the nose"""
    L = next(b for b in arm.pose.bones if b.name.endswith('L_Eye')); R = next(b for b in arm.pose.bones if b.name.endswith('R_Eye'))
    pl = arm.matrix_world @ L.head; pr = arm.matrix_world @ R.head; mid = (pl + pr) / 2
    f = (pl - pr).cross(Vector((0, 0, 1))).normalized()
    hb = [b for b in arm.pose.bones if b.name.endswith('Head')][0]; hp = arm.matrix_world @ hb.head
    if (mid - hp).dot(f) < 0: f = -f
    return mid, f
def eyes_at(arm, p):
    if not os.environ.get('EYE_AXIS'): return
    t = bpy.data.objects.new('eye_target', None); bpy.context.scene.collection.objects.link(t); t.location = p
    for b in arm.pose.bones:
        if b.name.endswith('L_Eye') or b.name.endswith('R_Eye'):
            c = b.constraints.new('DAMPED_TRACK'); c.target = t; c.track_axis = os.environ.get('EYE_AXIS', 'TRACK_Y')
    bpy.context.view_layer.update()
if want('jake_react_faces'):
    import load_cc
    for nm, vals in [(k, v) for k, v in FACES.items() if not os.environ.get('FACE_ONLY') or k == os.environ['FACE_ONLY']]:
        fresh((540, 720), 32); S.world(40, 150, 0.35)
        arm, ms, res = jake((0, 0, 0), 0, 'idle_still', 1.0, 4.0)
        load_cc.face(ms, vals); jaw(arm, JAW.get(nm, 0))
        hb = [b for b in arm.pose.bones if b.name.endswith('Head')][0]
        hp = arm.matrix_world @ ((hb.head + hb.tail) / 2); fwd = (arm.matrix_world.to_3x3() @ (hb.matrix.to_3x3() @ Vector((0, 0, 1)))).normalized()
        mid, f = face_fwd(arm)
        cp = mid + f * 0.62 + Vector((0, 0, -0.02))
        cam(cp, mid + Vector((0, 0, -0.05)), 55)
        shot(f'10_face_{nm}')

if want('jake_react_body'):
    import load_cc
    for nm, clip, t0, t1, fr, face in (('shock', 'surprised', 4.4, 5.6, 6, 'shock'), ('scared', 'scared', 2.0, 3.5, 20, 'yell'), ('cheer', 'cheer', 3.0, 4.6, 24, 'joy')):
        fresh((540, 960), 32); S.world(40, 150, 0.35)
        bpy.ops.mesh.primitive_plane_add(size=30); g = bpy.context.object; g.data.materials.append(S.mat('deck_grey', (0.08, 0.075, 0.07), 0.8))
        arm, ms, res = jake((0, 0, 0), 0, clip, t0, t1)
        bpy.context.scene.frame_set(fr); load_cc.face(ms, FACES[face]); jaw(arm, JAW.get(face, 0))
        hb = [b for b in arm.pose.bones if b.name.endswith('Head')][0]
        hp = arm.matrix_world @ ((hb.head + hb.tail) / 2); fwd = (arm.matrix_world.to_3x3() @ (hb.matrix.to_3x3() @ Vector((0, 0, 1)))); fwd.z = 0; fwd.normalize()
        mid, f = face_fwd(arm); f.z = 0; f.normalize()
        cp = Vector((mid.x + f.x * 3.3, mid.y + f.y * 3.3, 1.25))
        cam(cp, (hp.x, hp.y, 1.0), 45)
        shot(f'11_body_{nm}')
os._exit(0)
