"""Checkpoint 1: stills of every character, the main sets and the key props"""
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import world as W, roles, props as P, mocap
from chars import bone
OUT = REPO + '/vent_short/stills'; os.makedirs(OUT, exist_ok=True)
only = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
t0 = time.time()

clear(); setup_render((540, 960), 24)
W.store(); lamps = W.street(); W.interior(); W.neighbors()
rz = W.STORE['roof_z']; fz = W.STORE['floor_z']; cz = W.STORE['ceil_z']
print('roof', rz, 'floor', fz, 'ceil', cz)
ladder, rungs = W.wall_ladder(4.78, 2.0, 0.34, rz + 0.1)
vent = W.roof_vent((1.2, 0.3, rz))
ac = W.roof_unit((-2.2, 2.6, rz))
DY = 1.5
duct = W.duct('duct', -4.4, 4.2, DY, cz + 0.03, 0.78, 0.86, 0.6, 0.56, narrow_at=1.0)
cam = camera(lens=30)
moon = W.night()
sec, _ = W.ph_model('security_light', 'sec_light', 1.0, (4.95, 3.4, 4.2), rot_z=-90, floor=False)
secl = light('SPOT', (5.05, 3.4, 3.95), 400, (1.0, 0.72, 0.42), size=0.1, name='sec_spot'); secl.data.spot_size = math.radians(110); aim_light(secl, (7.0, 2.5, 0.3))
sun = None

def rim(loc, target, e=300, col=(0.6, 0.75, 1.0), name='rim'):
    l = light('AREA', loc, e, col, size=1.5, name=name); aim_light(l, target); return l

def shot(name, loc, target, lens=30, roll=0.0):
    if only and name not in only: return
    cam.data.lens = lens; look(cam, loc, target, roll)
    render_still(f'{OUT}/{name}.jpg'); print('still', name, round(time.time() - t0))

def pose(arm, clip, at, heading, start=0.5, end=None, floor_z=0.34, frame=None, speed=1.0):
    top = arm
    while top.parent: top = top.parent
    if '_z0' not in top: top['_z0'] = top.location.z
    top.location.z = top['_z0'] + floor_z; bpy.context.view_layer.update()
    seq = mocap.Sequence(30); seq.add(clip, start, end, speed=speed)
    res = mocap.apply(arm, seq, start_frame=1, at=at, heading=heading, floor_z=floor_z)
    return res

# ---------------- characters for the night shots
ir, ia, iM = roles.idiot('idiot')
res = pose(ia, 'idle_still', (0.4, -5.9), 0, 1.0, 3.0, floor_z=0.34)
bpy.context.scene.frame_set(20)
win = light('AREA', (0.4, -7.5, 4.2), 60, (1.0, 0.7, 0.4), size=2.0, name='key_warm'); aim_light(win, (0.4, -5.9, 1.4))
r1 = rim((1.6, -4.9, 2.4), (0.4, -5.9, 1.3), 250)
shot('01_store_night_wide', (-2.5, -17.5, 1.6), (0.3, 0, 5.6), 24)
shot('02_idiot_face_night', (0.8, -7.0, 1.55), (0.4, -5.9, 1.55), 45)
shot('03_idiot_full_night', (1.6, -8.6, 1.1), (0.4, -5.9, 0.95), 35)
# side wall with the access ladder
shot('04_ladder_side_night', (9.0, -1.5, 1.4), (5.0, 2.0, 5.0), 20)
# roof: vent + AC unit + moon
for o in (win, r1): o.hide_render = True
moon.data.energy = 1.2
rl = light('AREA', (3.0, -1.5, rz + 2.5), 150, (1.0, 0.75, 0.45), size=1.0, name='roof_warm'); aim_light(rl, vent['mouth'])
shot('05_roof_vent_night', (2.6, -2.2, rz + 1.3), (0.6, 1.2, rz + 0.55), 24)
P_sd, sdo = W.ph_model('flathead_screwdriver', 'screwdriver', 1.0, (0, 0, 0))
P_sd.rotation_euler = (math.radians(90), 0, math.radians(70)); bpy.context.view_layer.update()
mn_, mx_ = bounds(sdo); P_sd.location += Vector((1.0 - (mn_.x + mx_.x) / 2, -0.25 - (mn_.y + mx_.y) / 2, rz - mn_.z))
shot('06_grate_macro', (0.85, -1.25, rz + 0.75), (1.15, 0.25, rz + 0.45), 45)
rl.hide_render = True; moon.data.energy = 0.35
# X-ray duct cutaway with him crawling inside
W.xray(duct['near'])
for f in duct.get('flanges', []): pass
ir.location.z += 0  # (character re-posed below)
res = pose(ia, 'crawl', (-1.6, DY), 90, 3.0, 8.0, floor_z=cz + 0.03)
bpy.context.scene.frame_set(40)
import numpy as np
for f in range(1, res.frames[1], 15):
    bpy.context.scene.frame_set(f)
    zs = [ (o.matrix_world @ v.co).z for o in [] ]
    dg = bpy.context.evaluated_depsgraph_get(); mz = -1; my0 = 9; my1 = -9
    for o in mocap.body_meshes(ia):
        e = o.evaluated_get(dg); me = e.to_mesh(); mw = e.matrix_world
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3) @ np.array(mw)[:3, :3].T + np.array(mw)[:3, 3]
        mz = max(mz, co[:, 2].max()); my0 = min(my0, co[:, 1].min()); my1 = max(my1, co[:, 1].max())
        e.to_mesh_clear()
    print('crawlfit', f, 'top above floor', round(mz - cz - 0.03, 2), 'width', round(my1 - my0, 2))
