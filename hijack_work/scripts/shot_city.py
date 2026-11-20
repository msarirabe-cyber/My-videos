"""L: aerial pull-back over the night city, then a slow push toward one dark window with the masked figure"""
import bpy,sys,math
sys.path.insert(0,'/home/user/My-videos/hijack_work/scripts')
from sets import *
a_=sys.argv[sys.argv.index('--')+1:]
LIST=None
if a_[0]=='list':
    LIST=[int(x) for x in a_[1].split(',')]; a_=[str(min(LIST)),str(max(LIST))]+a_[2:]
f0,f1,pct,spp=int(a_[0]),int(a_[1]),int(a_[2]),int(a_[3])
out=a_[4] if len(a_)>4 else ROOT+'/work/render/L/'
F=lambda t:int(round(t*30))+1
cam=new_scene(res=(720,1280),samples=spp,pct=pct)
world_hdri(PH+'/qwantani_night_puresky.hdr',0.35,tint=(0.6,0.7,1.0))
sc=bpy.context.scene
city_far(seed=11,count=900,yr=(-450,450),clear=45)
neighborhood(seed=4,ymin=-200,ymax=-60,xr=160,avoid=())
box('ground',(0,0,-0.1),(1200,1200,0.1),mat('g',(0.02,0.02,0.025),0.9))
# the building with THE window: brick 3-flat, all windows lit except one dark one
brick=pbr('brick','brick_wall_02',0.5,tint=(0.6,0.5,0.45))
X,Y=0,-8
box('bldg',(X,Y+4,4.5),(10,8,9),brick)
winm=emit_mat('wl',(1.0,0.7,0.38),2.5)
for i,cx in enumerate((-3,0,3)):
    for fl,cz in enumerate((1.6,4.6,7.6)):
        if (i,fl)==(1,1): continue
        box('w',(X+cx,Y-0.12,cz),(1.1,0.04,1.4),winm)
# dark room behind the dark window (opening + interior) with the masked man standing still
roomm=mat('droom',(0.03,0.03,0.035),0.8)
box('hole_back',(X,Y+2.0,4.6),(2.0,0.1,2.6),roomm)
box('hole_floor',(X,Y+1.0,3.38),(2.0,2.0,0.06),roomm)
for sx in (-1,1): box('hole_side',(X+sx*1.0,Y+1.0,4.6),(0.1,2.0,2.6),roomm)
box('hole_ceil',(X,Y+1.0,5.85),(2.0,2.0,0.06),roomm)
# cut the opening: wall pieces around a 1.1 x 1.4 window instead of the solid box front
bpy.data.objects.remove(bpy.data.objects['bldg'])
wall_with_window('bfront',X-5,X+5,Y,0,9,(X,1.1,3.9,1.4),brick,thick=0.2)
box('bback',(X,Y+8,4.5),(10,0.2,9),brick); box('bl',(X-5,Y+4,4.5),(0.2,8,9),brick); box('br',(X+5,Y+4,4.5),(0.2,8,9),brick)
box('broof',(X,Y+4,9.05),(10.2,8.2,0.1),mat('r',(0.05,0.05,0.05),0.8))
for fl,cz in ((0,1.6),(2,7.6)):
    for cx in (-3,0,3): pass
r,a,ms,lenses=import_masked(at=(X,Y+0.75,3.41))
seq=mocap.Sequence(); seq.add('idle_still',start=6.0,end=8.0,speed=0.5)
res=mocap.apply(a,seq,start_frame=F(39.6),heading=0,floor_z=3.41)
moonlight=light('SPOT',(X+3,Y-6,6),1500,(0.55,0.65,1.0),0.2,name='moonspot',spot=math.radians(12)); aim_at(moonlight,(X,Y+0.75,5.0))
light('POINT',(X-2,Y-5,3.5),400,(1.0,0.7,0.4),0.2,name='streetlamp')
light('SUN',(0,0,50),0.15,(0.5,0.6,1.0),rot=(math.radians(50),0,math.radians(20)))
K=[(38.55,(X+3,Y-26,16),(X,Y,5),24,'lin'),
   (39.95,(X+40,Y-170,150),(X,Y+120,0),20,'out'),            # fast aerial pull-back over the city
   (40.15,(X+30,Y-140,120),(X,Y,8),22,'inout'),
   (40.75,(X+2.5,Y-14,6.5),(X,Y,4.9),30,'out'),
   (41.20,(X+1.4,Y-8.5,5.5),(X,Y+0.75,4.95),34,'inout'),               # dive back toward the one dark window
   (41.95,(X+0.5,Y-4.5,4.95),(X,Y+0.75,4.95),40,'lin')]       # slow push: he is standing there, watching
cam_path(cam,K,max(f0,F(38.55)),min(f1,F(41.95)))
optimize()

import os as _os
if _os.environ.get('DBGCAM'):
    _v=[float(x) for x in _os.environ['DBGCAM'].split(',')]
    if cam.animation_data: cam.animation_data_clear()
    if cam.data.animation_data: cam.data.animation_data_clear()
    cam.location=_v[:3]; aim_at(cam,_v[3:6]); cam.data.lens=_v[6]
for f in (LIST or range(max(f0,F(38.55)),min(f1,F(41.95))+1)):
    sc.frame_set(f); sc.render.filepath=out+f'{f:04d}.png'; bpy.ops.render.render(write_still=True)
