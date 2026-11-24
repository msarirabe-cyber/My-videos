from sets import *
OUT = sys.argv[-2]; which = sys.argv[-1]
scn, cam = setup((720, 1280))
sun(3.5)
def mc(ch, clips, at, heading, frame_hint=None):
    seq = mocap.Sequence(30)
    for c in clips: seq.add(*c)
    return mocap.apply(ch['arm'], seq, start_frame=1, at=at, heading=heading)

if which == 'store':
    S = store()
    idiot = dress(character('idiot'))
    sx, sy = -1.0, -0.15     # shelf at (-1.0,-0.15) rotated 90 -> faces -X and +X
    r1 = mc(idiot, [('idle_still', 0.5, 3.0)], (sx - 0.7, sy), 90)
    clerk = dress(character('clerk'))
    r2 = mc(clerk, [('idle_still', 0.5, 3.0)], (3.15, -2.6), 90)
    look(cam, (-2.7, -1.7, 1.6), (-1.35, -0.1, 1.15), lens=24); render(OUT + '/st_store.png', 30)
    look(cam, (3.35, -3.4, 1.7), (2.6, -2.6, 1.5), lens=30); render(OUT + '/st_clerk.png', 30)
elif which == 'bag':
    bpy.ops.mesh.primitive_plane_add(size=6); bpy.context.object.data.materials.append(tex_mat('fl', 'large_grey_tiles', 1))
    bag = P.backpack('openbag', open_top=True); bpy.context.view_layer.update(); P.fill_bag(bag)
    look(cam, (0.0, -0.45, 0.85), (0, 0.02, 0.25), lens=35); render(OUT + '/st_bag.png', 1)
    r, s = P.phone('phone', GEN + '/phone_post.png'); r.location = (0.56, -0.02, 0.0043); r.rotation_euler[0] = math.radians(-90)
    cuffs = P.handcuffs('cuffs'); cuffs.location = (0.66, 0.1, 0.041); cuffs.rotation_euler[0] = math.radians(90)
    look(cam, (0.62, -0.3, 0.38), (0.62, 0.02, 0.0), lens=40); render(OUT + '/st_phone_cuffs.png', 1)
elif which == 'home':
    e, new, door, hinge, db = house((0, 0, 0))
    hinge.rotation_euler[2] = math.radians(75)
    living_room((1.2, 9.0, 0.0), rot_z=180)
    idiot = dress(character('idiot'))
    mn, mx = db
    dc = ((mn[0] + mx[0]) / 2, mx[1])
    st = street((0, 16.5, 0))
    r1 = mc(idiot, [('walk', 0.0, 2.5)], (dc[0] + 0.1, dc[1] + 2.6), 180)
    look(cam, (dc[0] + 0.8, dc[1] + 4.6, 1.75), (dc[0], dc[1], 1.3), lens=26); render(OUT + '/st_door.png', 30)
elif which == 'living':
    e, new = living_room((0, 0, 0))
    point('lamp', (0.5, -2.5, 2.6), 300)
    idiot = dress(character('idiot'))
    r1 = mc(idiot, [('look_at_device', 3.0, 6.0)], (1.0, -2.2), 0)
    rp, rs = P.phone('phone', GEN + '/phone_post.png')
    hand = bone_world(idiot, 'RightHand'); 
    look(cam, (1.9, -4.4, 1.6), (1.0, -2.2, 1.2), lens=28); render(OUT + '/st_living.png', 45)
elif which == 'office':
    O = office()
    cop = dress(character('cop'))
    r = mc(cop, [('typing_laptop', 1.0, 4.0)], (0, 0.25), 180)
    chair, cn, dz, hp = seat_chair(cop['arm'], r)
    chair.location = (hp[0], hp[1] - 0.02, O['floor'] * 0 + dz); chair.rotation_euler[2] = math.radians(180)
    print('seat dz', dz, hp)
    O['chair'].hide_render = True
    for o in O['chair'].children_recursive: o.hide_render = True
    look(cam, (1.5, -1.3, 4.26 + 1.55), (0.1, 0.7, 4.26 + 1.0), lens=24); render(OUT + '/st_office.png', 45)
elif which == 'street':
    e, new, door, hinge, db = house((0, 0, 0), open_door=False)
    st = street((0, 13.5, 0))
    car, cn = police_car((2, 11.6, 0), rot_z=90)
    for tx in (-22, 22): import_usd(A + "buildings/suburban_house/Suburban_House.usdz", 0.01, loc=(tx, -2, 0))
    ph('island_tree_02', loc=(9, 6, 0.13)); ph('shrub_01', loc=(-3.5, 6.2, 0.13))
    cop = dress(character('cop'))
    r = mc(cop, [('idle_still', 0.5, 3.0)], (5.6, 10.4), 160)
    look(cam, (10, 19, 2.0), (3, 11.4, 1.1), lens=26); render(OUT + '/st_street.png', 30)
