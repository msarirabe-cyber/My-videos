import bpy, sys, math
sys.path[:0] = ['/tmp/work/burp/scripts', '/home/user/My-videos/mocap', '/home/user/My-videos/gorilla_short/scripts', '/home/user/My-videos/assets/characters/cc_cast']
bpy.ops.wm.read_factory_settings(use_empty=True)
import bz_jake
from mathutils import Vector
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.frame_start, sc.frame_end = 1, 350
out = {}; bz_jake.build_jake(out)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
s = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); s.data.energy = 3; sc.collection.objects.link(s); s.rotation_euler = (0.6, 0.2, 2.4)
bpy.ops.wm.save_as_mainfile(filepath='/tmp/work/burp/jtest.blend')
import os, mocap
if os.environ.get('JCHECK'):
    rep = mocap.check(out['arm'], out['res'], every=2, verbose=False)
    print('SELF', {k: (v[0], round(v[1], 1), v[2][:6]) for k, v in rep['self'].items()})
    print('JOINTS', {k: (len(v) if hasattr(v, '__len__') else v) for k, v in rep['joints'].items()})
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 35
    sc.render.resolution_x, sc.render.resolution_y = 270, 480; sc.cycles.samples = 8
    arm = out['arm']
    for t in (7.6, 8.3, 9.9, 11.0):
        f = round(t * 24) + 1; sc.frame_set(f); h = arm.matrix_world @ arm.pose.bones['CC_Base_Hip'].head
        for k, off in (('front', Vector((0.3, 2.0, 0.3))), ('side', Vector((-2.0, 0.4, 0.3)))):
            cam.location = h + off; cam.rotation_euler = (h - cam.location).to_track_quat('-Z', 'Y').to_euler()
            sc.render.filepath = f'/tmp/work/burp/camtest/j_{t}_{k}.png'; bpy.ops.render.render(write_still=True)
