"""Turnaround + face stills of Awinita in a mocap idle pose.  ~/bpyenv/bin/python stills.py -- awinita.blend outdir [clip] [time]"""
import bpy, sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "..", "mocap"))
a = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); out = a[1]; os.makedirs(out, exist_ok=True)
clip = a[2] if len(a) > 2 else "idle_still"; t = float(a[3]) if len(a) > 3 else 1.0
import mocap, posefix, face
from mathutils import Vector
rig = bpy.data.objects["Awinita.rig"]
seq = mocap.Sequence().add(clip, start=t, end=t + 0.5)
r = posefix.apply_clean(rig, seq, start_frame=1)
posefix.relax_hands(rig)
face.set_expression(rig, "neutral")
sc = bpy.context.scene; sc.frame_set(5)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.cycles.device = 'CPU'
sc.render.resolution_x, sc.render.resolution_y = 540, 960
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True
env = w.node_tree.nodes.new("ShaderNodeTexEnvironment"); env.image = bpy.data.images.load(os.path.join(HERE, "..", "textures", "studio_small_09_2k.hdr"))
w.node_tree.links.new(env.outputs[0], w.node_tree.nodes["Background"].inputs[0]); w.node_tree.nodes["Background"].inputs[1].default_value = 0.8
fl = bpy.data.meshes.new("floor"); fl.from_pydata([(-5,-5,0),(5,-5,0),(5,5,0),(-5,5,0)], [], [(0,1,2,3)])
fo = bpy.data.objects.new("floor", fl); sc.collection.objects.link(fo)
m = bpy.data.materials.new("fm"); m.use_nodes = True; m.node_tree.nodes["Principled BSDF"].inputs[0].default_value = (0.35, 0.33, 0.3, 1); fl.materials.append(m)
for nm, loc, e in (("key", (2, -3, 3), 400), ("rim", (-2, 3, 2.5), 500)):
    L = bpy.data.objects.new(nm, bpy.data.lights.new(nm, 'AREA')); L.data.energy = e; L.data.size = 2; L.location = loc
    L.rotation_euler = (Vector((0, 0, 1.1)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(L)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
hip = rig.matrix_world @ rig.pose.bones["Hips"].head
for name, ang, dist, z, tz, lens in (("front", 0, 4.2, 0.95, 0.85, 50), ("34", 40, 4.2, 0.95, 0.85, 50), ("side", 90, 4.2, 0.95, 0.85, 50),
                                     ("back", 180, 4.2, 0.95, 0.85, 50), ("face", 15, 1.0, 1.52, 1.5, 70)):
    an = math.radians(ang)
    cam.location = (hip.x + dist * math.sin(an), hip.y - dist * math.cos(an), z); cam.data.lens = lens
    cam.rotation_euler = (Vector((hip.x, hip.y, tz)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(out, name + ".png"); bpy.ops.render.render(write_still=True)
