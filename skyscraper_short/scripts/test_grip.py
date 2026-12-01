"""fast grip test: the man hanging from a stand-in parapet block (test only, never rendered in the video)"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, bpy
from mathutils import Vector
import sets, cast, mocap, grip
sets.reset(); sets.world()
L = Vector((0, 0, 3.0))
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.3, 3.0 - 0.67)); b = bpy.context.object
b.scale = (4, 0.6, 1.34)
root, arm, meshes = cast.make_man()
res = grip.hang(arm, meshes, L, t_clip=3.1, hold=0.3)
T = res.T
bpy.context.scene.frame_set(3)
for sd in ('Left', 'Right'):
    pb = arm.pose.bones[T.bnames[T.j(sd + 'Hand')]]
    m = (arm.matrix_world @ pb.matrix).to_3x3().normalized()
    print(sd, 'hand Y(world)', tuple(round(v, 2) for v in m.col[1]), 'wrist', tuple(round(v, 3) for v in arm.matrix_world @ pb.head))
    print('   palm_rest', np.round(grip._palm_rest(T, sd), 2), 'rest Y', np.round(T.R[T.j(sd + 'Hand')][:, 1], 2))
cam = sets.camera(loc=(-1.2, -1.0, 3.3), look=(0, 0, 2.95), lens=40)
sets.render(sys.argv[-1] + 'a.png', 400, 500, 8)
cam.location = (-1.0, 0.0, 3.05); sets.look_at(cam, (-0.25, 0, 3.0)); cam.data.lens = 50
sets.render(sys.argv[-1] + 'b.png', 400, 500, 8)
cam.location = (0.0, -2.5, 2.3); sets.look_at(cam, (0, 0, 2.3)); cam.data.lens = 35
sets.render(sys.argv[-1] + 'c.png', 400, 500, 8)
