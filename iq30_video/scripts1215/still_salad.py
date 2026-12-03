"""still: the baked salad bowl (props1215/salad_bowl.blend) at night beside a glow stick (raw + PS1)."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
import sets1215
from build import camera, mat
from props1215 import make_glowstick
import ps1
OUT = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'props1215', 'salad_bowl.blend')
with bpy.data.libraries.load(P) as (a, b): b.objects = list(a.objects)
for o in b.objects: sc.collection.objects.link(o)
bpy.ops.mesh.primitive_plane_add(size=3); bpy.context.object.data.materials.append(mat('Asphalt', (0.06, 0.06, 0.065), rough=0.9))
g = make_glowstick(); g.location = (0.14, 0.02, 0.006); g.rotation_euler = (0, math.radians(90), math.radians(30))
w = bpy.data.worlds.new('n'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.02, 0.03, 0.06, 1)
L = bpy.data.objects.new('MOON', bpy.data.lights.new('MOON', 'SUN')); sc.collection.objects.link(L); L.data.energy = 0.5; L.data.color = (0.55, 0.65, 1.0); L.rotation_euler = (0.9, 0, 3.5)
camera((0.0, -0.22, 0.2), (0.02, 0, 0.04), 40)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 32; sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = 960, 540; sc.render.filepath = OUT + '/salad_raw.png'; bpy.ops.render.render(write_still=True)
sc.render.resolution_x, sc.render.resolution_y = 480, 270; sc.render.filepath = OUT + '/salad_lo.png'; bpy.ops.render.render(write_still=True)
ps1.post(OUT + '/salad_lo.png', OUT + '/salad_ps1.png', (960, 540))
os._exit(0)
