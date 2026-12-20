"""Side-by-side test: Solo's clip drives one cast face; renders the character at given clip times.
usage: python test_clip.py -- <who> <cap.json> <outprefix> <gain> t1 t2 ..."""
import bpy, sys, os, math, json
from mathutils import Vector
sys.path[:0] = ['/home/user/My-videos/bokito_video/scripts', '/home/user/My-videos/bokito_video/facecap']
import bk_cast as C, apply_face as AF
a = sys.argv[sys.argv.index('--') + 1:]
who, cap, outp, gain = a[0], a[1], a[2], float(a[3]); ts = [float(x) for x in a[4:]]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = 30
c = {'yvonne': C.yvonne, 'husband': C.husband, 'keeper': lambda: C.keeper(0), 'reporter': C.reporter}[who]()
arm = c['arm']; sc.render.fps = 30; sc.render.fps_base = 1.0
AF.apply(c, cap, 1, smooth=1.0, gain=gain, neutral=(0.0, 0.4))
hb = next(b for b in arm.pose.bones if b.name.split(':')[-1] in ('Head', 'CC_Base_Head'))
sc.frame_set(1); hp = arm.matrix_world @ hb.head; tgt = Vector((hp.x, hp.y - 0.03, hp.z + 0.085))
cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
cam.location = tgt + Vector((0.0, -1.05, 0.02)); cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam_d.lens = 85
for nm, loc, e in (('key', (-1.4, -1.5, 0.6), 200), ('fill', (1.4, -1.4, 0.1), 70), ('rim', (0.6, 1.6, 0.9), 150)):
    L = bpy.data.lights.new(nm, 'AREA'); L.energy = e; L.size = 1.5; o = bpy.data.objects.new(nm, L); sc.collection.objects.link(o)
    o.location = tgt + Vector(loc); o.rotation_euler = (tgt - o.location).to_track_quat('-Z', 'Y').to_euler()
w = bpy.data.worlds.new('w'); w.use_nodes = True; sc.world = w; w.node_tree.nodes['Background'].inputs[0].default_value = (0.75, 0.76, 0.78, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 0.35
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
sc.render.resolution_x = 540; sc.render.resolution_y = 540
for t in ts:
    sc.frame_set(1 + int(round(t * 30))); sc.render.filepath = f'{outp}_{t:.1f}.png'; bpy.ops.render.render(write_still=True)
sys.stdout.flush(); os._exit(0)
