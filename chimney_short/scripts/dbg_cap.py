import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from sets import *
reset()
P = chimney_path(13.5)
h, plate, legs = build_cap(P)
bpy.context.view_layer.update()
print("hinge", h.matrix_world.translation, "plate", plate.matrix_world.translation, [tuple(l.matrix_world.translation) for l in legs][:2])
print(bounds([plate]))
