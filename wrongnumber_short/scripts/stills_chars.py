import bpy, sys, math
sys.path.insert(0, '/home/user/My-videos/wrongnumber_short/scripts')
import lib, chars, mocap
from mathutils import Vector
OUT = '/home/user/My-videos/wrongnumber_short/stills/'
import os; os.makedirs(OUT, exist_ok=True)
lib.reset()
lib.render_setup((1080, 1080), 20)
lib.world_hdri(lib.TEX + 'belfast_sunset_puresky_1k.hdr', 0.4, tint=(0.6, 0.7, 1.0))
lib.area('key', (-2, -4, 3.0), (0, 0, 1.2), 450, (1, 0.93, 0.85), 2.5)
lib.area('rim', (3, 3, 2.5), (0, 0, 1.3), 350, (0.7, 0.8, 1.0), 1.5)
lib.area('fill', (3, -3, 1.5), (0, 0, 1.0), 100, (1, 1, 1), 2.0)
lib.box_obj('floor', (0, 0, -0.01), (30, 30, 0.02), lib.mat('fl', (0.25, 0.25, 0.27), 0.7))
lib.box_obj('wall', (0, 6, 3), (30, 0.1, 6), lib.mat('wl', (0.18, 0.22, 0.3), 0.8))
cast = [('idiot', chars.idiot('Idiot')), ('officer', chars.fool('officer', 'Officer')), ('officer2', chars.fool('officer2', 'Officer2')),
        ('det1', chars.fool('det1', 'Det1')), ('det2', chars.fool('det2', 'Det2'))]
xs = [-2.4, -1.2, 0, 1.2, 2.4]
for (k, c), x in zip(cast, xs):
    lib.place_char(c, x, 0)
    seq = mocap.Sequence(); seq.add('idle_still', 0.5, 3.0)
    mocap.apply(c.arm, seq, start_frame=1, at=(x, 0), heading=0)
bpy.context.scene.frame_set(20)
cam = lib.camera('C', 35)
lib.look(cam, (0, -8.5, 1.3), (0, 0, 0.95))
bpy.context.scene.render.resolution_x = 1600; bpy.context.scene.render.resolution_y = 900
bpy.context.scene.render.filepath = OUT + '01_cast.png'; bpy.ops.render.render(write_still=True)
bpy.context.scene.render.resolution_x = 1080; bpy.context.scene.render.resolution_y = 1080
for (k, c), x in zip(cast, xs):
    cam.data.lens = 50
    lib.look(cam, (x, -1.05, 1.66), (x, 0, 1.62))
    bpy.context.scene.render.filepath = OUT + '02_face_%s.png' % k; bpy.ops.render.render(write_still=True)
