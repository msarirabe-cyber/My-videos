import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import importlib, set as S
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
out = sys.argv[-1]
scn = bpy.context.scene
scn.render.engine = 'CYCLES'; scn.cycles.samples = 24; scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = 540, 960
S.build_room(); S.build_walls(); S.build_window(); S.build_stairs(); S.build_outside(); S.place_police_car()
L = S.lights_night(scn)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); scn.collection.objects.link(cam); scn.camera = cam
views = [((0.5, -1.8, 1.5), (4.5, -2.45, 1.3), 24), ((2.5, -1.2, 1.6), (-1.7, -3.0, 1.4), 20),
         ((3.8, -2.3, 1.4), (16.5, -3.0, 0.8), 28), ((4.0, -0.4, 1.4), (1.8, -4.8, 0.9), 22)]
for i, (loc, tgt, lens) in enumerate(views):
    cam.data.lens = lens; cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    scn.render.filepath = f'{out}/set_{i}.png'; bpy.ops.render.render(write_still=True)
