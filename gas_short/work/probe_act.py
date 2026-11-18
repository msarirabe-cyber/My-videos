import bpy, sys
sys.path.insert(0, "/home/user/My-videos/gas_short/work")
from lib import *
reset(); ch = import_char(ASSET+"cool_man/scene.gltf", "c")
a = [v for k,v in ch["acts"].items() if k.startswith("sit")][0]
print("has fcurves attr", hasattr(a, "fcurves"), "layers", len(a.layers), "slots", len(a.slots))
st = a.layers[0].strips[0]; cb = st.channelbag(a.slots[0]); print("ncurves", len(cb.fcurves), cb.fcurves[0].data_path)
w = [v for k,v in ch["acts"].items() if k.startswith("walking")][0]
cbw = w.layers[0].strips[0].channelbag(w.slots[0])
for fc in cbw.fcurves:
    if "Hips" in fc.data_path and fc.data_path.endswith("location"): print(fc.data_path, fc.array_index, [round(fc.evaluate(f),3) for f in (1, 10, 20, 28)])
r = ch["arm"].pose.bones[ch["bmap"]["Hips"]]; print("hips parent", r.parent.name if r.parent else None)
