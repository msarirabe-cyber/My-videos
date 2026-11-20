import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from lib import *
reset(); objs = import_any(os.path.join(ASSETS, "vehicles/police_car_modern/Police_car.usdz"))
for m in bpy.data.materials:
    if not m.use_nodes: continue
    for n in m.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image:
            out = os.path.join(ROOT, "build/look", f"pol_{m.name}_{n.name}.png".replace(" ", "_"))
            n.image.save_render(out) if False else None
            try:
                n.image.filepath_raw = out; n.image.file_format = 'PNG'; n.image.save()
            except Exception as e: print("ERR", e)
            print("TEX", m.name, n.image.name, n.image.size[:], [l.to_socket.name for l in n.outputs[0].links])
