import sys; sys.path.insert(0,'/home/user/chess_work')
import bpy, math, random
from mathutils import Vector
import lib_c_sets as S, lib_c_props as PR, lib_people as P
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; coll=sc.collection
sc.render.engine='CYCLES'; sc.cycles.samples=32; sc.cycles.use_denoising=True; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'
S.world(sc,0.8)
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); coll.objects.link(cam); sc.camera=cam; cam.data.clip_start=0.005
def shot(loc,tgt,lens,fn,res=(540,960)):
    cam.location=loc; cam.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); cam.data.lens=lens
    sc.render.resolution_x,sc.render.resolution_y=res; sc.render.filepath='/home/user/chess_work/'+fn; bpy.ops.render.render(write_still=True)
fl=P.new_obj('fl',__import__('bmesh').new(),None,coll)
import bmesh
bm=bmesh.new(); bmesh.ops.create_grid(bm,x_segments=1,y_segments=1,size=30); fo=P.new_obj('floor',bm,PR.M('fm',(0.8,0.72,0.6),0.4),coll)
cs=S.chess_set(coll,(0,0,0),0)
rnd=random.Random(2)
for i,n in enumerate([1,2,4,8,16,32,64,128,256,512]):
    PR.grains(coll,f'g{i}',PR.grains_on_square(cs['square'](i),n,rnd=rnd),rnd)
sp=PR.spoon(coll); sp.location=cs['square'](9)+Vector((0,-0.12,0.08))
h=PR.heap_mesh('spoonrice',coll,sp.location+Vector((0,0,0.004)),0.03,0.018)
shot((0.12,-0.55,0.95),(0,-0.15,0.53),55,'tp_board.png')
s=PR.sack(coll); s.location=(1.2,0.3,0)
j=PR.glass_jar(coll); j.location=(-0.9,0,0)
for k in range(6): PR.note_bundle(coll,f'nb{k}',10,(-0.9+random.uniform(-0.03,0.03),random.uniform(-0.02,0.02),0.006+k*0.006),random.uniform(-0.5,0.5))
hg,top,bot,stream=PR.hourglass(coll); hg.location=(-0.5,-0.4,0)
for k in range(12): PR.coin(coll,f'c{k}',(-0.2+0.03*k,-0.45,0.0014+0.0028*(k%3)))
shot((0,-2.6,1.0),(0,0,0.4),35,'tp_props.png',(960,540))
for o in list(coll.objects):
    if o.type=='MESH' and o.name not in ('floor',): o.hide_render=True
e,amt=PR.earth(coll,'Earth',1.0,0.55); e.location=(0,0,5)
shot((0,-4.2,5.6),(0,0,5),50,'tp_earth.png',(540,540))
