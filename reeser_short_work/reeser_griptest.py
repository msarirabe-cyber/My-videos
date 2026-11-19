"""quick grip check: pose the landlady at the knob (k=1) and report fingertip distances to the ball + render 2 views"""
import bpy, sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
from reeser_set import *
from reeser_chars import Landlady
import reeser_anim as RA
from chars import remap
from keith_chars import snap_h
OUT = sys.argv[-1]; os.makedirs(OUT, exist_ok=True)
for a in sys.argv:
    if a.startswith('GRIP='): RA.GRIP.update(json.loads(a[5:]))
R = build_room(); door, ko = R['door'], R['knob_out']; hall = hallway(); bpy.context.view_layer.update()
kb = ko.matrix_world @ Vector((0.062, 0, 0))
L = Landlady(); yaw = -math.pi / 2; stand = Vector((kb.x + 0.27, kb.y - 0.22, 0))
pose, _ = RA.body_pose(L, 0.0, 0.0, 14.5, (0, -0.32)); pose = remap(pose, L.map); pose['yaw'] = yaw; pose['loc'] = stand - L.hips_xy()
snap_h(L.P, pose, L.feet, lambda x, y: 0.0); RA.grip_knob_right(L, pose, yaw, kb, 1.0); RA.resolve_knob_contact(L, pose, kb); bpy.context.view_layer.update()
arm = L.arm; W = arm.matrix_world
ds = []
for f in ('thumb', 'index', 'middle', 'ring', 'pinky'):
    for j, end in ((2, 'head'), (3, 'head'), (3, 'tail')):
        p_ = W @ getattr(arm.pose.bones[f'RightHand{f.capitalize()}{j}'], end); ds.append((f, j, end, round((p_ - kb).length - 0.03, 3)))
print('TIPS', [d[3] for d in ds if d[2] == 'tail'], 'SCORE', round(sum(abs(d[3] - 0.012) for d in ds if d[1] == 3) / 10, 4))
import numpy as np
dg = bpy.context.evaluated_depsgraph_get(); be = L.meshes[0].evaluated_get(dg); bmsh = be.to_mesh()
Pv = np.array([L.meshes[0].matrix_world @ v.co for v in bmsh.vertices]); be.to_mesh_clear()
dd = np.linalg.norm(Pv - np.array(kb), axis=1)
print('HANDMESH inside-ball', int((dd < 0.029).sum()), 'deepest', round(0.03 - float(dd.min()), 4), 'within 1cm', int(((dd >= 0.029) & (dd < 0.04)).sum()))
from collections import Counter
b0 = L.meshes[0]; gn = {g.index: g.name for g in b0.vertex_groups}; cnt = Counter()
for i in np.where(dd < 0.029)[0]:
    v = b0.data.vertices[int(i)]; gmax = max(v.groups, key=lambda g: g.weight); cnt[gn[gmax.group]] += 1
print('INSIDE by bone', dict(cnt))
print('DOORX verts past door face', int(((Pv[:, 0] < 4.588) & (np.abs(Pv[:, 1] - (-3.05)) < 0.45) & (Pv[:, 2] < 2.0)).sum()), 'min x', round(float(Pv[:, 0].min()), 4))
print('PALM', round(((W @ arm.pose.bones['RightHand'].head) - kb).length, 3))
import os as _o, itertools
Sh_ = W @ arm.pose.bones['RightArm'].head; Wr_ = W @ arm.pose.bones['RightHand'].head
print('DIAG2 sh-wrist', round((Sh_-Wr_).length,3), 'wrist-ball', round((Wr_-kb).length,3), 'wrist rel ball', tuple(round(x,3) for x in (Wr_-kb)))
if _o.environ.get('MGRID'):
    import numpy as np
    res = []; b0 = L.meshes[0]
    for po, al, cu, hl, c1 in itertools.product((-0.02, -0.03, -0.04), (0.065, 0.085, 0.105), (1.6, 2.0, 2.4), (0.8, 1.0), (1.0, 1.3)):
        pf = -0.1; hu = 0.0; RA.GRIP.update(dict(palm_off=po, along=al, curl=cu, c1=c1, hu=hu, pf=pf, pu=-1.0, hf=0.5, hl=hl))
        pose, _ = RA.body_pose(L, 0.0, 0.0, 14.5, (0, -0.32)); pose = remap(pose, L.map); pose['yaw'] = yaw; pose['loc'] = stand - L.hips_xy()
        snap_h(L.P, pose, L.feet, lambda x, y: 0.0); RA.grip_knob_right(L, pose, yaw, kb, 1.0); L.P.apply(pose); bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get(); be = b0.evaluated_get(dg); bm_ = be.to_mesh()
        Pv = np.array([b0.matrix_world @ v.co for v in bm_.vertices]); be.to_mesh_clear()
        dd = np.linalg.norm(Pv - np.array(kb), axis=1)
        depth = max(0.0, 0.0305 - float(dd.min())); near = int(((dd > 0.0305) & (dd < 0.036)).sum())
        ds = [(W @ getattr(arm.pose.bones[f'RightHand{f}{j}'], e) - kb).length - 0.03 for f in ('Index', 'Middle', 'Ring', 'Pinky') for j, e in ((2, 'head'), (3, 'head'), (3, 'tail'))]
        sc_ = sum(abs(d - 0.011) for d in ds) / len(ds) + 4 * depth - 0.0002 * min(near, 60)
        res.append((round(sc_, 4), po, al, cu, hl, c1, round(depth, 4), near, round(sum(ds) / len(ds), 3)))
    res.sort()
    for r in res[:6]: print('MBEST', r)
    raise SystemExit
