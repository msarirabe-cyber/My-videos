"""Checkpoint 1 stills. usage: python stills.py <name>"""
import sys; sys.path.insert(0, '.')
from lib import *; import chars, sets, props, mocap
which = sys.argv[-1]; OUT = REPO + '/lawnchair_short/stills'; os.makedirs(OUT, exist_ok=True)
clear()

def ground(col=(.42, .44, .42)):
    bpy.ops.mesh.primitive_plane_add(size=200); bpy.context.object.data.materials.append(new_mat('g', col))

def hand_pos(arm, side='Right'):
    for pb in arm.pose.bones:
        if mocap.canonical(pb.name) == side + 'Hand': return arm.matrix_world @ pb.tail
def larry_chair(at=(0, 0, 0), heading=0, t=2.0):
    r, arm, ms = chars.make_larry(at); ch = sets.lawn_chair(); res, s = sets.seat(arm, ch, 'sit_down_get_up', t, at=at, heading=heading)
    return arm, ch, s

if which == 'cast':
    setup_render(1600, 900, 64); sets.hdri(strength=1.0, rot=2.0); ground()
    names = ['larry', 'friend_cap', 'friend_tank', 'pilot', 'copilot', 'police_a', 'police_b']
    for i, k in enumerate(names):
        at = ((i - 3) * .8, 0, 0); r, arm, ms = (chars.make_larry(at) if k == 'larry' else chars.make_extra(k, at)); chars.idle_pose(arm, at, t=1.0 + i * .4)
    bpy.context.scene.frame_set(1); camera((0, -7.6, 1.25), (0, 0, .93), 50); render(OUT + '/01_cast.png')
elif which == 'larry':
    setup_render(720, 1280, 64); sets.hdri(strength=1.0, rot=2.0); ground()
    r, arm, ms = chars.make_larry((0, 0, 0)); chars.idle_pose(arm, (0, 0, 0), t=1.0); bpy.context.scene.frame_set(1)
    camera((.5, -3.3, 1.2), (0, 0, .92), 50); render(OUT + '/02_larry_full.png')
    camera((.2, -.72, 1.68), (0, 0, 1.63), 60); render(OUT + '/03_larry_face.png')
elif which == 'extras':
    setup_render(1600, 900, 64); sets.hdri(strength=1.0, rot=2.0); ground()
    names = ['friend_cap', 'friend_tank', 'pilot', 'copilot', 'police_a', 'police_b']
    for i, k in enumerate(names):
        at = ((i - 2.5) * .62, 0, 0); r, arm, ms = chars.make_extra(k, at); chars.idle_pose(arm, at, t=1.0 + i * .4)
    bpy.context.scene.frame_set(1); camera((0, -3.1, 1.5), (0, 0, 1.42), 50); render(OUT + '/04_extras_close.png')
elif which == 'backyard':
    setup_render(720, 1280, 64); sets.hdri(strength=1.0, rot=2.4); N = sets.neighborhood()
    yx, yy, _ = N['yard']; at = (yx, yy, 0)
    arm, ch, s = larry_chair(at, heading=0)
    cl, bl, rp = props.balloon_cluster(45, anchors=[(-.3 * s, -.45 * s, .5 * s), (.3 * s, -.45 * s, .5 * s), (-.25 * s, .3 * s, .9 * s), (.25 * s, .3 * s, .9 * s)])
    bpy.context.view_layer.update(); H = ch.location; cl.location = (H.x, H.y, 0)
    for k, dx in (('friend_cap', -2.2), ('friend_tank', 2.3)):
        fat = (yx + dx, yy - .6, 0); r, farm, fms = chars.make_extra(k, fat); chars.idle_pose(farm, fat, heading=(90 if dx < 0 else -90) , t=1.5)
        bpy.context.scene.frame_set(1); bpy.context.view_layer.update(); hp = hand_pos(farm, 'Right')
        props.rope('tether_' + k, [(H.x + (.3 if dx > 0 else -.3) * s, H.y, .25), ((H.x + hp.x) / 2, (H.y + hp.y) / 2, .35), tuple(hp)], .007)
    t, w = props.helium_tank(); t.location = (yx - 1.2, yy + 1.6, 0)
    c, l = props.cooler(); c.location = (yx + .55, yy - .1, 0)
    for i, (dx, dy, rz) in enumerate(((-2.6, 2.2, .3), (-3.1, 2.0, -.2), (-2.8, 2.15, 1.0))):
        b, _ = imp(f'{WORK}/ph/cardboard_box_01/cardboard_box_01.gltf', 'box'); b.location = (yx + dx, yy + dy, .34 * (i == 2)); b.rotation_euler = (0, 0, rz)
    bpy.context.scene.frame_set(1)
    camera((yx + 5.5, yy - 6.3, .7), (yx - .3, yy + .3, 4.6), 15); render(OUT + '/05_backyard_balloons.png')
    camera((yx + 1.4, yy - 3.2, 1.25), (yx, yy, .75), 35); render(OUT + '/06_backyard_larry_chair.png')
