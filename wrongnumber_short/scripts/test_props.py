import bpy, sys, math
sys.path.insert(0, '/home/user/My-videos/wrongnumber_short/scripts')
import lib, props
from mathutils import Vector
lib.reset()
lib.render_setup((900, 700), 24)
lib.world_hdri(lib.TEX + 'belfast_sunset_puresky_1k.hdr', 0.6)
lib.area('key', (1, -1.5, 1.5), (0, 0, 0.2), 120, size=1.2)
lib.area('rim', (-1, 1.2, 1.0), (0, 0, 0.2), 60, size=1.0)
fl = lib.box_obj('floor', (0, 0, -0.01), (6, 6, 0.02), lib.mat('fl', (0.4, 0.38, 0.35), 0.7))
d1 = props.duffel('BagA'); d1.location = (-0.35, 0.1, 0)
d2 = props.duffel('BagB', open_amt=1.0); d2.location = (0.35, 0.1, 0)
hb = props.herb_bag('Herb'); hb.location = (0.35, 0.1, 0.05); hb.scale = (1.0, 0.85, 0.9)
hb2 = props.herb_bag('Herb2'); hb2.location = (0.0, -0.35, 0.0); hb2.rotation_euler.z = 0.3
ph = props.phone('Ph', [('g', 'bubble_green.png', 0.012, 0.01, 0.042), ('r', 'bubble_grey.png', -0.014, 0.025, 0.034)])
ph.location = (-0.3, -0.35, 0.004); ph.rotation_euler = (0, 0, 0.4)
cam = lib.camera('C', 40); lib.look(cam, (0, -1.25, 0.9), (0, 0, 0.15))
bpy.context.scene.render.filepath = '/tmp/claude-0/props.png'
bpy.ops.render.render(write_still=True)
