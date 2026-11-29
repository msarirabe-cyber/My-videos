import bpy, sys, math
sys.path.insert(0, '/home/user/My-videos/walmart_short/scripts')
from mathutils import Vector
import store, props
bpy.ops.wm.read_factory_settings(use_empty=True)
store.build(lite='lite' in sys.argv)
c, _ = props.cart('Cart', (0.3, -2.0, 0), math.radians(180))
tv = props.tv_box(); tv.location = (0.3, -2.55, 0.556); tv.rotation_euler = (0, 0, 0)
scn = bpy.context.scene
scn.render.engine = 'CYCLES'; scn.cycles.samples = 32; scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = 540, 960
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); scn.collection.objects.link(cam); scn.camera = cam
def shot(loc, tgt, lens, out):
    cam.location = loc; cam.data.lens = lens
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    scn.render.filepath = out; bpy.ops.render.render(write_still=True)
shot((6, -12, 5), (0, 2, 1.2), 18, '/home/user/My-videos/walmart_short/stills/store_wide.png')
shot((0.3, 2.5, 1.7), (0, -12, 1.2), 22, '/home/user/My-videos/walmart_short/stills/store_aisle.png')
shot((1.8, -4.0, 1.6), (0.3, -2.4, 0.8), 35, '/home/user/My-videos/walmart_short/stills/cart_tv.png')
