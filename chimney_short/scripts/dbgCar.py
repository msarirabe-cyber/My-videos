import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from film import *
W = build(["s18","s19","s20","s21"])
body = [o for o in W["pcar_ms"] if "Body" in o.name][0]
for f in (1130, 1240):
    bpy.context.scene.frame_set(f); lo, hi = bounds([body])
    print("car", f, lo.round(2), hi.round(2))
    for k in ("J_arrest", "Cop1", "Cop2"):
        c = W[k]; l2, h2 = bounds([o for o in c.meshes if not o.hide_render]); print("  ", k, l2.round(2), h2.round(2))
