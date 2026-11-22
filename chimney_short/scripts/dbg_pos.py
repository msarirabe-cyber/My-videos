import sys, os; sys.path.insert(0, os.path.dirname(__file__))
import film
from film import *
W = build(["s03","s04","s05","s06"])
j = W["J_street"]; jl, fl = W["J_ladder"]
print("root", j.root.location, j.root.scale, "arm", j.arm.matrix_world.translation, j.arm.scale)
for f in (fr("s03")[0], fr("s04")[0], fr("s05")[0]+10, fr("s06")[0], fr("s06")[1]):
    bpy.context.scene.frame_set(f); print("J hips", f, (j.arm.matrix_world @ j.bones["Hips"].head))
for f in (fl, fl+30, fr("s06")[1]):
    bpy.context.scene.frame_set(f); print("JL hips", f, (jl.arm.matrix_world @ jl.bones["Hips"].head))
print("ladder", jl.ladder[0].location, len(jl.ladder))
print("res hips sample", j.res.hips[0], j.res.hips[-1])