bpy.context.scene.frame_set(40)
dl = light('AREA', (-0.8, DY - 1.2, cz + 0.9), 45, (0.75, 0.85, 1.0), size=1.5, name='duct_fill'); aim_light(dl, (-0.8, DY, cz + 0.3))
dl2 = light('AREA', (-0.9, DY + 0.05, cz + 0.8), 40, (1.0, 0.8, 0.6), size=0.4, name='duct_in'); aim_light(dl2, (-0.9, DY, cz + 0.1))
shot('07_duct_xray', (-0.9, DY - 2.6, cz + 0.62), (-0.9, DY, cz + 0.42), 30)
rep = mocap.check(ia, res, obstacles=[duct['bottom'], duct['top'], duct['far'], duct['near']], every=10, verbose=False)
print('duct check props', {k: (v if not isinstance(v, (list, dict)) else str(v)[:300]) for k, v in rep.items()})
dl.hide_render = dl2.hide_render = True

# ---------------- morning
bpy.data.objects.remove(moon); [setattr(l, 'hide_render', True) for l in lamps]
sun = W.morning()
inside = []
for x, y, r in W.STORE['fixtures']:
    l = light('AREA', (x, y, cz - 0.08), 60, (1.0, 0.97, 0.92), size=0.6, name='fluo_l'); l.rotation_euler = (0, 0, 0); l.rotation_euler.x = math.pi; inside.append(l)
mr, ma, mM = roles.worker_m('worker_m'); fr_, fa, fM = roles.worker_f('worker_f')
pose(ma, 'idle_still', (-0.6, -0.8), 15, 2.0, 4.0, floor_z=fz)
pose(fa, 'idle_still', (0.6, -1.1), -20, 4.0, 6.0, floor_z=fz)
bpy.context.scene.frame_set(20)
for a in (ma, fa):   # both look up at the ceiling (head layer on top of the mocap pose)
    for bn, deg in (('Neck', -20), ('Head', -25)):
        b = bone(a, bn); b.rotation_mode = 'XYZ'; b.rotation_euler.x = math.radians(deg)
rim2 = rim((0.0, 1.0, 2.6), (0, -0.7, 1.4), 120, (1.0, 0.95, 0.85), 'rim_in')
# the idiot is still up in the duct above them
shot('08_interior_workers_morning', (0.1, -3.6, 1.05), (0.0, -0.8, 1.75), 26)
shot('09_store_morning_wide', (-3.0, -18.0, 1.6), (0.3, 0, 5.6), 24)
rim2.hide_render = True
# vehicles + rescuers outside
pcar, _ = W.police_car((-3.5, -8.3, 0.19), rot_z=90)
ftruck, _ = W.fire_truck((6.5, -9.6, 0.19), rot_z=0)
f1r, f1a, _ = roles.firefighter('ff1', 0); f2r, f2a, _ = roles.firefighter('ff2', 1); cr, ca, _ = roles.police('officer')
pose(f1a, 'idle_still', (0.9, -6.0), 20, 1.0, 3.0); pose(f2a, 'idle', (2.0, -6.2), -20, 0.5, 2.5); pose(ca, 'idle_still', (-1.2, -6.4), 0, 3.0, 5.0)
bpy.context.scene.frame_set(20)
shot('10_rescuers_vehicles_morning', (-0.5, -19.5, 2.0), (0.6, -7.5, 3.4), 24)
shot('11_police_car', (-7.8, -12.5, 1.4), (-3.5, -8.3, 0.8), 32)
shot('12_fire_truck', (13.5, -17.5, 2.0), (6.5, -9.6, 1.6), 30)

# ---------------- cast line-up and props
for o in list(bpy.data.objects):
    pass
cam.data.lens = 40
props_y = -6.2
saw = P.cutoff_saw('saw'); saw.location = (-0.85, props_y + 0.05, 0.34 + 0.12 + 0.02); saw.rotation_euler.z = math.radians(-25)
cuffs = P.handcuffs('cuffs'); cuffs.location = (-0.15, props_y - 0.15, 0.34 + 0.0095)
sd2, sdo2 = W.ph_model('flathead_screwdriver', 'screwdriver2', 1.0, (0, 0, 0))
sd2.rotation_euler = (math.radians(90), 0, math.radians(20)); bpy.context.view_layer.update()
mn_, mx_ = bounds(sdo2); sd2.location += Vector((0.05 - (mn_.x + mx_.x) / 2, props_y - (mn_.y + mx_.y) / 2, 0.34 - mn_.z))
pk = light('AREA', (-0.3, props_y - 1.2, 1.6), 80, (1, 0.97, 0.92), size=1.5, name='props_key'); aim_light(pk, (-0.3, props_y, 0.4))
shot('13_props_saw_cuffs_screwdriver', (-0.2, props_y - 0.75, 1.55), (-0.4, props_y, 0.36), 32)