elif which == 'street':
    setup_render(720, 1280, 64); sets.hdri(strength=1.0, rot=2.4); N = sets.neighborhood()
    pc = sets.police_car(); pc.location = (-3.2, -1.9, 0); pc.rotation_euler = (0, 0, -math.pi / 2)
    for i, k in enumerate(('police_a', 'police_b')):
        at = (1.2 + i * 1.0, -2.6 + i * .5, 0); r, arm, ms = chars.make_extra(k, at); chars.idle_pose(arm, at, heading=20, t=1.2 + i)
    bpy.context.scene.frame_set(1)
    camera((7.5, -5.2, 1.5), (-1, -1.6, 1.2), 30); render(OUT + '/07_street_police.png')
    camera((-95, -150, 120), (0, 20, 0), 30); render(OUT + '/08_neighborhood_aerial.png')
elif which == 'sky':
    setup_render(720, 1280, 64); sets.hdri(strength=1.1, rot=1.0)
    Z = 4800.0; at = (0, 0, Z); arm, ch, s = larry_chair(at, heading=0, t=2.0)
    cl, bl, rp = props.balloon_cluster(45, anchors=[(-.3 * s, -.45 * s, .5 * s), (.3 * s, -.45 * s, .5 * s), (-.25 * s, .3 * s, .9 * s), (.25 * s, .3 * s, .9 * s)])
    cl.location = (ch.location.x, ch.location.y, Z)
    sets.cloud_layer(z=Z - 1500)
    city = new_mat('land', (.33, .36, .27), rough=1); sets.plane('land', (200000, 200000), (0, 0, 0), city)
    c, l = props.cooler(); c.scale = (.8, .8, .8); c.rotation_euler = (0, 0, math.pi / 2); c.location = (ch.location.x + .345, ch.location.y - .19, Z + .72 * s - .41); 
    g = props.pellet_gun(); g.rotation_euler = (math.radians(90), 0, .12); gx, gy = ch.location.x + .05, ch.location.y - .30
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); top = -1e9
    for o in mocap.body_meshes(arm):
        e = o.evaluated_get(dg); me = e.to_mesh(); co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); mw = np.array(e.matrix_world)
        p = co.reshape(-1, 3) @ mw[:3, :3].T + mw[:3, 3]; e.to_mesh_clear()
        m = (abs(p[:, 1] - gy) < .05) & (abs(p[:, 0] - gx) < .30) & (p[:, 2] < Z + .75 * s)      # thighs under the gun line
        if m.any(): top = max(top, p[m][:, 2].max())
    g.location = (gx, gy, top + .024); print('GUN rests at', round(top - Z, 3))
    camera((4.5, -11, Z + 2.2), (0, 0, Z + 3.6), 26); render(OUT + '/09_sky_larry_balloons.png')
    camera((1.0, -2.3, Z + 1.35), (0, 0, Z + .8), 40); render(OUT + '/10_sky_larry_close.png')
