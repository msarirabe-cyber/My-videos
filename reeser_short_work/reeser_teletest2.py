"""render the landlady holding the telegram (letter hold) from 3 angles + pinch metrics"""
import bpy, sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
from reeser_set import interior_light, render_setup, cam_obj, aim
from reeser_chars import Landlady
from reeser_env import telegram
import reeser_anim as RA
from chars import remap
from keith_chars import snap_h
OUT = sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
for a in sys.argv:
    if a.startswith('TELE='): RA.TELE.update(json.loads(a[5:]))
L = Landlady(); env = telegram(); env.rotation_mode = 'XYZ'; yaw = 0.0; arm = L.arm; W = arm.matrix_world
pose, _ = RA.body_pose(L, 0.0, 0.0, 12.0, (0, 0.05)); pose = remap(pose, L.map); pose['yaw'] = yaw; pose['loc'] = -L.hips_xy()
snap_h(L.P, pose, L.feet, lambda x, y: 0.0); RA.hold_telegram_left(L, pose, yaw, 12.0); L.P.apply(pose); bpy.context.view_layer.update()
c = RA.place_telegram(L, env, 1); bpy.context.view_layer.update()
Mi = env.matrix_world.inverted()
for nm in ('LeftHandThumb3', 'LeftHandIndex2', 'LeftHandMiddle2', 'LeftHandRing2'):
    p = W @ arm.pose.bones[nm].tail; print('TELEZ', nm, round((Mi @ p).z, 4))
import numpy as np, itertools
if os.environ.get('TG'):
    res = []
    for tx, ty, tz, lift in itertools.product((-0.4, 0.0, 0.4, 0.8), (-0.8, -0.3, 0.3, 0.8), (0.2, 0.6, 1.0, 1.4), (0.018, 0.024)):
        RA.TELE.update(dict(tx=tx, ty=ty, tz=tz, lift=lift))
        pose, _ = RA.body_pose(L, 0.0, 0.0, 12.0, (0, 0.05)); pose = remap(pose, L.map); pose['yaw'] = yaw; pose['loc'] = -L.hips_xy()
        snap_h(L.P, pose, L.feet, lambda x, y: 0.0); RA.hold_telegram_left(L, pose, yaw, 12.0); L.P.apply(pose); bpy.context.view_layer.update()
        RA.place_telegram(L, env, 1); bpy.context.view_layer.update(); Mi = env.matrix_world.inverted()
        th = Mi @ (W @ arm.pose.bones['LeftHandThumb3'].tail); th2 = Mi @ (W @ arm.pose.bones['LeftHandThumb3'].head)
        dg = bpy.context.evaluated_depsgraph_get(); be = L.meshes[0].evaluated_get(dg); bm = be.to_mesh()
        V = np.array([Mi @ (L.meshes[0].matrix_world @ v.co) for v in bm.vertices]); be.to_mesh_clear()
        ins = int(((np.abs(V[:, 0]) < 0.095) & (np.abs(V[:, 1]) < 0.05) & (np.abs(V[:, 2]) < 0.002)).sum())
        on_env = abs(th.x) < 0.09 and abs(th.y) < 0.045
        sc_ = abs(th.z - 0.009) + 0.01 * ins + (0 if on_env else 0.05)
        res.append((round(sc_, 4), tx, ty, tz, lift, round(th.z, 4), ins, on_env))
    res.sort()
    for r in res[:6]: print('TG', r)
    raise SystemExit
dg = bpy.context.evaluated_depsgraph_get(); be = L.meshes[0].evaluated_get(dg); bm = be.to_mesh()
V = np.array([Mi @ (L.meshes[0].matrix_world @ v.co) for v in bm.vertices]); be.to_mesh_clear()
inside = (np.abs(V[:, 0]) < 0.095) & (np.abs(V[:, 1]) < 0.05) & (np.abs(V[:, 2]) < 0.0015)
print('TELE body verts inside envelope', int(inside.sum()))
bpy.ops.mesh.primitive_plane_add(size=20); interior_light(); render_setup((360, 360), 12); cam = cam_obj(50)
for i, off in enumerate((Vector((0.0, -0.45, 0.15)), Vector((0.35, -0.25, 0.25)), Vector((0.1, -0.2, 0.45)))):
    aim(cam, c + off, c); bpy.context.scene.render.filepath = os.path.join(OUT, f'tele{i}.jpg'); bpy.ops.render.render(write_still=True)
print('TELEN', tuple(round(x, 2) for x in (env.matrix_world.to_3x3() @ Vector((0, 0, 1)))))
