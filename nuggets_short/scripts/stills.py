"""checkpoint stills: python stills.py full.blend outdir"""
import os as _os; REPO = _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))))
import bpy, sys, math, numpy as np
from mathutils import Vector
sys.path.insert(0, REPO + '/nuggets_short/scripts')
import rig
blend, out = sys.argv[-2], sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 540, 960; sc.cycles.samples = 12
cam = bpy.data.objects.new('STILL', bpy.data.cameras.new('STILL')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.clip_start = 0.01


def bonepos(arm, name):
    import re
    b = [p for p in arm.pose.bones if re.sub(r'_\d+$', '', p.name).endswith(name)][0]
    return np.array(arm.matrix_world @ b.head)


def shot(name, frame, target, d, az, el, lens=40):
    sc.frame_set(frame)
    t = Vector(target); a, e = math.radians(az), math.radians(el)
    cam.location = t + d * Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
    cam.rotation_euler = (t - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
    sc.render.filepath = f'{out}/{name}.png'; bpy.ops.render.render(write_still=True)


W = bpy.data.objects['woman_arm']; C = bpy.data.objects['cashier_arm']; O = bpy.data.objects['officer_arm']
f_idle = 150
sc.frame_set(f_idle)
shot('01_woman', f_idle, bonepos(W, 'Hips') + [0, 0, -0.1], 2.6, -100, 6, 38)
sc.camera = bpy.data.objects['CAM']; sc.frame_set(rig.F(9.6)); sc.render.filepath = f'{out}/02_cashier.png'; bpy.ops.render.render(write_still=True); sc.camera = cam
sc.frame_set(600)
shot('03_officer', 600, bonepos(O, 'Hips') + [0, 0, -0.05], 2.8, -100, 6, 38)
shot('04_restaurant', f_idle, (-0.5, 0.8, 1.2), 5.0, 145, 14, 18)
shot('05_tray_nuggetboxes', f_idle, (2.95, -1.3, 1.0), 1.5, -175, 30, 32)
shot('06_cash', f_idle, (0.28, 0.02, 0.98), 0.5, -120, 50, 40)
shot('07_ticket_cash', 690, (0.33, 0.0, 0.98), 0.75, -150, 62, 35)
shot('08_register', f_idle, (0.62, 0.42, 1.15), 0.9, 30, 25, 40)
# phone pose A close-ups (frame 20: shot 1, phone at the ear)
sc.frame_set(20); h = np.array(bpy.data.objects['phone'].matrix_world.translation)
shot('09_phoneA_front', 20, h, 0.55, -20, 5, 50)
shot('10_phoneA_side', 20, h, 0.6, -90, 5, 50)
shot('11_phoneA_back', 20, h, 0.55, -150, 10, 50)
shot('12_phoneA_below', 20, h, 0.5, -55, -35, 50)
# phone pose B (tap)
pb = np.array(bpy.data.objects['phoneB'].matrix_world.translation) if False else None
f_tap = rig.F(16.75)
sc.frame_set(f_tap)
pb = np.array(bpy.data.objects['phoneB'].matrix_world.translation)
shot('13_phoneB_tap', f_tap, pb, 0.55, -100, 40, 45)