elif which == 'vehicles':
    setup_render(1600, 900, 64); sets.hdri(strength=1.0, rot=2.4); ground((.2, .2, .2))
    j = sets.jet(); j.location = (0, 12, 0); j.rotation_euler = (0, 0, math.radians(-55))
    t = sets.truck(); t.location = (-9, -12, 0); t.rotation_euler = (0, 0, math.radians(-35))
    p = sets.police_car(); p.location = (2, -14, 0); p.rotation_euler = (0, 0, math.radians(35))
    camera((-6, -34, 7), (0, 0, 3.2), 32); render(OUT + '/11_vehicles_jet_truck_police.png')
    camera((-23, -5, 4.6), (-13.5, 2.6, 3.7), 55); render(OUT + '/12_jet_cockpit.png')
elif which == 'room':
    setup_render(1280, 720, 96); sets.hdri(strength=1.2, rot=2.4)
    r = sets.living_room(); lo, hi = wbounds(meshes(r)); print('ROOM', lo.round(2), hi.round(2))
    for o in meshes(r):
        l, h = wbounds([o]); print('  R', o.name, o.data.materials[0].name if o.data.materials else None, (h - l).round(2), ((l + h) / 2).round(2))
    tv = sets.tv(); tv.rotation_euler = (0, 0, -math.pi / 2); tv.location = (1.44, -1.95, .675)
    area((0, 0, 2.6), (0, 0, 0), 2.5, 300, (1, .9, .75))
    camera((.2, 2.35, 1.75), (1.35, -1.95, .75), 22); render(OUT + '/13_living_room.png')
    camera((1.0, -.6, 1.05), (1.44, -1.95, .9), 35); render(OUT + '/13b_retro_tv.png')
elif which == 'props':
    setup_render(1600, 900, 64); sets.hdri(strength=1.0, rot=2.0); ground()
    t, w = props.helium_tank(); t.location = (-1.15, .1, 0)
    c, l = props.cooler(); c.location = (-.6, 0, 0)
    s = props.soda_can(); s.location = (-.2, -.25, 0)
    sw = props.sandwich(); sw.location = (.0, -.25, 0); sh = props.sandwich('half', True); sh.location = (.2, -.25, 0)
    k = props.pocketknife(); k.location = (.42, -.3, .012); k.rotation_euler = (math.radians(90), 0, .3)
    g = props.pellet_gun(); g.location = (.3, .05, .09); g.rotation_euler = (math.radians(8), 0, 0)
    b, _ = imp(f'{WORK}/ph/cardboard_box_01/cardboard_box_01.gltf', 'box'); b.location = (1.15, .1, 0)
    ch = sets.lawn_chair(); ch.location = (-2.0, .3, 0); ch.rotation_euler = (0, 0, .5)
    tv = sets.tv(); tv.location = (1.9, .2, 0); tv.rotation_euler = (0, 0, math.radians(60))
    camera((0, -4.3, 1.5), (0, 0, .42), 50); render(OUT + '/14_props.png')
    camera((.05, -1.25, .5), (.1, -.2, .05), 50); render(OUT + '/15_props_small.png')
elif which == 'big':
    setup_render(1280, 1280, 48); sets.hdri(strength=1.0, rot=2.0); ground((.3, .4, .25))
    p = props.power_pole(); p.location = (-4, 0, 0); p2 = props.power_pole(); p2.location = (-4, 30, 0)
    bpy.context.view_layer.update()
    for q in p['wire_points']: props.wire(p.matrix_world @ Vector(q), p2.matrix_world @ Vector(q), .5)
    pa = props.palm(11, seed=4); pa.location = (2, 0, 0)
    f = props.fence(6); f.location = (4.5, -2, 0)
    b = props.balloon(.65); b.location = (6.5, -5, .0)
    r, arm, ms = chars.make_extra('friend_cap', (5.6, -5, 0)); chars.idle_pose(arm, (5.6, -5, 0)); bpy.context.scene.frame_set(1)
    camera((4, -22, 3), (1.5, 0, 6), 35); render(OUT + '/16_pole_palm_fence_balloon.png')
