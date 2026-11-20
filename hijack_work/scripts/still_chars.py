import bpy,sys,math
sys.path.insert(0,'/home/user/My-videos/hijack_work/scripts')
from hj import *
cam=new_scene(res=(1280,720),samples=24)
world_hdri(PH+'/qwantani_night_puresky.hdr',0.4)
light('AREA',(0,-5,4),900,(1,0.9,0.8),4,name='key'); aim_at(bpy.data.objects['key'],(0,0,1))
light('AREA',(2,4,3),400,(0.6,0.7,1),3,name='rim'); aim_at(bpy.data.objects['rim'],(0,0,1))
box('fl',(0,0,-0.05),(30,30,0.1),mat('fl',(0.2,0.2,0.22),0.8))
names=['masked','dad','son','husband','wife','fbi1','fbi2','gov','young']
arms={}
for i,n in enumerate(names):
    x=(i-4)*1.15
    if n=='masked': r,a,ms,l=import_masked(at=(x,0,0))
    else: r,a,ms=import_mrman(n,at=(x,0,0))
    seq=mocap.Sequence(); seq.add('idle_standing',start=4.0+i*0.5,end=6.0+i*0.5)
    res=mocap.apply(a,seq,start_frame=1,at=(x,0),heading=0)
    arms[n]=(a,res)
bpy.context.scene.frame_set(20)
cam.location=(0,-13,1.2); cam.data.lens=42; aim_at(cam,(0,0,0.95))
bpy.context.scene.render.filepath=ROOT+'/stills/characters_lineup.png'
bpy.ops.render.render(write_still=True)
# close-up of the masked man
a,res=arms['masked']
bpy.context.scene.render.resolution_x,bpy.context.scene.render.resolution_y=720,900
cam.location=(-4.6+0.25,-1.3,1.72); cam.data.lens=60; aim_at(cam,(-4.6,0,1.62))
bpy.context.scene.render.filepath=ROOT+'/stills/masked_closeup.png'
bpy.ops.render.render(write_still=True)
