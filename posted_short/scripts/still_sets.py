from sets import *
OUT = sys.argv[-2]; which = sys.argv[-1]
scn, cam = setup((720, 1280))
sun(3.5)
if which == 'store':
    S = store()
    look(cam, (3.8, -4.8, 1.75), (-1.0, 0.5, 1.2), lens=20); render(OUT + '/set_store_a.png')
    look(cam, (-1.8, -3.5, 1.6), (-1.6, 1.5, 1.0), lens=20); render(OUT + '/set_store_b.png')
    O = office(); 
    look(cam, (1.4, -1.6, 4.26 + 1.6), (0, 1.0, 4.26 + 0.9), lens=22); render(OUT + '/set_office.png')
elif which == 'house':
    e, new, door, hinge, db = house((0, 0, 0))
    print('door', db)
    hinge.rotation_euler[2] = math.radians(-70)
    st = street((0, 13.5, 0))
    car, cn = police_car((4, 11.5, 0), rot_z=90)
    for tx in (-22, 22):
        import_usd(A + "buildings/suburban_house/Suburban_House.usdz", 0.01, loc=(tx, -2, 0), rot_z=0)
    ph('island_tree_02', loc=(9, 6, 0.13)); ph('shrub_01', loc=(-3.5, 6.2, 0.13))
    mn, mx = db
    look(cam, (mn[0] + 1.5, mx[1] + 5.5, 1.7), (mn[0] + 0.4, mx[1], 1.4), lens=24); render(OUT + '/set_door.png')
    look(cam, (12, 20, 2.2), (2, 11.5, 1.0), lens=22); render(OUT + '/set_street.png')
elif which == 'living':
    e, new = living_room((0, 0, 0))
    point('lamp', (0, -2.5, 2.6), 250)
    look(cam, (3.6, -4.6, 1.6), (0.0, -1.5, 1.0), lens=18); render(OUT + '/set_living.png')
