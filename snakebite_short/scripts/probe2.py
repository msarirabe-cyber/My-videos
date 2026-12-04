import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
from mathutils import Vector
import iq30_build as B
OUT = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.read_factory_settings(use_empty=True)
V = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
objs = B._new_objs(lambda: bpy.ops.import_scene.gltf(filepath=V + '/snake/src/source/Q10983-3-1_animation_9_0_8.glb'))
ico = bpy.data.objects['Icosphere']; print('ICO', len(ico.data.polygons), [s.material.name for s in ico.material_slots if s.material], ico.hide_render, ico.hide_viewport)
sn = bpy.data.objects['Result_mod']; print('SNAKEMESH', len(sn.data.polygons), [s.material.name for s in sn.material_slots], [m.type for m in sn.modifiers])
ico.hide_render = True
sc = bpy.context.scene
for f in (0, 60, 120):
    sc.frame_set(f); lo, hi = B.bbox([sn]); print('F', f, lo, hi)
sc.frame_set(0)
B.world((0.8, 0.8, 0.8), 1.0)
B.area((0, -1, 2), (30, 0, 0), 2, 300)
B.camera((0, -1.6, 1.3), (0.1, 0, 0), 35); B.render(OUT + '/snake_top.png', 800, 600, 16)
B.camera((-0.75, -0.25, 0.12), (-0.3, 0, 0.03), 50); B.render(OUT + '/snake_head.png', 800, 600, 16)
os._exit(0)
