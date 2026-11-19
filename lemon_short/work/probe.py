import bpy, sys
sys.path.insert(0, "/home/user/My-videos/lemon_short/work")
from lib import *
reset()
for p,n in (("cool_man/scene.gltf","w"),("mr_man/scene.gltf","m")):
    ch = import_char(ASSET+p, n, 1.8)
    print("==", n, list(ch["acts"].keys()))
    for m in ch["meshes"]:
        print(m.name, len(m.data.vertices), [s.name for s in m.data.materials], "keys", [k.name for k in m.data.shape_keys.key_blocks][:60] if m.data.shape_keys else None)
    print(sorted(ch["bmap"].keys()))
