import bpy, sys, math, mathutils
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.usd_import(filepath='assets/manhattan/scene.usdc')
s = bpy.context.scene
eng = sys.argv[1]
s.render.engine = eng
if eng == 'CYCLES': s.cycles.samples = 4; s.cycles.device='CPU'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(cam); s.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 55
cam.location = (8, 0, 50); cam.rotation_euler = (0, 0, 0)
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); s.collection.objects.link(sun); sun.rotation_euler = (0.5, 0.2, 0.3)
w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[1].default_value = 1
s.render.resolution_x, s.render.resolution_y = 1600, 1200
s.render.filepath = sys.argv[2]
bpy.ops.render.render(write_still=True)
