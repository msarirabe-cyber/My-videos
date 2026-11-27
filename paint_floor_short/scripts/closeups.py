"""close-up stills from the built scene: python closeups.py -- in.blend outdir"""
import bpy, sys, os, math, numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); out = a[1]; os.makedirs(out, exist_ok=True)
sc = bpy.context.scene; arm = bpy.data.objects['Fool']
cam = bpy.data.objects.new('CU', bpy.data.cameras.new('CU')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_width = 36
sc.render.resolution_x, sc.render.resolution_y = int(a[2]) if len(a) > 2 else 540, int(int(a[2]) * 16 / 9) if len(a) > 2 else 960
sc.cycles.samples = int(os.environ.get("SAMPLES", 16))
views = [s.split(':') for s in a[3:]]   # name:frame:target(bone|hands|seat):dist:az:el:lens
def tgt(kind, f):
    sc.frame_set(f)
    if kind == 'hands':
        pr = arm.matrix_world @ arm.pose.bones['hand.R'].tail; pl = arm.matrix_world @ arm.pose.bones['hand.L'].tail
        return (pr + pl) / 2
    if kind in ('hand.R', 'hand.L', 'Head', 'Hips', 'Spine2'):
        return arm.matrix_world @ arm.pose.bones[kind].tail
    return Vector(tuple(map(float, kind.split(','))))
for name, f, kind, d, az, el, lens in views:
    f = int(f); t = tgt(kind, f); sc.frame_set(f)
    az, el = math.radians(float(az)), math.radians(float(el))
    p = t + float(d) * Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    cam.location = p; cam.rotation_euler = (t - p).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = float(lens)
    sc.render.filepath = f'{out}/{name}.png'; bpy.ops.render.render(write_still=True)
