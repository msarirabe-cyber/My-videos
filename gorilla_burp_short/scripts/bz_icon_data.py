"""Screen positions of the burping mouths (Jake 7.9-8.6 / 9.6-10.3 s, G3 11.06-11.78 s) for the vibration icon.
usage: python bz_icon_data.py SCENE.blend OUT.json"""
import bpy, sys, json
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); sc = bpy.context.scene; cam = sc.camera
fr = lambda t: round(t * 24) + 1
J = [o for o in bpy.data.objects if o.type == 'ARMATURE' and 'CC_Base_Head' in o.pose.bones][0]
G = bpy.data.objects['Gorilla_G3']
W = [('jake', 7.9, 8.6), ('jake', 9.6, 10.3), ('g3', 11.06, 11.78)]
out = {}
for who, t0, t1 in W:
    for f in range(fr(t0), fr(t1) + 1):
        sc.frame_set(f)
        if who == 'jake':
            pb = J.pose.bones; m = J.matrix_world @ pb['CC_Base_UpperJaw'].head; hd = J.matrix_world @ pb['CC_Base_Head'].head
            fwd = (m - hd); fwd.z = 0; fwd.normalize(); m = m + fwd * 0.04 + Vector((0, 0, -0.025)); size = 0.10
        else:
            pb = G.pose.bones; jh = G.matrix_world @ pb['Jaw'].head; jt = G.matrix_world @ pb['Jaw'].tail; hd = G.matrix_world @ pb['mixamorig:Head'].head
            fwd = (jh - hd); fwd.z = 0; fwd.normalize(); m = jt.lerp(jh, 0.4) + fwd * 0.06; size = 0.16
        c = cam.matrix_world.translation; facing = fwd.dot((c - m).normalized())
        p = world_to_camera_view(sc, cam, m); q = world_to_camera_view(sc, cam, m + cam.matrix_world.to_3x3() @ Vector((size, 0, 0)))
        if p.z <= 0 or (who == 'g3' and facing < -0.5) or not (-0.05 < p.x < 1.05 and -0.05 < p.y < 1.05): continue
        k = (f - fr(t0)) / max(1, fr(t1) - fr(t0))
        out[f] = dict(x=p.x, y=1 - p.y, s=abs(q.x - p.x), who=who, k=k)
json.dump(out, open(a[1], 'w')); print('ICON frames', len(out))
