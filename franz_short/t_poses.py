import bpy, addon_utils, math, sys
sys.path.insert(0,"/home/user/franz_work"); addon_utils.enable("cycles")
import lib_char as C
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
chars=[]
acts=[("Pose",30),("walking",10),("shakehand",50),("salute",35),("cough",20),("sit",120)]
for i,(a,f) in enumerate(acts):
    ch=C.import_char("assets/cool_man/scene.gltf",1.78,f"c{i}")
    chars.append((ch,a,f)); ch["root"].location.x=(i-3)*1.1
for ch,a,f in chars:
    print([x.name for x in bpy.data.actions])
    break
# actions get duplicated names per import; use the first import's names
for i,(ch,a,f) in enumerate(chars):
    names=[x.name for x in bpy.data.actions if x.name.split(".")[0]==a]
    C.set_action(ch["arm"],names[0],f)
m=C.import_char("assets/mr_man/scene.gltf",1.75,"m"); C.clear_anim(m["arm"]); m["root"].location.x=3.6
sc.frame_set(1)
for i,(ch,a,f) in enumerate(chars):
    C.set_action(ch["arm"],[x.name for x in bpy.data.actions if x.name.split(".")[0]==a][0],f)
sc.render.engine='CYCLES'; sc.cycles.samples=16; sc.cycles.use_denoising=True
sc.render.resolution_x=1400; sc.render.resolution_y=500
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(0.6,0.65,0.7,1)
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera=cam
cam.location=(0.3,-9,1.0); cam.rotation_euler=(math.radians(90),0,0); cam.data.lens=40
sun=bpy.data.objects.new("sun",bpy.data.lights.new("sun","SUN")); sun.data.energy=3; sun.rotation_euler=(0.8,0.2,0.5); sc.collection.objects.link(sun)
sc.render.filepath="/home/user/franz_work/t_poses.png"; bpy.ops.render.render(write_still=True)