if _o.environ.get('TGRID'):
    res = []
    for th, tx, ty, tz in itertools.product((0.4, 0.8, 1.2), (-0.6, -0.2, 0.2, 0.6, 1.0), (-0.6, 0.0, 0.6), (0.3, 0.7, 1.2)):
        RA.GRIP.update(dict(thumb=th, tx=tx, ty=ty, tz=tz))
        pose, _ = RA.body_pose(L, 0.0, 0.0, 14.5, (0, -0.32)); pose = remap(pose, L.map); pose['yaw'] = yaw; pose['loc'] = stand - L.hips_xy()
        snap_h(L.P, pose, L.feet, lambda x, y: 0.0); RA.grip_knob_right(L, pose, yaw, kb, 1.0); L.P.apply(pose); bpy.context.view_layer.update()
        ds = [(W @ getattr(arm.pose.bones[f'RightHandThumb{j}'], e) - kb).length - 0.03 for j, e in ((2, 'head'), (3, 'head'), (3, 'tail'))]
        res.append((round(sum(abs(d - 0.01) for d in ds) / 3 + 3 * sum(max(0, -d) for d in ds), 4), th, tx, ty, tz, [round(d, 3) for d in ds]))
    res.sort()
    for r in res[:5]: print('TBEST', r)
    raise SystemExit
if _o.environ.get('GRID'):
    res = []
    for po, al, cu, c1, hu in itertools.product((0.02, 0.03, 0.04), (0.05, 0.07, 0.09, 0.11), (1.4, 1.7, 2.0), (0.6, 0.9), (0.1, 0.25, 0.4)):
        RA.GRIP.update(dict(palm_off=po, along=al, curl=cu, c1=c1, hu=hu))
        pose, _ = RA.body_pose(L, 0.0, 0.0, 14.5, (0, -0.32)); pose = remap(pose, L.map); pose['yaw'] = yaw; pose['loc'] = stand - L.hips_xy()
        snap_h(L.P, pose, L.feet, lambda x, y: 0.0); RA.grip_knob_right(L, pose, yaw, kb, 1.0); L.P.apply(pose); bpy.context.view_layer.update()
        ds = []
        for f in ('index', 'middle', 'ring', 'pinky'):
            for j, end in ((2, 'head'), (3, 'head'), (3, 'tail')):
                p_ = W @ getattr(arm.pose.bones[f'RightHand{f.capitalize()}{j}'], end); ds.append((p_ - kb).length - 0.03)
        pen = sum(max(0, -d) for d in ds) * 3                 # no finger inside the ball
        sc_ = sum(abs(d - 0.01) for d in ds) / len(ds) + pen
        res.append((round(sc_, 4), po, al, cu, c1, hu, round(min(ds), 3), round(max(ds), 3)))
    res.sort()
    for r in res[:6]: print('BEST', r)
    raise SystemExit
if _o.environ.get('NORENDER'): raise SystemExit
interior_light(); render_setup((360, 360), 12); cam = cam_obj(50)
for i, off in enumerate((Vector((0.36, 0.12, 0.06)), Vector((0.3, 0.1, -0.2)), Vector((0.34, 0.16, 0.22)))):
    aim(cam, kb + off, kb); bpy.context.scene.render.filepath = os.path.join(OUT, f'grip{i}.jpg'); bpy.ops.render.render(write_still=True)
Sh = W @ arm.pose.bones['RightArm'].head; Wr = W @ arm.pose.bones['RightHand'].head
print('DIAG shoulder', tuple(round(x,3) for x in Sh), 'wrist', tuple(round(x,3) for x in Wr), 'ball', tuple(round(x,3) for x in kb), 'armlen', round(L.armlen,3), 'sh-ball', round((Sh-kb).length,3))
