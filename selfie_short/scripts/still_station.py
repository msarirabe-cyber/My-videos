import sys; sys.path.insert(0,'/home/user/My-videos/selfie_short/scripts')
from sets import *
reset(); render_setup(720,1280,32)
sky(1.0, sun=0, hdri=PH+'unfinished_office_2k.hdr', rot_deg=0)
a=officer_a()
seq=mocap.Sequence(30); seq.add('typing_laptop',start=1.5,end=7.0)
res=mocap.apply(a['arm'],seq,start_frame=1,at=(0,0),heading=0)
F=40; bpy.context.scene.frame_set(F)
hz=[]; hy=[]
for f in range(1,res.frames[1],10):
    for sd in ('Left','Right'):
        pb,M,w,k=hand_frame(a,sd,f); hz.append(min(w[2],k[2])); hy.append(k[1])
print('hand z min/mean',min(hz),np.mean(hz),'y',np.mean(hy))
top=min(hz)-0.035
floor=ground_plane('floor',30,pbr_mat('lam',PH+'laminate_floor_02',scale=0.6))
dr,do=polyhaven('metal_office_desk',(0,np.mean(hy)-0.2,0),180)
b=bounds(do); dr.scale=(1,1,top/b[1][2]); bpy.context.view_layer.update()
b=bounds(do); print('desk',b)
mon,ms=monitor('Monitor',GEN+'monitor_wanted.png'); mon.location=(0.0,b[0][1]+0.38,b[1][2]); mon.rotation_euler=(0,0,math.pi)
kb=keyboard(); kb.location=(0,np.mean(hy)-0.02,b[1][2]+0.009)
ms_=mouse(); ms_.location=(0.32,np.mean(hy)-0.02,b[1][2])
cb,co=polyhaven('clipboard',(-0.55,b[0][1]+0.35,b[1][2]),20)
pl,po=polyhaven('potted_plant_01',(1.4,0.9,0),0)
d2,_=polyhaven('metal_office_desk',(2.6,1.8,0),180); 
m2,_=monitor('Monitor2',GEN+'monitor_wanted.png'); m2.location=(2.6,1.8+0.1,0.79); m2.rotation_euler=(0,0,math.pi)
rep=mocap.check(a['arm'],res,obstacles=[o for o in do if o.type=='MESH']+[kb],every=20)
bpy.context.scene.frame_set(F)
area_light('rim',(-1.2,1.8,2.3),(0,0,1.3),250,1.5,(1,0.95,0.85))
area_light('key',(1.2,-2.0,2.4),(0,0,1.2),200,2.0,(1,0.98,0.95))
cam=camera(lens=28); look(cam,(-1.6,-2.4,1.7),(0.0,-0.2,1.1))
render_to(SS+'stills/s04_station_office.png')
look(cam,(0.32,0.55,1.72),(0.0,-0.62,1.25),lens=32)
render_to(SS+'stills/s05_station_monitor_ots.png')
