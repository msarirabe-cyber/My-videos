"""Mary Reeser Short: assembles the shared set (apartment + burned corner + hallway + exterior) used by stills and shots."""
import bpy, math, os
import numpy as np
from mathutils import Vector, Matrix
from chars import remap, nz, Rx, Rz, DAVE_MAP
from reeser_env import *


def seated_pose():
    """canonical (facing -Y) seated pose: thighs forward, shins down, back against the chair, forearms on the armrests"""
    dirs = {'spine': nz((0, 0.16, 1)), 'chest': nz((0, 0.1, 1)), 'neck': nz((0, -0.05, 1)), 'head': nz((0, -0.18, 1))}
    for sd, sx in (('L', 1), ('R', -1)):
        dirs[f'thigh.{sd}'] = nz((sx * 0.08, -1, -0.04)); dirs[f'shin.{sd}'] = nz((sx * 0.03, -0.12, -1))
        dirs[f'upper_arm.{sd}'] = nz((sx * 0.12, 0.12, -1)); dirs[f'forearm.{sd}'] = nz((-sx * 0.22, -1, -0.3))      # hands resting in the lap
        dirs[f'clavicle.{sd}'] = nz((sx, 0.05, 0.05))
    return dict(dirs=dirs, rots={}, local={}, loc=Vector((0, 0, 0)))


def seat_character(arm, P, chair_c, fwd, seat_z, back_off=0.06):
    pose = remap(seated_pose(), DAVE_MAP); pose['yaw'] = math.atan2(fwd.x, -fwd.y)
    P.apply(pose); bpy.context.view_layer.update()
    hips = arm.matrix_world @ arm.pose.bones['Hips'].head
    tgt = chair_c - fwd * back_off
    arm.location += Vector((tgt.x - hips.x, tgt.y - hips.y, 0)); bpy.context.view_layer.update()
    # sit: lowest point of the pelvis/thighs exactly on the seat
    body = [o for o in arm.children if o.type == 'MESH']
    dg = bpy.context.evaluated_depsgraph_get(); zmin = 9.0
    for o in body:
        keep = {g.index for g in o.vertex_groups if g.name in ('Hips', 'LeftUpLeg', 'RightUpLeg')}
        oe = o.evaluated_get(dg); me = oe.to_mesh(); M = o.matrix_world
        for v, v0 in zip(me.vertices, o.data.vertices):
            if sum(g.weight for g in v0.groups if g.group in keep) > 0.6: zmin = min(zmin, (M @ v.co).z)
        oe.to_mesh_clear()
    under = chair_c - fwd * 0.05
    sz = support_z(under.x, under.y, 0.9, ignore=tuple(o.name for o in body))        # actual cushion/seat surface under her
    arm.location.z += sz - zmin; bpy.context.view_layer.update()
    print('SEATED on', round(sz, 3))


