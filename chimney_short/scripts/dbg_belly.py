import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from chars import *
reset(); c = load(COOL, "J", 1.78)
print("hips", bone_head(c, "Hips"), "spine2", bone_head(c, "Spine2"))
for o in c.meshes:
    print(o.name, o.data.shape_keys.key_blocks.keys()[:3] if o.data.shape_keys else None, len(o.data.vertices), [m.type for m in o.modifiers])
lo, hi = su.mesh_bounds([c.by["Wolf3D_Outfit_Footwear"]]); print("shoe", lo, hi)
belly(c, 0.055)
o = c.by["Wolf3D_Outfit_Top"]; k = o.data.shape_keys.key_blocks["belly"]; b = o.data.shape_keys.key_blocks[0]
d = [ (k.data[i].co - b.data[i].co).length for i in range(len(b.data))]; print("max off(local)", max(d), sum(1 for x in d if x > 1e-6))
