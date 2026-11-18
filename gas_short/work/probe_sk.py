import bpy, sys
sys.path.insert(0, "/home/user/My-videos/gas_short/work")
from lib import *
reset()
for p in ("cool_man/scene.gltf", "mr_man/scene.gltf", "dancer/source/Wave Hip Hop Dance (1).fbx"):
    ch = import_char(ASSET + p, "x")
    for m in ch["meshes"]:
        if m.data.shape_keys: print(p, m.name, [k.name for k in m.data.shape_keys.key_blocks][:60])
