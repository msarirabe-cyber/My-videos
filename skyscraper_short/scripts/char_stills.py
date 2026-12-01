"""Character stills: aged-up Teen boy turnaround (front/side/back, idle mocap pose) + face sheet
of every expression in PLAN.txt's FACE / EMOTION TIMELINE.
run: ~/bpyenv/bin/python skyscraper_short/scripts/char_stills.py [body] [faces]
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
from mathutils import Vector, Matrix
import sets, cast, mocap, fixes

OUT = os.path.join(sets.REPO, 'skyscraper_short', 'stills', 'char')
os.makedirs(OUT, exist_ok=True)
args = [a for a in sys.argv[1:] if not a.endswith('.py')]
do_body = not args or 'body' in args
do_faces = not args or 'faces' in args

sets.reset(); sets.world(); bpy.context.scene.view_settings.exposure = -0.6
side = sets.textured('SkySidewalk', os.path.join(sets.TEX, 'Sidewalk.jpeg'), scale=0.33, box=True)
sets.plane('Ground', 60, 60, (0, 0, 0), side)
# grey wall behind, like a photo studio corner outdoors, so the silhouette reads
wall = bpy.data.materials.new('Wall'); wall.use_nodes = True
wall.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.35, 0.36, 0.38, 1)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 4, 3), rotation=(math.radians(90), 0, 0))
w = bpy.context.object; w.scale = (30, 8, 1); w.data.materials.append(wall)
# soft key from the camera side so the face is lit (rim from the sun behind-left)
kl = bpy.data.lights.new('Key', 'AREA'); kl.energy = 60; kl.size = 1.5
ko = bpy.data.objects.new('Key', kl); bpy.context.scene.collection.objects.link(ko)
ko.location = (1.6, -3.0, 2.2); sets.look_at(ko, (0, 0, 1.4))

root, arm, meshes = cast.make_man()
sc = bpy.context.scene
cam = sets.camera(lens=50)
T = mocap.Target(arm)
print('HEIGHT', cast.HEIGHT)


def pose_idle(heading):
    root.location = (0, 0, 0); bpy.context.view_layer.update()
    seq = mocap.Sequence(); seq.add('idle_still', start=1.0, end=1.2, hold=0.6)
    mocap.apply(arm, seq, start_frame=1, at=(0, 0), heading=heading, floor_z=0.0)
    fixes.upright(arm, [3])
    sc.frame_set(3)


def head_pos():
    pb = arm.pose.bones[T.bnames[T.j('Head')]]
    return arm.matrix_world @ pb.head, (arm.matrix_world.to_3x3() @ pb.matrix.to_3x3()).normalized()


if do_body:
    for nm, deg in (('man_front', 0), ('man_side', 90), ('man_back', 180)):
        pose_idle(deg)          # turn the character, not the camera
        cast.face(meshes, cast.FACES['neutral'])
        cam.location = (0, -4.6, 1.0); sets.look_at(cam, (0, 0, 0.92)); cam.data.lens = 50
        sets.render(os.path.join(OUT, nm + '.png'), 540, 960, 32)

if do_faces:
    pose_idle(0)
    head = [o for o in meshes if o.data.materials[0].name.startswith('AvatarHead')]
    hpts = __import__('chars')._points(head)
    face_c = Vector(((hpts[:, 0].min() + hpts[:, 0].max()) / 2, hpts[:, 1].min() + 0.06,
                     hpts[:, 2].min() + 0.42 * (hpts[:, 2].max() - hpts[:, 2].min())))
    print('FACE', face_c)
    names = [n for n in cast.FACES if n != 'blink']
    for n in names:
        cast.face(meshes, cast.FACES[n])
        cam.location = face_c + Vector((0.20, -0.58, 0.02)); sets.look_at(cam, face_c); cam.data.lens = 70
        sets.render(os.path.join(OUT, f'face_{n}.png'), 480, 600, 32)
    cast.face(meshes, cast.FACES['neutral'])
