"""Round-trip test: the captured weights of Yvonne's expression renders (fc_test.json) drive every human cast member;
one close-up per expression per character -> wip. usage: python test_roundtrip.py -- <who> <cap.json> <outdir>"""
import bpy, sys, os, math, json
from mathutils import Vector
sys.path[:0] = ['/home/user/My-videos/bokito_video/scripts', '/home/user/My-videos/bokito_video/facecap']
import bk_cast as C, apply_face as AF, mocap
who, cap, outd = sys.argv[sys.argv.index('--') + 1:][:3]
os.makedirs(outd, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = 30
c = {'yvonne': C.yvonne, 'husband': C.husband, 'keeper': lambda: C.keeper(0), 'reporter': C.reporter}[who]()
arm, ms = c['arm'], c['ms']
tg, missing = AF.targets(c)
print('TARGETS', who, 'covered', 52 - len(missing), 'missing', missing, flush=True)
d = json.load(open(cap)); names = [f['name'] for f in d['frames']]
AF.apply(c, cap, 1, smooth=0, gain=1.0)
cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
hb = next(b for b in arm.pose.bones if b.name.split(':')[-1] in ('Head', 'CC_Base_Head'))
sc.frame_set(1); hp = arm.matrix_world @ hb.head; tgt = Vector((hp.x, hp.y - 0.03, hp.z + 0.085))
cam.location = tgt + Vector((-0.28, -1.05, 0.04)); cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam_d.lens = 85
for nm, loc, e in (('key', (-1.6, -1.4, 0.6), 220), ('fill', (1.4, -1.4, 0.1), 60), ('rim', (0.6, 1.6, 0.9), 160)):
    L = bpy.data.lights.new(nm, 'AREA'); L.energy = e; L.size = 1.5; o = bpy.data.objects.new(nm, L); sc.collection.objects.link(o)
    o.location = tgt + Vector(loc); o.rotation_euler = (tgt - o.location).to_track_quat('-Z', 'Y').to_euler()
w = bpy.data.worlds.new('w'); w.use_nodes = True; sc.world = w; w.node_tree.nodes['Background'].inputs[0].default_value = (0.5, 0.52, 0.55, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 0.3
sc.render.engine = 'CYCLES'; sc.cycles.samples = 32; sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.resolution_x = 600; sc.render.resolution_y = 600
for i, nm in enumerate(names):
    sc.frame_set(1 + i); sc.render.filepath = os.path.join(outd, f'{i:02d}_{nm}'); bpy.ops.render.render(write_still=True)
sys.stdout.flush(); os._exit(0)
