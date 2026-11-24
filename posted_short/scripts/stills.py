from sets import *
OUT = sys.argv[-2]; which = sys.argv[-1]
scn, cam = setup((720, 1280))
sun(3.5)
def mc(ch, clips, at, heading, floor_z=0.0):
    return animate(ch, clips, at, heading, floor_z)

if which == 'store':
    S = store()
    idiot = dress(character('idiot'))
    sx, sy = -1.0, -0.15     # shelf at (-1.0,-0.15) rotated 90 -> faces -X and +X
    r1 = mc(idiot, [('idle_still', 0.5, 3.0)], (sx - 0.75, sy - 0.1), 90)
    clerk = dress(character('clerk'))
    r2 = mc(clerk, [('idle_still', 0.5, 3.0)], (3.1, -2.6), -90)
    look(cam, (-2.9, -1.6, 1.65), (-1.6, -0.15, 1.15), lens=24); render(OUT + '/st_store.png', 30)
    look(cam, (1.2, -3.3, 1.6), (2.9, -2.6, 1.3), lens=28); render(OUT + '/st_clerk.png', 30)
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
    pz = ground_z(dc[0], dc[1] + 0.8, z_from=1.5, ignore=('front_door',)); print('porch z', pz)
    r1 = mc(idiot, [('walk', 0.0, 2.5)], (dc[0] + 0.05, dc[1] + 2.2), 0, pz)
    look(cam, (dc[0] + 0.7, dc[1] + 3.4, pz + 1.75), (dc[0], dc[1], pz + 1.2), lens=26); render(OUT + '/st_door.png', 30)
elif which == 'living':
    e, new = living_room((0, 0, 0))
    point('lamp', (0.5, -2.5, 2.6), 300)
    idiot = dress(character('idiot'))
    r1 = mc(idiot, [('idle_still', 0.5, 3.0)], (1.0, -2.2), 15)
    rp, rs = P.phone('phone', GEN + '/phone_post.png')
    hand = bone_world(idiot, 'RightHand'); 
    look(cam, (1.9, -4.4, 1.6), (1.0, -2.2, 1.2), lens=28); render(OUT + '/st_living.png', 45)
elif which == 'office':
    O = office()
    cop = dress(character('cop'))
    r = mc(cop, [('get_up_from_chair', 0.0, 0.8, 0.3, 1.0, 3.0)], (0, 0.05), 180, O['floor'])
    chair, cn, seat, hp = seat_chair(cop['arm'], r, frames=range(1, 40, 6), floor_z=O['floor'])
    chair.location.y = hp[1] - 0.08; chair.rotation_euler[2] = math.radians(180)
    print('seat', seat, hp)
    O['chair'].hide_render = True
    for o in O['chair'].children_recursive: o.hide_render = True
    look(cam, (1.4, -1.0, 4.26 + 1.5), (0.0, 0.6, 4.26 + 0.95), lens=24); render(OUT + '/st_office.png', 30)
elif which == 'street':
    e, new, door, hinge, db = house((0, 0, 0), open_door=False)
    st = street((0, 13.5, 0))
    car, cn = police_car((2, 11.6, 0), rot_z=90)
    for tx in (-22, 22): import_usd(A + "buildings/suburban_house/Suburban_House.usdz", 0.01, loc=(tx, -2, 0))
    ph('island_tree_02', loc=(9, 6, 0.13)); ph('shrub_01', loc=(-3.5, 6.2, 0.13))
    cop = dress(character('cop'))
    r = mc(cop, [('idle_still', 0.5, 3.0)], (5.6, 10.4), 160)
    look(cam, (10, 19, 2.0), (3, 11.4, 1.1), lens=26); render(OUT + '/st_street.png', 30)
