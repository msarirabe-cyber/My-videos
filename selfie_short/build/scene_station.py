"""Police office: a ground-floor room of a second copy of the house model (repainted, office furniture),
with the 'Building + Interior Effect' city building seen outside the windows."""
import bpy, math, sys, numpy as np
from mathutils import Vector
sys.path.insert(0, '/home/user/My-videos/selfie_short/build')
import sets, props as P, scene_home as H

OX = 200.0
S = sets.HOUSE_S
FLOOR = H.FLOOR
X0, X1, Y0, Y1 = -4.58 * S + OX, 0.99 * S + OX, H.WALL_Y, -1.32 * S
SCR = sets.B + 'screens/'


def tint_material(m, col, name):
    m2 = m.copy(); m2.name = name
    nt = m2.node_tree; b = nt.nodes.get('Principled BSDF')
    if not b: return m2
    links = [l for l in nt.links if l.to_socket == b.inputs['Base Color']]
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
    mx.inputs[7].default_value = (*col, 1)
    if links:
        nt.links.new(links[0].from_socket, mx.inputs[6])
    else:
        mx.inputs[6].default_value = b.inputs['Base Color'].default_value
    nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    return m2


def build():
    house, hm = sets.import_usd(sets.A + 'buildings/suburban_house/Suburban_House.usdz', 'station_shell', 0.01 * S, loc=(OX, 0, 0))
    for o in hm:
        if 'Glass' in o.name:
            sets.clear_glass(o.data.materials)
        if 'Inside' in o.name:
            o.data = o.data.copy()
            o.data.materials[0] = tint_material(o.data.materials[0], (0.80, 0.90, 1.05), 'station_walls')
    grass = bpy.data.materials.get('grass')
    if grass:
        sets.plane('station_lawn', OX - 40, -40, OX + 40, 40, -0.06, grass)
    # the city building across the street, seen through the windows
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=sets.A + 'buildings/building_interior_effect/source/maya2sketchfab.fbx')
    new = [o for o in bpy.data.objects if o not in before]
    bld = P.empty('city_building', (0, 0, 0))
    for o in new:
        if o.parent is None: o.parent = bld
    mn, mx = sets.measure(bld)
    k = 16.0 / (mx.x - mn.x)
    bld.scale = (k, k, k); bpy.context.view_layer.update()
    mn, mx = sets.measure(bld)
    bld.location = (OX - 2.0 - (mn.x + mx.x) / 2, -13.0 - mx.y, -0.06 - mn.z)
    # furniture
    lights = []
    for i, x in enumerate([X0 + 1.5, X0 + 4.0]):
        fl, _ = P.ph_model('mounted_fluorescent_lights', f'fluo{i}', (x, (Y0 + Y1) / 2, 2.21 * S - 0.005), 0, 1.0)
        L = bpy.data.lights.new(f'fluo_l{i}', 'AREA'); L.energy = 140; L.size = 0.9; L.color = (0.95, 0.98, 1.0)
        lo = bpy.data.objects.new(f'fluo_l{i}', L); bpy.context.scene.collection.objects.link(lo)
        lo.location = (x, (Y0 + Y1) / 2, 2.21 * S - 0.06)
        lights.append(lo)
    cab, _ = P.ph_model('drawer_cabinet', 'cabinet', (X0 + 0.6, Y1 - 0.30, FLOOR), math.pi, 0.9)
    # back desk with a monitor (background dressing)
    d2, _ = P.ph_model('metal_office_desk', 'desk2', (X1 - 1.4, Y0 + 0.42, FLOOR), 0.0, 0.75)
    m2 = P.monitor('monitor2', SCR + 'police_page.png', loc=(X1 - 1.4, Y0 + 0.30, FLOOR + 0.75 * 0.787), rot_z=math.pi, size=0.55)
    clip, _ = P.ph_model('clipboard', 'clipboard', (X1 - 1.0, Y0 + 0.55, FLOOR + 0.75 * 0.787), 0.4, 1.0)
    # mugshot board on the -Y wall: Donald's ugly mugshot in the middle of the top row
    photos = [SCR + 'mug_other0.png', SCR + 'mug_donald.png', SCR + 'mug_other1.png',
              SCR + 'mug_other2.png', SCR + 'mug_other3.png', SCR + 'mug_other4.png']
    board, ph = P.cork_board('mug_board', photos, loc=(X0 + 2.6, Y0 + 0.02, 1.50), rot_z=math.pi, w=1.2, h=0.85)
    plant, _ = P.ph_model('potted_plant_02', 'station_plant', (X1 - 0.4, Y1 - 0.4, FLOOR), 2.0, 0.9)
    return dict(house=house, board=board, photos=ph, donald_photo=ph[1], lights=lights, desk2=d2, monitor2=m2)


def cop_desk(cop, screen_img, up_clip='point', up_start=2.0, dur=4.0, start_frame=1, lean=4.0):
    """seat the cop at his desk against the west wall (x = X0), facing -X, and furnish it to fit"""
    desk_back = X0 + 0.01
    desk_depth = 0.95 * 0.8
    desk_front = desk_back + desk_depth
    cx = (Y0 + Y1) / 2 + 0.3
    heading = 90.0          # facing +X? -> we want -X: heading 270
    heading = 270.0
    xg = desk_front + 0.45
    res, info = H.seat(cop, (xg, cx), up_clip, up_start, dur, start_frame, heading=heading, lean=lean)
    return res, info, dict(desk_back=desk_back, desk_front=desk_front, cy=cx)
