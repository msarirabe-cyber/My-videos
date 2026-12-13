"""quick gorilla check: mouth, trajectory, small renders.  python test_gorilla.py -- OUTDIR"""
import bpy, sys, os
sys.path.insert(0, '/home/user/My-videos/gorilla_short/scripts')
import g_gorilla as GG
from mathutils import Vector
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
out = {}; arm = GG.build(out); sc.frame_end = 372
sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.render.resolution_x = 270; sc.render.resolution_y = 360
w = bpy.data.worlds.new('w'); sc.world = w; w.color = (0.7, 0.7, 0.7)
L = bpy.data.objects.new('L', bpy.data.lights.new('L', 'SUN')); sc.collection.objects.link(L); L.rotation_euler = (0.9, 0.3, 2.6); L.data.energy = 4
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); sc.collection.objects.link(cam); sc.camera = cam; cd.lens = 28
pb = arm.pose.bones; Wm = arm.matrix_world
for f in list(range(1, 373, 12)) + list(range(GG.fr(11.0), GG.fr(14.6), 6)):
    sc.frame_set(f); h = Wm @ pb['mixamorig:Hips'].head; hd = Wm @ pb['mixamorig:Head'].head
    print(f'GTRAJ t={(f-1)/24:5.2f} hip=({h.x:5.2f},{h.y:5.2f},{h.z:4.2f}) head={hd.z:4.2f} LH={(Wm @ pb["mixamorig:LeftHand"].head).z:4.2f} RH={(Wm @ pb["mixamorig:RightHand"].head).z:4.2f}')
for t in (0.3, 1.2, 2.6, 4.0, 5.8, 7.6, 9.5, 11.0, 11.8, 12.8, 13.4, 15.0):
    f = GG.fr(t); sc.frame_set(f); h = Wm @ pb['mixamorig:Hips'].head
    cam.location = Vector((h.x, h.y, 0)) + Vector((1.6, 3.4, 1.4)); cam.rotation_euler = (Vector((h.x, h.y, 1.0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = f'{OUT}/g{t:05.2f}.png'; bpy.ops.render.render(write_still=True)
sys.stdout.flush(); os._exit(0)
