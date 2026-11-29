"""Stills of the builder: ~/bvenv/bin/python burj_short/scripts/test_builder.py"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
import builder

OUT = os.path.join(HERE, '..', 'stills')
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.cycles.device = 'CPU'
sc.render.resolution_x, sc.render.resolution_y = 540, 960
sc.render.film_transparent = False
w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.72, 0.95, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 0.8
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(50), 0, math.radians(30)))
bpy.context.object.data.energy = 4.0
bpy.ops.mesh.primitive_plane_add(size=60)
g = bpy.context.object; m = bpy.data.materials.new('Sand'); m.use_nodes = True
m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.75, 0.6, 0.4, 1)
g.data.materials.append(m)
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam; cam.data.lens = 40


def shoot(fname, frame, target, dist, ang, h=1.0):
    sc.frame_set(frame)
    x, y, z = target
    cam.location = (x + dist * math.sin(math.radians(ang)), y - dist * math.cos(math.radians(ang)), z + h)
    d = __import__('mathutils').Vector((x, y, z)) - cam.location
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, fname)
    bpy.ops.render.render(write_still=True)
    print('wrote', fname)

# static builder for front/side/back
root, arm, meshes = builder.make_builder('BuilderStill')
root.location.x = -8
bpy.context.view_layer.update()
builder.beat_dig((0, 0), 90, 1, 70, 110)
builder.beat_oven((4, 0), 0, 1, 110)
builder.beat_sad((8, 0), 0, 1, 15, 60, 110)

shoot('builder_front.png', 1, (-8, 0, 0.95), 3.6, 0, 0.1)
shoot('builder_side.png', 1, (-8, 0, 0.95), 3.6, 90, 0.1)
shoot('builder_back.png', 1, (-8, 0, 0.95), 3.6, 180, 0.1)
shoot('builder_dig.png', 40, (0, 0, 0.8), 3.6, 0, 0.2)
shoot('builder_oven.png', 50, (4, 0, 1.0), 3.0, 0, 0.1)
shoot("builder_sad_phone.png", 100, (8, 0, 0.6), 2.2, 20, 0.5)
