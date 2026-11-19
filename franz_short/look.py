import bpy, addon_utils, math
from mathutils import Vector
addon_utils.enable("cycles")
bpy.ops.wm.read_factory_settings(use_empty=True)
def imp(path, x, h):
    before=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=path); new=[o for o in bpy.data.objects if o not in before]
    for o in new:
        if o.name.startswith("Icosphere"): bpy.data.objects.remove(o)
    new=[o for o in bpy.data.objects if o not in before]
    root=[o for o in new if o.parent is None][0]
    bpy.context.view_layer.update()
    zs=[(o.matrix_world@Vector(c)).z for o in new if o.type=='MESH' for c in o.bound_box]
    s=h/(max(zs)-min(zs)); root.scale=root.scale*s; bpy.context.view_layer.update()
    zs=[(o.matrix_world@Vector(c)).z for o in new if o.type=='MESH' for c in o.bound_box]
    root.location=(x,0,-min(zs))
imp("assets/cool_man/scene.gltf",-0.6,1.78)
imp("assets/mr_man/scene.gltf",0.6,1.75)
s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=32; s.cycles.use_denoising=True
s.render.resolution_x=800; s.render.resolution_y=800
w=bpy.data.worlds.new("w"); s.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.6,0.65,0.7,1)
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); s.collection.objects.link(cam); s.camera=cam
cam.location=(0,-5,1.1); cam.rotation_euler=(math.radians(90),0,0); cam.data.lens=40
sun=bpy.data.objects.new("sun",bpy.data.lights.new("sun","SUN")); sun.data.energy=3; sun.rotation_euler=(0.8,0.2,0.5); s.collection.objects.link(sun)
s.render.filepath="/home/user/franz_work/look.png"; bpy.ops.render.render(write_still=True)
