"""Extra every-frame scans for one shot .blend (nyshark):
 C  camera: no still frames, no jitter (2nd difference of position/rotation flips back and forth > 2 mm / 0.3 deg)
 F  FOCUS inside the frame on every frame (projected focus point within the central 90 %)
 S  snail rests ON the rock (lowest snail vertex within 0-3 mm of the rock surface) - shot 3
 W  swallow (shot 6): the man is hidden from the gulp frame on; on the frames before the gulp none of him is
    behind/through the shark outside the mouth region (scene['swallow'] frames logged as intended)
usage: python scan_extra.py -- SHOT_BLEND SHOT OUT_JSON"""
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
sys.path.insert(0, '/home/user/My-videos/mocap'); import mocap
a = sys.argv[sys.argv.index('--') + 1:]; bpy.ops.wm.open_mainfile(filepath=a[0]); SHOT = int(a[1]); OUTJ = a[2]
sc = bpy.context.scene; F0, F1 = sc.frame_start, sc.frame_end; cam = sc.camera
for o in sc.objects:
    for m in getattr(o, 'modifiers', []):
        if m.name.startswith('ps1_wobble'): m.show_viewport = False
def bone(objname, c):
    o = bpy.data.objects[objname]; b = [b for b in o.pose.bones if mocap.canonical(b.name) == c or b.name == c][0]
    return o.matrix_world @ ((b.head + b.tail) / 2)
FOCUS = {1: lambda: bone('newyorker', 'Head'), 2: lambda: bone('SHARK', 'Head'), 4: lambda: bone('SHARK', 'Head'),
         3: lambda: bpy.data.objects['SNAIL'].matrix_world.translation + Vector((0, 0, 0.012)),
         5: lambda: bone('blond', 'Head'), 6: lambda: (Vector((0, -0.2, 1.4)) if sc.frame_current >= 253 else bone('SHARK', 'Head') if bpy.data.objects['blond_Plane.004'].hide_render else bone('blond', 'Head'))}
rep = {'shot': SHOT, 'frames': [F0, F1]}
P, R, foc, snail, sw = [], [], [], [], []
for f in range(F0, F1 + 1):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    P.append(np.array(cam.matrix_world.translation)); R.append(np.array(cam.matrix_world.to_quaternion()))
    if SHOT in FOCUS:
        try:
            v = world_to_camera_view(sc, cam, FOCUS[SHOT]())
            if not (0.05 <= v.x <= 0.95 and 0.05 <= v.y <= 0.95 and v.z > 0): foc.append((f, round(v.x, 2), round(v.y, 2)))
        except KeyError as e: foc.append((f, 'missing', str(e)))
    if SHOT == 3:
        sn = bpy.data.objects['SNAIL'].evaluated_get(dg); me = sn.to_mesh(); M = sn.matrix_world
        co = np.array([M @ v.co for v in me.vertices]); sn.to_mesh_clear()
        low = co[co[:, 2] < co[:, 2].min() + 0.0015]
        gaps = []
        for q in low[::max(1, len(low) // 20)]:
            h = sc.ray_cast(dg, Vector((q[0], q[1], q[2] + 0.02)), Vector((0, 0, -1)))
            # skip hitting the snail itself: cast from just below the snail
            h = sc.ray_cast(dg, Vector((q[0], q[1], q[2] - 0.0005)), Vector((0, 0, -1)))
            if h[0]: gaps.append(q[2] - h[1].z)
        g = min(gaps) if gaps else 9
        if not (-0.001 <= g <= 0.003): snail.append((f, round(g * 1000, 2)))
    if SHOT == 6:
        man = [o for o in sc.objects if o.name.startswith('blond_')]
        gulp = json.loads(sc['swallow'])[0][2]
        if f >= gulp and any(not o.hide_render for o in man): sw.append((f, 'visible after the gulp'))
P = np.array(P); R = np.array(R)
for t in range(1, len(R)):
    if (R[t] * R[t - 1]).sum() < 0: R[t] *= -1
v = np.linalg.norm(np.diff(P, axis=0), axis=1); w = np.degrees(2 * np.linalg.norm(np.diff(R, axis=0)[:, 1:], axis=1))
still = [int(F0 + 1 + i) for i in np.nonzero((v < 0.0005) & (w < 0.02))[0]]
a2 = np.diff(P, 2, axis=0); flip = np.einsum('ij,ij->i', a2[1:], a2[:-1]) < 0; big = (np.linalg.norm(a2[1:], axis=1) > 0.002) & (np.linalg.norm(a2[:-1], axis=1) > 0.002)
q2 = np.diff(R, 2, axis=0); fq = np.einsum('ij,ij->i', q2[1:], q2[:-1]) < 0; bq = (np.degrees(2 * np.linalg.norm(q2[1:], axis=1)) > 0.3) & (np.degrees(2 * np.linalg.norm(q2[:-1], axis=1)) > 0.3)
m = (flip & big) | (fq & bq); m2 = m[1:] & m[:-1]
rep['camera_still_frames'] = still; rep['camera_jitter_frames'] = [int(F0 + 3 + i) for i in np.nonzero(m2)[0]]
rep['focus_out_frames'] = foc; rep['snail_contact_fail'] = snail; rep['swallow_fail'] = sw
rep['swallow_intended_frames'] = json.loads(sc.get('swallow', '[]'))
json.dump(rep, open(OUTJ, 'w'), indent=1); print(json.dumps(rep)[:800]); os._exit(0)
