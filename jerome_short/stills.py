"""Checkpoint 1 stills for the Jerome Short. usage: python stills.py OUT_DIR [--samples N] [--only a,b]"""
import os, sys, math, time
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(REPO, 'shorts_common'))
import bpy
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
import kit, lib
from kit import fwd, left
import jerome_sets as js, jerome_chars as jc
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
OUT = argv[0] if argv else os.path.join(REPO, 'outputs', 'stills_jerome')
SAMPLES = int(argv[argv.index('--samples') + 1]) if '--samples' in argv else 24
ONLY = argv[argv.index('--only') + 1].split(',') if '--only' in argv else None
os.makedirs(OUT, exist_ok=True); t0 = time.time(); F = 1
def want(*n): return ONLY is None or any(x in ONLY for x in n)
def render(name, eye, tgt, lens, res=(540, 960)):
    s = bpy.context.scene; c = s.camera
    c.location = eye; c.rotation_euler = lib.look_rot(V(eye), V(tgt)); c.data.lens = lens
    s.render.resolution_x, s.render.resolution_y = res
    s.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
    print('STILL', name, round(time.time() - t0, 1), flush=True)
def new_scene():
    s = kit.setup_render(False); s.frame_set(F); s.cycles.samples = SAMPLES
    c = lib.camera('Still', 35); c.data.clip_end = 3000; s.camera = c
    return s
def bvh_of(objs):
    dg = bpy.context.evaluated_depsgraph_get(); Vv = []; P = []
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh(); b = len(Vv)
        Vv += [o.matrix_world @ v.co for v in me.vertices]; P += [[b + i for i in p.vertices] for p in me.polygons]; oe.to_mesh_clear()
    return BVHTree.FromPolygons(Vv, P)
def seat_jerome(j, seat_pt, yaw, surf, look=None, width=0.3, cover=[o for o in []], reach=0.4):
    jc.sit_pose(j, seat_pt, yaw, look=look); j.commit(F); j.finalize()
    off = jc.seat_offset(j, bvh_of(surf), F)
    j.root.location.z -= off - 0.001
    bpy.context.scene.frame_set(F); bpy.context.view_layer.update()
    j.sync(F); hp = j.root.matrix_world @ j.P('hips')
    return jc.drape_blanket(j, 'blanket', V((hp.x, hp.y, 0)), yaw, -width, width, -0.04, reach, cover or surf, F)

if want('beach', 'jerome', 'boy'):
    s = new_scene()
    B = js.beach_set(0, 10)
    yaw = math.radians(200)
    j = jc.make_jerome()
    seat_jerome(j, B['seat'] + V((0, -0.05, 0)), yaw, [B['rock']], look=fwd(yaw) + V((0, 0, -0.05)))
    k = jc.make_kid(); ky = math.radians(25)
    kit.stand(k, V((-2.2, -0.6, js.sand_z(-2.2, -0.6))), ky); kit.arms_hang(k, ky, curl=0.4); k.commit(F); k.finalize()
    s.frame_set(F)
    print('BUILD', round(time.time() - t0, 1), flush=True)
    hp = j.root.matrix_world @ j.P('hips')
    if want('beach'): render('a1_beach', (3.5, -7.0, 1.6), (0, 3.0, 1.0), 24)
    if want('jerome'):
        render('a2_jerome_beach', hp + fwd(yaw) * 2.3 + left(yaw) * 0.8 + V((0, 0, 0.35)), hp + V((0, 0, 0.1)), 40)
        render('a3_jerome_legs', hp + fwd(yaw) * 1.1 + left(yaw) * 0.6 + V((0, 0, 0.2)), hp + fwd(yaw) * 0.25 + V((0, 0, -0.05)), 45)
    if want('boy'):
        kh = k.root.matrix_world @ k.P('hips')
        render('b1_boy', kh + V((0.6, -1.9, 0.25)), kh + V((0, 0, 0.0)), 40)
if want('indoors', 'family'):
    s = new_scene()
    lib.world_color((0.05, 0.05, 0.06), 0.2)
    R = js.farmhouse_interior(V((0, -200, 0)))
    ch = R['chair']; bpy.context.view_layer.update()
    seat = ch.matrix_world @ V((0, 0.03, 0.46)); cy = ch.rotation_euler.z
    j = jc.make_jerome()
    seat_jerome(j, seat, cy, [o for o in ch.children if 'seat' in o.name], width=0.21, cover=[o for o in ch.children if o.type == 'MESH'], reach=0.31)
    fam = []
    if want('family'):
        for i, (kind, x) in enumerate((('man', -1.6), ('woman', -0.8), ('official', 0.8))):
            a = jc.villager(f'fam{i}', kind); fam.append(a)
    print('BUILD', round(time.time() - t0, 1), flush=True)
    hp = j.root.matrix_world @ j.P('hips')
    if want('indoors'):
        render('c1_jerome_indoors', hp + fwd(cy) * 2.0 + left(cy) * 0.9 + V((0, 0, 0.6)), hp + V((0, 0, 0.25)), 32)
    if want('family'):
        s2 = s
        for a, x in zip(fam, (-0.75, 0.0, 0.85)):
            kit.stand(a, V((x - 0.8, -199.6, 0)), 0.0); kit.arms_hang(a, 0.0, curl=0.4); a.commit(F); a.finalize()
        s.frame_set(F)
        render('d1_family_and_official', (-0.7, -202.3, 1.3), (-0.75, -199.6, 1.0), 26)
print('TOTAL', round(time.time() - t0, 1), flush=True)
