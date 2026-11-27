import bpy, sys, math
sys.path.insert(0, '/home/user/My-videos/wrongnumber_short/scripts')
import lib, sets, props
OUT = '/home/user/My-videos/wrongnumber_short/stills/'
which = sys.argv[-1]
lib.reset()
cam = None
def shot(name, p, t, lens=24, res=(720, 1280)):
    global cam
    if cam is None: cam = lib.camera('C', lens)
    cam.data.lens = lens; lib.look(cam, p, t)
    lib.render_setup(res, 24)
    bpy.context.scene.render.filepath = OUT + name; bpy.ops.render.render(write_still=True)
if which == 'room':
    sets.build_room()
    bag = props.duffel('Duffel', open_amt=1.0); bag.location = (2.02, -2.36, 0.365); bag.rotation_euler.z = math.radians(8)
    h = props.herb_bag('Herb', L=0.30, W=0.20, H=0.07); h.parent = bag; h.location = (0, 0, 0.05)
    shot('10_room.png', (1.3, -4.6, 1.6), (1.6, -1.5, 0.8), 20)
    shot('11_duffel_open.png', (1.92, -2.68, 0.95), (2.02, -2.36, 0.45), 30, (1080, 1080))
elif which == 'office':
    sets.build_office()
    lap = lib.import_any(lib.TEX + 'models/classic_laptop/classic_laptop.gltf')
    g = lib.group(lap, 'Computer'); g.location = (1.22, 0.55, 0.871); g.rotation_euler.z = math.radians(-75)
    shot('12_office.png', (-1.8, -1.6, 1.6), (2.2, 0.3, 0.9), 20)
elif which == 'lot':
    S = sets.build_lot(); lib.move_group(S['car'], (4.0, -13.0, 0), rot_z_deg=90)
    shot('13_lot.png', (-5, -22, 2.2), (2, -10, 1.6), 22)
elif which == 'street':
    S = sets.build_arrest(); lib.move_group(S['pc'], (1.0, -1.6, 0))
    shot('14_house_arrest.png', (-6, -9, 2.0), (1, 6, 2.5), 20)
elif which == 'props':
    lib.world_hdri(lib.TEX + 'belfast_sunset_puresky_1k.hdr', 0.5)
    lib.area('key', (1, -1.5, 1.5), (0, 0, 0.2), 120, size=1.2); lib.area('rim', (-1, 1.2, 1.0), (0, 0, 0.2), 60, size=1.0)
    lib.box_obj('floor', (0, 0, -0.01), (6, 6, 0.02), lib.mat('fl', (0.35, 0.33, 0.3), 0.7))
    d1 = props.duffel('BagA'); d1.location = (-0.35, 0.1, 0)
    d2 = props.duffel('BagB', open_amt=1.0); d2.location = (0.35, 0.1, 0)
    hb = props.herb_bag('Herb'); hb.parent = d2; hb.location = (0, 0, 0.05)
    hb2 = props.herb_bag('Herb2'); hb2.location = (0.05, -0.38, 0.0); hb2.rotation_euler.z = 0.3
    ph = props.phone('Ph', [('g', 'bubble_green.png', 0.010, -0.002, 0.040), ('r', 'bubble_grey.png', -0.013, 0.014, 0.032)])
    ph.location = (-0.35, -0.38, 0.004); ph.rotation_euler = (0, 0, 0.3)
    shot('15_props.png', (0, -1.25, 0.95), (0, -0.05, 0.12), 38, (1280, 960))
