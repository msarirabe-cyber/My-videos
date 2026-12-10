"""pigeon_short stills checkpoint: the set with the pigeon, from the plan's main framings, in BOTH looks.
clean = EEVEE 540x960 with depth of field (Zack D look); ps1 = 270x480 + low-res textures + vertex wobble + 15-bit dither, x2.
usage: stills_p.py -- OUT_DIR"""
import sys, os, math, bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
from mathutils import Vector
import set_p, ps1
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.eevee.taa_render_samples = 16
room = set_p.room(); tv_root, tv_meshes, scr = set_p.retro_tv()
set_p.tv_screen(scr, f'{set_p.VID}/textures/tv/tv_0012.png')
rig, body = set_p.pigeon(); L = set_p.lights(rig)
head = lambda: rig.matrix_world @ rig.pose.bones['Chicken_Head_JawSHJnt'].head
eye = head() + Vector((0, -0.01, 0.0)); scr_c = sum((set_p.bbox([scr])[i] for i in (0, 1)), Vector()) / 2
cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = 0.01
SHOTS = [  # name, cam location, look at, lens, focus point  (FOCUS of each)
    ('1_eye_close', eye + Vector((0.10, 0.06, 0.02)), eye, 46, eye),                                     # shot 1 start: pigeon's eye
    ('2_over_shoulder_tv', head() + Vector((0.07, 0.22, 0.05)), scr_c, 35, scr_c),          # shot 2: over its shoulder to the TV
    ('5_our_view_sofa', Vector((1.95, -0.75, 1.10)), scr_c + Vector((0, 0, -0.10)), 30, scr_c),            # shot 5: our view from the sofa
    ('7_low_side', set_p.PIG_POS + Vector((0.55, 0.55, 0.10)), set_p.PIG_POS + Vector((-0.05, -0.55, 0.30)), 26, head()),   # shot 7: pigeon + TV
]
def render(path, w, h):
    sc.render.resolution_x, sc.render.resolution_y = w, h; sc.render.filepath = path; bpy.ops.render.render(write_still=True)
for look in ('clean', 'ps1'):
    if look == 'ps1':
        objs = [o for o in bpy.data.objects if o.type == 'MESH']
        ps1.textures([o for o in objs if o is not body], 128); ps1.textures([body], 512); ps1.wobble([o for o in objs if o not in (body,)], 0.004)
    for name, loc, at, lens, foc in SHOTS:
        cam.location = loc; cam.rotation_euler = (at - loc).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
        cam.data.dof.use_dof = (look == 'clean'); cam.data.dof.focus_distance = (foc - loc).length; cam.data.dof.aperture_fstop = 2.8
        if look == 'clean':
            render(f'{OUT}/clean_{name}.png', 540, 960)
        else:
            lo = f'{OUT}/lo_{name}.png'; render(lo, 270, 480)
            Image.fromarray(ps1.post_array(np.array(Image.open(lo).convert('RGB')), (540, 960))).save(f'{OUT}/ps1_{name}.png'); os.remove(lo)
sheet = Image.new('RGB', (540 * len(SHOTS), 960 * 2))
for r, look in enumerate(('clean', 'ps1')):
    for i, s in enumerate(SHOTS): sheet.paste(Image.open(f'{OUT}/{look}_{s[0]}.png'), (540 * i, 960 * r))
sheet.save(f'{OUT}/set_sheet_both_looks.png')
os._exit(0)
