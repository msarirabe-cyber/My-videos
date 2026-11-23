"""STATION office scene: shot 1 (0-1.6 s) and shot 11 (16.4-18.2 s). saves blend/station.blend"""
import sys; sys.path.insert(0,'/home/user/My-videos/selfie_short/scripts')
from sets import *
from timeline import *
reset(); render_setup(540,960,16)
sky(1.0, sun=0, hdri=PH+'unfinished_office_2k.hdr')
a=officer_a()
seq=mocap.Sequence(30)
for i in range(5): seq.add('typing_laptop',start=2.7,end=5.8,blend=0.5)   # 1..~15.5 s steady typing
seq.add('typing_laptop',start=2.7,end=4.3,blend=0.5)
seq.add('typing_laptop',start=2.7,end=5.0,blend=0.5)
seq.add('wave_hello',start=0.2,end=1.6,speed=0.8,blend=0.45)               # right hand up: thumbs-up ~17.2 s
seq.add('idle_still',start=1.0,end=3.0,blend=0.5)
res=mapply(a['arm'],seq,start_frame=1,at=(0,0),heading=0)
hz=[];hy=[]
for f in range(1,res.frames[1],10):
    for sd in ('Left','Right'):
        pb,M,w,k=hand_frame(a,sd,f); hz.append(min(w[2],k[2])); hy.append(k[1])
top=min(hz)-0.035; HY=float(np.mean(hy))
floor=ground_plane('floor',30,pbr_mat('lam',PH+'laminate_floor_02',scale=0.6))
dr,do=polyhaven('metal_office_desk',(0,HY-0.2,0),180)
b=bounds(do); dr.scale=(1,1,top/b[1][2]); bpy.context.view_layer.update(); b=bounds(do)
mon,ms=monitor('Monitor',GEN+'monitor_wanted.png'); mon.location=(0.0,b[0][1]+0.38,b[1][2]); mon.rotation_euler=(0,0,math.pi)
kb=keyboard(); kb.location=(0,HY-0.02,b[1][2]+0.009)
mo=mouse(); mo.location=(-0.32,HY-0.02,b[1][2])
cb,co=polyhaven('clipboard',(0.55,b[0][1]+0.35,b[1][2]),-20)
# monitor: WANTED page -> the new selfie message arrives at the ping (16.62 s)
mm=ms.data.materials[0]; nt=mm.node_tree; bsdf=nt.nodes['Principled BSDF']
t1=[n for n in nt.nodes if n.type=='TEX_IMAGE'][0]
t2=nt.nodes.new('ShaderNodeTexImage'); t2.image=bpy.data.images.load(GEN+'monitor_selfie.png'); t2.extension='CLIP'
mx=nt.nodes.new('ShaderNodeMix'); mx.data_type='RGBA'
nt.links.new(t1.outputs['Color'],mx.inputs[6]); nt.links.new(t2.outputs['Color'],mx.inputs[7])
nt.links.new(mx.outputs[2],bsdf.inputs['Base Color']); nt.links.new(mx.outputs[2],bsdf.inputs['Emission Color'])
for f,v in ((1,0),(fr(16.6),0),(fr(16.62),1)):
    mx.inputs['Factor'].default_value=v; mx.inputs['Factor'].keyframe_insert('default_value',frame=f)
for fc in nt.animation_data.action.fcurves:
    for kp in fc.keyframe_points: kp.interpolation='CONSTANT'
# thumbs-up (finger pose on top of the mocap hand raise)
grip(a,res,'Right',(fr(16.85),fr(18.3)),kind='thumbs_up',ease=5)
polyhaven('potted_plant_01',(-1.4,0.9,0),0)
polyhaven('metal_office_desk',(2.6,1.8,0),180)
m2,_=monitor('Monitor2',GEN+'monitor_wanted.png'); m2.location=(2.6,1.9,0.79); m2.rotation_euler=(0,0,math.pi)
polyhaven('metal_office_desk',(-2.8,-2.6,0),0)
area_light('rim',(-1.2,1.8,2.3),(0,0,1.3),250,1.5,(1,0.95,0.85))
area_light('key',(1.2,-2.0,2.4),(0,0,1.2),200,2.0,(1,0.98,0.95))
bpy.context.view_layer.update()
# mugshot centre on the screen (u .456, v-from-top .556 in the desktop image)
u,v=(595+280)/1920,(250+350)/1080
mug=ms.matrix_world@Vector(((u-0.5)*0.527,(0.5-v)*0.297,0))
print('mug',mug)
print('marks',res.info.get('marks'))
bpy.context.scene['mug']=list(mug)
bpy.context.scene['desk_top']=b[1][2]
bpy.context.scene.frame_start=1; bpy.context.scene.frame_end=fr(18.3)
bpy.ops.wm.save_as_mainfile(filepath=SS+'blend/station.blend')
