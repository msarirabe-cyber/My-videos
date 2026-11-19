import bpy, addon_utils, math, sys, time
sys.path.insert(0,"/home/user/franz_work")
addon_utils.enable("cycles")
from mathutils import Vector
import lib_set as L
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
d=L.build_all(sc); bpy.context.view_layer.update()
pts=[o.matrix_world@Vector(c) for o in d["tower"] for c in o.bound_box]
print("TOWER z",min(p.z for p in pts),max(p.z for p in pts),"width x",max(p.x for p in pts)-min(p.x for p in pts))
# model deck height at jump spot, by raycast down
dg=bpy.context.evaluated_depsgraph_get()
d["floor"].hide_set(True); bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
hs=[]
for x in [-6,-3,0,3,6]:
  for y in [-36.2,-37.5,-38.8,-39.4]:
    hit,loc,*_=sc.ray_cast(dg,Vector((x,y,57.5)),Vector((0,0,-1)))
    hs.append(round(loc.z,3) if hit else None)
print("model deck under floor:",hs)
d["floor"].hide_set(False)
sc.render.engine='CYCLES'; sc.cycles.samples=48; sc.cycles.use_denoising=True; sc.cycles.device='CPU'
sc.render.resolution_x=540; sc.render.resolution_y=960
cam=bpy.data.objects.new("cam",bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera=cam
cam.data.clip_end=5000
def look(loc,tgt,lens,fn):
    cam.location=loc; cam.data.lens=lens
    cam.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=fn; t=time.time(); bpy.ops.render.render(write_still=True); print("render",fn,round(time.time()-t,1),"s")
look((60,-420,40),(0,0,140),30,"/home/user/franz_work/t_wide.png")
look((5.5,-35.9,58.7),(-1.5,-40.5,57.4),20,"/home/user/franz_work/t_plat.png")
bpy.ops.wm.save_as_mainfile(filepath="/home/user/franz_work/set_test.blend")