def build_set(with_exterior=False):
    R = build_room()
    O = R['O']
    c, fwd, seat_z, (clo, chi) = chair_frame(O)
    remove_island_near(O[PILLOWS], c, 0.55)                            # the armchair cushion burned away
    burn(O[CHAIR], strength=0.045, voxel=0.02, shrink=(seat_z + 0.05, 0.78))
    burn(O[TABLE], strength=0.012, voxel=0.012)
    for n in LAMP:
        if n in O: burn(O[n], strength=0.01 if n != 'Object_8' else 0.03, voxel=0.01)
    # seat surface after burning: find the hollow between the arms by ray casting a grid over the chair
    c2, _, seat_z2, _ = chair_frame(O)
    side0 = Vector((-fwd.y, fwd.x, 0)); hits = []
    for i in range(-12, 13):
        for j in range(-12, 13):
            p = c + side0 * (i * 0.05) + fwd * (j * 0.05)
            z = support_z(p.x, p.y, 1.3)
            hits.append((i * 0.05, j * 0.05, z))
    H = np.array(hits); low = H[(H[:, 2] > 0.3) & (H[:, 2] < seat_z2 + 0.07)]
    lat = float(low[:, 0].mean()) if len(low) else 0.0
    c = c + side0 * lat; seat_z2 = float(np.median(low[:, 2])) if len(low) else seat_z2
    print('SEAT hollow lat', round(lat, 3), 'z', round(seat_z2, 3), 'n', len(low))
    sprs = springs(c, fwd, seat_z2)
    scorch = scorch_decal(c + fwd * 0.15, 1.2)
    shelf = shelf_with_items()
    fig, piles = ash_figure(lambda arm, P: seat_character(arm, P, c, fwd, seat_z2), c, fwd, seat_z2)
    # the ash rests in the seat: lowest ash near the seat centre sinks 2 cm into the burned cushion
    dg = bpy.context.evaluated_depsgraph_get(); fe = fig.evaluated_get(dg); fm = fe.to_mesh()
    Pz = [(fig.matrix_world @ v.co) for v in fm.vertices]; fe.to_mesh_clear()
    zmin = min(p.z for p in Pz if (Vector((p.x, p.y)) - Vector((c.x, c.y))).length < 0.3)
    fig.location.z += seat_z2 - 0.02 - zmin
    print('ASH sink', round(seat_z2 - 0.02 - zmin, 3))
    side = Vector((-fwd.y, fwd.x, 0))
    sp = c + fwd * 0.98 + side * 0.14; sp.z = support_z(sp.x, sp.y, 0.5)
    sl = slipper(sp, math.atan2(fwd.y, fwd.x) + 0.35)
    hall = hallway()
    S = dict(R=R, O=O, chair_c=c, fwd=fwd, side=side, seat_z=seat_z2, springs=sprs, scorch=scorch, shelf=shelf, fig=fig, piles=piles,
             slipper=sl, hall=hall)
    print('SET chair', tuple(round(x, 2) for x in c), 'fwd', tuple(round(x, 2) for x in fwd), 'seat', round(seat_z2, 3))
    return S


def interior_light(strength=1.0, haze=0.0):
    """dim morning light: soft daylight through the west window + low ambient"""
    w = world_hdr('evening_road_01_puresky_4k.hdr', 0.6 * strength, rot=1.2)
    s = sun(1.8 * strength, (62, 0, -95), (1.0, 0.86, 0.68), angle=4)
    ad = bpy.data.lights.new('WinFill', 'AREA'); ad.energy = 120 * strength; ad.size = 1.1; ad.size_y = 1.9; ad.shape = 'RECTANGLE'; ad.color = (1.0, 0.9, 0.78)
    a = bpy.data.objects.new('WinFill', ad); link(a); a.location = (RX0 + 0.05, WIN['y'], (WIN['z0'] + WIN['z1']) / 2)
    a.rotation_euler = (0, math.radians(-90), 0)
    amb = bpy.data.lights.new('Ambient', 'AREA'); amb.energy = 40 * strength; amb.size = 6; amb.color = (0.9, 0.9, 0.95)
    ao = bpy.data.objects.new('Ambient', amb); link(ao); ao.location = ((RX0 + RX1) / 2, (RY0 + RY1) / 2, RH - 0.05)
    return dict(world=w, sun=s, fill=a, amb=ao)


def render_setup(res, samples):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.samples = samples; sc.cycles.use_denoising = True
    try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'AgX'; sc.render.use_persistent_data = True
    sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 4
    sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92


def cam_obj(lens=30, name='Cam'):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.clip_start = 0.01
    o = bpy.data.objects.new(name, cd); link(o); bpy.context.scene.camera = o
    return o


def aim(cam, loc, tgt, roll=0.0):
    cam.location = loc; q = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y'); cam.rotation_euler = (q.to_matrix() @ Matrix.Rotation(roll, 3, 'Z')).to_euler()
