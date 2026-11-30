"""Quick look renders of the apartment (to find the kitchen / oven / desk)."""
import bpy, os, sys, math
from mathutils import Vector
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath=os.path.join(REPO, 'assets/buildings/modern_apartment_interior/Modern_apartment_interior.usdz'))
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.cycles.use_denoising = True
sc.render.resolution_x = 960; sc.render.resolution_y = 720
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
# hide ceiling-ish big meshes for the top view
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
L = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); L.data.energy = 3; sc.collection.objects.link(L)
L.rotation_euler = (0.6, 0.2, 0.5)
pt = bpy.data.lights.new('pt', 'POINT'); pt.energy = 3e6
po = bpy.data.objects.new('pt', pt); sc.collection.objects.link(po); po.location = (300, 120, 200)

def look(name, loc, tgt, lens=18):
    cam.location = loc; cam.data.lens = lens; cam.data.clip_end = 5000; cam.data.clip_start = 1
    d = Vector(tgt) - Vector(loc); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)

ceil = [o for o in bpy.data.objects if o.type == 'MESH' and o.name in ('Material2.001', 'Material3.019', 'Material3.016', 'Material3.004')]
for o in ceil:
    o.hide_render = True
look('top', (0, 0, 1500), (0, 0, 0), 24)
for o in ceil:
    o.hide_render = False
look('kitchen1', (60, -100, 170), (340, 80, 80))
look('kitchen2', (330, -150, 160), (330, 150, 70))
look('kitchen3', (450, 150, 160), (200, 40, 70))
look('living', (300, -200, 170), (-200, 0, 60))
