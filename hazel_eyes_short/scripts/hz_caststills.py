"""hazel_eyes_short - cast stills: the hazel-eyed red-haired woman and the teen boy (front / side / back), her eye
close-up and his nose clip close-up. Both stand in a real standing idle (CMU 111_28), daylight, the square's paving.
usage: python hz_caststills.py -- OUTDIR [W H SAMPLES]   env ONLY=name,name"""
import bpy, sys, os, math
REPO = '/home/user/My-videos/'
sys.path[:0] = [REPO + 'hazel_eyes_short/scripts', REPO + 'one_in_a_million_short/scripts', REPO + 'blue_eyes_short/scripts', REPO + 'mocap']
import om_common as C, mocap, hz_cast, om_set
from mathutils import Vector as V
a = sys.argv[sys.argv.index('--') + 1:]
OUT = a[0]; W, H, SAMP = (int(a[1]), int(a[2]), int(a[3])) if len(a) > 3 else (1080, 1920, 64)
bpy.ops.wm.read_factory_settings(use_empty=True)
cam = C.render_setup(W, H, SAMP); sc = bpy.context.scene
C.sunny_world(); om_set.paving(size=80.0)
import hz_quality; hz_quality.raise_quality(sc)
WX, TX = (0.0, 0.0), (6.0, 0.0)
rig, body = hz_cast.load_woman()
r2, tarm, tms = hz_cast.load_teen()
r2.location.x += TX[0]; bpy.context.view_layer.update()
clip = hz_cast.nose_clip(tarm, tms)
import be_scene as BS
sc.frame_start, sc.frame_end = 1, 60
for arm, at in ((rig, WX), (tarm, TX)):
    import hz_scene
    seq, _ = hz_scene.calm_idle(3.0)
    res = mocap.apply(arm, seq, start_frame=1, at=at, heading=0.0)
    BS.fix_knees(res)
F = 30; sc.frame_set(F)
sc.frame_set(F); bpy.context.view_layer.update()
def bw(arm, nm):
    pb = arm.pose.bones.get(nm) or arm.pose.bones.get('mixamorig:' + nm); return arm.matrix_world @ pb.head
def show(who):
    for arm_, ms_ in ((rig, body), (tarm, tms)):
        hide = who is not None and arm_ is not who
        for o in list(ms_) + [arm_] + ([clip] + list(clip.children) if arm_ is tarm else []): o.hide_render = hide
def shot(name, loc, tgt, lens, dof=None):
    only = os.environ.get('ONLY')
    if only and name not in only.split(','): return
    show(rig if name.startswith('woman') else tarm)
    C.aim(cam, loc, tgt, lens)
    cam.data.dof.use_dof = dof is not None
    if dof: cam.data.dof.focus_distance = (V(loc) - V(tgt)).length; cam.data.dof.aperture_fstop = dof
    sc.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True); print('STILL', name, flush=True)
os.makedirs(OUT, exist_ok=True)
for who, arm, (x, y), hgt in (('woman', rig, WX, 1.68), ('teen', tarm, TX, 1.75)):
    c = V((x, y, hgt * 0.53))
    shot(f'{who}_front', c + V((0, -4.2, 0.25)), c, 50)
    shot(f'{who}_side', c + V((4.2, 0, 0.25)) if who == 'teen' else c + V((-4.2, 0, 0.25)), c, 50)
    shot(f'{who}_back', c + V((0, 4.2, 0.35)), c, 50)
# her face and hazel eye
eyeR = rig.matrix_world @ rig.pose.bones['Bip01 REyeBlinkTop'].head
hd = bw(rig, 'Head')
shot('woman_face', hd + V((0.12, -0.75, 0.10)), hd + V((0, -0.06, 0.06)), 75, dof=4.0)
shot('woman_hazel_eye', eyeR + V((0.0, -0.13, 0.0)), eyeR + V((0, 0, -0.004)), 50, dof=5.6)
# his face, and the nose clip close
th = bw(tarm, 'Head')
shot('teen_face', th + V((-0.10, -0.80, 0.12)), th + V((0, -0.05, 0.07)), 75, dof=4.0)
nose = clip.matrix_world.translation
pads = [o for o in bpy.data.objects if o.name.startswith('clip_pad')]
nc = sum((o.matrix_world.translation for o in pads), V()) / len(pads)
shot('teen_nose_clip', nc + V((-0.07, -0.20, 0.035)), nc + V((0, 0, 0.004)), 60, dof=5.6)
shot('teen_nose_clip_side', nc + V((-0.20, -0.08, 0.02)), nc, 60, dof=5.6)
os._exit(0)
