import sys, os; sys.path.insert(0, os.path.dirname(__file__))
import film
from film import *
orig = film.fit_in_shaft
def wrapped(W, c, f0, f1, step=3):
    bpy.context.scene.frame_set(f0); bpy.context.view_layer.update()
    print("BEFORE", c.root.name, tuple(round(v,2) for v in c.root.location), bounds([o for o in c.meshes if not o.hide_render])[0].round(2))
    r = orig(W, c, f0, f1, step)
    bpy.context.scene.frame_set(f0); bpy.context.view_layer.update()
    print("AFTER", c.root.name, r, tuple(round(v,2) for v in c.root.location), bounds([o for o in c.meshes if not o.hide_render])[0].round(2))
    return r
film.fit_in_shaft = wrapped
W = film.build(["s11"])
