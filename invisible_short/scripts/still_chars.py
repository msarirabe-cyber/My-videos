"""Stills checkpoint: character lineup (each on idle mocap)."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, '/home/user/My-videos/mocap')
import bpy
from mathutils import Vector
import chars, mocap

OUT = sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = 48; scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = 1600, 900
scn.view_settings.view_transform = 'AgX'; scn.view_settings.exposure = -1.0
w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.85, 0.82, 0.78, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 0.5
bpy.ops.mesh.primitive_plane_add(size=30); fl = bpy.context.object
fm = bpy.data.materials.new('floor'); fm.use_nodes = True
fm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.55, 0.5, 0.45, 1)
fl.data.materials.append(fm)
bpy.ops.object.light_add(type='AREA', location=(2, -5, 4)); k = bpy.context.object; k.data.energy = 1500; k.data.size = 4
k.rotation_euler = (Vector((0, 0, 1)) - k.location).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.object.light_add(type='AREA', location=(-1, 4, 3)); r = bpy.context.object; r.data.energy = 1200; r.data.size = 3
r.rotation_euler = (Vector((0, 0, 1.4)) - r.location).to_track_quat('-Z', 'Y').to_euler()

people = [chars.cool_man('buyer'), chars.cool_man('artist'), chars.cool_man('auctioneer'),
          chars.cool_man('crowd1'), chars.cool_man('crowd2'), chars.dancer('lady')]
xs = [-3.0, -1.8, -0.6, 0.6, 1.8, 3.0]
clips = ['idle_standing'] * 6
for p, x, cl in zip(people, xs, clips):
    seq = mocap.Sequence(30); seq.add(cl, start=0.5, end=4.0)
    res = mocap.apply(p['arm'], seq, start_frame=1, at=(x, 0), heading=0)
    p['res'] = res
scn.frame_set(40)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); scn.collection.objects.link(cam); scn.camera = cam
cam.data.lens = 50; cam.location = (0, -9.5, 1.5)
cam.rotation_euler = (Vector((0, 0, 1.05)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
scn.render.filepath = OUT + '/chars_lineup.png'
bpy.ops.render.render(write_still=True)
# close-ups of the two leads
for p, nm in ((people[0], 'buyer'), (people[1], 'artist'), (people[2], 'auctioneer'), (people[3], 'crowd1'), (people[4], 'crowd2'), (people[5], 'lady')):
    hd = p['arm'].matrix_world @ p['arm'].pose.bones[[b.name for b in p['arm'].pose.bones if b.name.split(':')[-1].startswith('Head')][0]].head
    cam.data.lens = 85; cam.location = hd + Vector((0.45, -1.5, 0.05))
    cam.rotation_euler = (hd + Vector((0, 0, -0.08)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scn.render.resolution_x, scn.render.resolution_y = 720, 960
    scn.render.filepath = OUT + f'/chars_{nm}_face.png'
    bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT + '/chars_test.blend')
