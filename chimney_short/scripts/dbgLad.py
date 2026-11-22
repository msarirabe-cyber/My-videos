import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from film import *
W = build(["s06"]); shot06(W); jl, fl = W["J_ladder"]
for f in (fl, fl + 20, fr("s06")[1]):
    bpy.context.scene.frame_set(f); print("JL", f, world_hips(jl, f).to_tuple(2), "ladder root", jl.ladder[0].matrix_world.translation.to_tuple(2))
lo, hi = bounds([p for p in jl.ladder[1:] if p.type == 'MESH']); print("ladder bbox", lo.round(2), hi.round(2))
