import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
import props as P, set as S
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
out = sys.argv[-1]
scn = bpy.context.scene
scn.render.engine = 'CYCLES'; scn.cycles.samples = 32; scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = 1080, 1080
w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.25, 0.27, 0.3, 1)
bpy.ops.object.light_add(type='AREA', location=(0.5, -1.2, 1.8)); L = bpy.context.object; L.data.energy = 250; L.data.size = 1.5
L.rotation_euler = (Vector((0.4, 0.3, 0)) - L.location).to_track_quat('-Z', 'Y').to_euler()
S.block('floor', (-3, -3, -0.02), (3, 3, 0), S.noisy(S.mat('fl', (0.45, 0.42, 0.38), 0.7)), 0)
tv = P.make_tv(); tv.location = (0.0, 0.55, 0)
lap = P.make_laptop(); lap.location = (-0.35, 0.05, 0)
jb = P.make_jewelry_box(); jb.location = (0.05, 0.05, 0)
bag = P.make_duffel(); bag.location = (0.75, 0.15, 0); bag.rotation_euler = (0, 0, 0.3)
r = P.make_remote(); r.location = (0.3, -0.12, 0)
ph = P.make_phone(); ph.location = (0.42, -0.12, 0)
tb = P.make_tablet(); tb.location = (-0.35, -0.25, 0)
wa = P.make_watch(); wa.location = (0.12, -0.25, 0.035)
cf = P.make_handcuffs(); cf.location = (0.35, -0.32, 0.055)
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); scn.collection.objects.link(cam); scn.camera = cam
cam.data.lens = 32; cam.location = (0.2, -1.35, 1.05)
cam.rotation_euler = (Vector((0.2, 0.15, 0.12)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
scn.render.filepath = f'{out}/props.png'; bpy.ops.render.render(write_still=True)
