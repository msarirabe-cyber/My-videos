import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nylib import *
sc = new_scene(1, 40); world((0.6, 0.65, 0.72), 1.0); sun((30, 0, 30), 3.0)
arm, ms = load_shark('SHARK', 6.0); bpy.context.view_layer.update()
for b in ('Head','Upper Jaw','Tail.003','Main Control'):
    h,t = bone_world(arm,b,1); print(b, tuple(round(x,2) for x in h), tuple(round(x,2) for x in t))
lo, hi = build34.eval_bbox(ms); print(lo, hi); c=(lo+hi)/2
cam = bpy.data.objects.new('C', bpy.data.cameras.new('C')); sc.collection.objects.link(cam); sc.camera = cam
for nm,d in (('x',Vector((10,0,0))),('top',Vector((0,0,12)))):
    cam.location=c+d; cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); cam.data.lens=30
    sc.render.engine='CYCLES'; sc.cycles.samples=8; sc.render.resolution_x=640; sc.render.resolution_y=360
    sc.render.filepath=X+'/stills/sh_%s.png'%nm; bpy.ops.render.render(write_still=True)
