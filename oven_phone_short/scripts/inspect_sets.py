"""List objects of the apartment (usdz) and bathroom (gltf): names, sizes, positions.
Looks for an oven / stove / range / cooktop in the kitchen."""
import bpy, os, sys
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
bpy.ops.wm.read_factory_settings(use_empty=True)
which = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'apt'
if which == 'apt':
    bpy.ops.wm.usd_import(filepath=os.path.join(REPO, 'assets/buildings/modern_apartment_interior/Modern_apartment_interior.usdz'))
else:
    bpy.ops.import_scene.gltf(filepath=os.path.join(REPO, 'assets/buildings/bathroom_interior/scene.gltf'))
bpy.context.view_layer.update()
for o in sorted(bpy.data.objects, key=lambda o: o.name):
    if o.type != 'MESH':
        continue
    bb = [o.matrix_world @ __import__('mathutils').Vector(c) for c in o.bound_box]
    mn = [min(v[i] for v in bb) for i in range(3)]; mx = [max(v[i] for v in bb) for i in range(3)]
    mats = ','.join(m.name for m in o.data.materials if m)[:60]
    print(f"{o.name[:40]:40s} min=({mn[0]:.2f},{mn[1]:.2f},{mn[2]:.2f}) max=({mx[0]:.2f},{mx[1]:.2f},{mx[2]:.2f}) v={len(o.data.vertices)} mats={mats}")
