"""Check stills from the saved scene: grip close-ups (3 angles), face close-ups at the story beats, story frames.
usage: python checkshots.py -- scene.blend outdir"""
import sys, os, math, json
import bpy
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); OUT = a[1]; os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene; mom = bpy.data.objects['Mom']; cam = sc.camera
cam.animation_data_clear(); cam.data.animation_data_clear()
sc.render.resolution_x, sc.render.resolution_y = 480, 480; sc.cycles.samples = 24
sc.render.image_settings.file_format = 'JPEG'
FPS = 30; F = lambda t: round(t * FPS) + 1
W = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'croc_words.json')))
W = W if isinstance(W, list) else W['words']
ws = lambda k: [w['start'] for w in W if w['word'].lower().strip(',.') == k][0]
def head_axes():
    m = (mom.matrix_world @ mom.pose.bones['Head'].matrix).to_3x3()
    rest = (mom.matrix_world @ mom.data.bones['Head'].matrix_local).to_3x3()
    return m.col[1].normalized()                  # Rocketbox head: local Y = face forward
def shot(name, f, loc, tgt, lens):
    sc.frame_set(f); cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
    sc.render.filepath = os.path.join(OUT, name + '.jpg'); bpy.ops.render.render(write_still=True); print('shot', name, f, flush=True)
mode = a[2] if len(a) > 2 else 'all'
if mode in ('all', 'grip'):
    for f in (F(6.6), F(7.6), F(ws('eyes') + 0.05)):
        sc.frame_set(f)
        h = mom.matrix_world @ mom.pose.bones['RightHandMiddle1'].head
        for i, off in enumerate((Vector((0.25, -0.12, 0.08)), Vector((-0.22, -0.15, 0.1)), Vector((0.02, 0.05, 0.28)))):
            shot('grip_f%d_%d' % (f, i), f, h + off, h, 50)
if mode in ('all', 'face'):
    for nm, t in (('fear', 1.0), ('effort', ws('body')), ('worry', 5.0), ('determined', ws('sharp')), ('strike', ws('eyes')), ('concern', ws('only')), ('relief', ws('welcome') + 0.3)):
        f = F(t); sc.frame_set(f)
        hp = mom.matrix_world @ mom.pose.bones['Head'].head + Vector((0, 0, 0.08)); fw = head_axes(); fw.z = 0; fw.normalize()
        shot('face_%s' % nm, f, hp + fw * 0.6 + Vector((0, 0, -0.05)), hp, 70)
if mode in ('all', 'wide'):
    for t in (2.5, 4.4, 6.6, 7.6, 8.4, ws('eyes') + 0.05, 9.6, 12.0, 14.5):
        f = F(t); sc.frame_set(f)
        c = mom.matrix_world @ mom.pose.bones['Spine1'].head
        shot('wide_%04d' % f, f, c + Vector((1.6, -1.9, 0.7)), c + Vector((0, -0.3, -0.25)), 28)
sys.stdout.flush(); os._exit(0)
