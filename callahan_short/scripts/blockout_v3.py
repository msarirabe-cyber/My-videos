import bpy, math, os, sys
from mathutils import Vector
FPS=24; END_T=29.6
OUT=sys.argv[sys.argv.index('--')+1]
ENGINE=sys.argv[sys.argv.index('--')+2]
import json
CUTS=json.load(open('/home/user/audio/tight.json'))['cuts']
def o2n(t):
    sh=0
    for a,b in CUTS:
        if t>=b: sh+=b-a
        elif t>a: sh+=t-a
    return t-sh
F=lambda t: int(round(o2n(t)*FPS))+1
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene; sc.render.fps=FPS; sc.frame_start=1; sc.frame_end=F(END_T)
sc.render.resolution_x=180; sc.render.resolution_y=320; sc.render.resolution_percentage=100
sc.render.image_settings.file_format='JPEG'; sc.render.filepath=OUT+'/f_'
def mat(name,col,emit=0):
    m=bpy.data.materials.new(name); m.use_nodes=True
    b=m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=0.6
    if emit: b.inputs['Emission Color'].default_value=(*col,1); b.inputs['Emission Strength'].default_value=emit
    m.diffuse_color=(*col,1); return m
def box(name,size,loc,col,parent=None,emit=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name
    o.scale=size; o.data.materials.append(mat(name,col,emit))
    if parent: o.parent=parent
    return o
def key(o,attr,pairs):
    for t,v in pairs:
        setattr(o,attr,v); o.keyframe_insert(attr,frame=F(t))
# world / sun
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
bg=w.node_tree.nodes['Background']; bg.inputs['Strength'].default_value=1.0
def skykey(t,col):
    bg.inputs['Color'].default_value=(*col,1); bg.inputs['Color'].keyframe_insert('default_value',frame=F(t))
day=(0.35,0.6,0.95); night=(0.02,0.03,0.08)
for t,c in [(0,day),(19.8,day),(20.3,night),(20.8,day),(21.3,night),(21.8,day)]: skykey(t,c)
bpy.ops.object.light_add(type='SUN',rotation=(math.radians(40),0,math.radians(30))); sun=bpy.context.object; sun.data.energy=4
# ocean (blocks: one big flat slab)
sea=box('sea',(400,400,0.02),(0,0,0),(0.02,0.18,0.35)); sea.visible_shadow=False
under=box('under',(400,400,0.02),(0,0,-6),(0.01,0.06,0.12))
sunball=box('sun_block',(3,3,3),(60,80,20),(1,0.85,0.3),emit=6)
key(sunball,'location',[(19.6,Vector((-80,60,5))),(20.3,Vector((0,60,50))),(20.8,Vector((80,60,5))),(21.1,Vector((-80,60,5))),(21.6,Vector((0,60,50))),(22.2,Vector((80,60,5)))])
# sailboat: hull + mast + sail, tilts and sinks
boat=bpy.data.objects.new('boat',None); sc.collection.objects.link(boat)
box('hull',(6,2,1),(0,0,0.3),(0.95,0.95,0.95),boat); box('deck',(5.6,1.8,0.1),(0,0,0.85),(0.6,0.45,0.3),boat)
box('mast',(0.12,0.12,7),(0.5,0,4.3),(0.8,0.8,0.8),boat); box('sail',(2.6,0.05,5.5),(-0.9,0,3.9),(1,1,0.92),boat)
key(boat,'rotation_euler',[(0,Vector((0,math.radians(8),0))),(1.5,Vector((0,math.radians(22),math.radians(4)))),(6,Vector((0,math.radians(35),math.radians(8))))])
key(boat,'location',[(0,Vector((0,0,-0.2))),(2,Vector((0,0,-0.9))),(6,Vector((0,0,-4))),(7,Vector((0,0,-9)))])
# raft
raft=box('raft',(1.8,1.8,0.35),(4,0,0.18),(1,0.45,0.05))
key(raft,'scale',[(15.4,Vector((1.8,1.8,0.35))),(17.4,Vector((1.8,1.8,0.2))),(19.4,Vector((1.8,1.8,0.3)))])
key(raft,'location',[(15.4,Vector((4,0,0.18))),(17.4,Vector((4,0,0.1))),(19.4,Vector((4,0,0.15)))])
tear=box('tear',(0.15,0.05,0.15),(4.6,-0.92,0.22),(0.9,0.05,0.05),emit=1)
key(tear,'scale',[(14.8,Vector((0.001,0.001,0.001))),(15.0,Vector((0.15,0.05,0.15)))])
# man: body + head, jumps boat -> raft, then sits
man=bpy.data.objects.new('man',None); sc.collection.objects.link(man)
body=box('body',(0.45,0.28,1.35),(0,0,0.68),(0.85,0.3,0.1),man); head=box('head',(0.24,0.26,0.28),(0,0,1.55),(0.9,0.68,0.55),man)
key(man,'location',[(0,Vector((1.4,0,0.75))),(1.4,Vector((1.6,0,0.6))),(2.2,Vector((2.8,0,2.3))),(3.0,Vector((3.6,0,0.6))),(3.4,Vector((4.0,0,0.35)))])
key(man,'scale',[(3.6,Vector((1,1,1))),(4.2,Vector((1,1,0.65))),(10.2,Vector((1,1,0.65))),(10.8,Vector((1,1,0.78))),(19.6,Vector((1,1,0.78))),(20.4,Vector((1,1,0.65)))])
key(man,'location',[(10.2,Vector((4.0,0,0.35))),(10.8,Vector((4.3,-0.45,0.35))),(19.6,Vector((4.3,-0.45,0.35))),(20.4,Vector((4.0,0,0.35)))])
# props
tins=[box('tin%d'%i,(0.1,0.1,0.14),(3.6+0.15*i,0.45,0.42),(0.6,0.6,0.62)) for i in range(2)]
bag=box('foodbag',(0.22,0.16,0.12),(3.55,0.25,0.41),(0.5,0.35,0.2))
tin_hand=box('tin_hand',(0.1,0.1,0.14),(4.15,0.25,0.85),(0.6,0.6,0.62))
key(tin_hand,'scale',[(5.6,Vector((0.001,)*3)),(5.8,Vector((0.1,0.1,0.14))),(7.4,Vector((0.1,0.1,0.14))),(7.6,Vector((0.001,)*3))])
still=box('solar_still',(0.45,0.45,0.5),(5.4,-0.9,0.25),(0.85,0.95,1.0))
drops=[box('drop%d'%i,(0.03,0.03,0.05),(5.4+0.12*(i-1),-1.12,0.4),(0.4,0.8,1),emit=2) for i in range(3)]
for i,d in enumerate(drops): key(d,'location',[(9.4+0.2*i,Vector((5.25+0.12*i,-1.13,0.45))),(10.9+0.2*i,Vector((5.25+0.12*i,-1.13,0.08)))])
gun=box('speargun',(0.05,0.05,1.0),(4.45,-0.95,0.55),(0.1,0.1,0.1)); gun.rotation_euler=(math.radians(-50),0,0)
key(gun,'scale',[(10.4,Vector((0.001,)*3)),(10.6,Vector((0.05,0.05,1.0))),(15.6,Vector((0.05,0.05,1.0))),(15.8,Vector((0.001,)*3))])
spear=box('spear',(0.03,0.03,0.8),(4.5,-1.3,0.35),(0.2,0.2,0.2)); spear.rotation_euler=(math.radians(-50),0,0)
key(spear,'location',[(13.3,Vector((4.5,-1.3,0.35))),(13.8,Vector((4.6,-1.75,0.05))),(14.9,Vector((4.6,-1.7,0.06))),(15.3,Vector((4.6,-1.25,0.2)))])
hit=box('hitfish',(0.7,0.14,0.2),(4.6,-1.85,0.0),(0.2,0.75,0.35))
key(hit,'scale',[(12.9,Vector((0.001,)*3)),(13.0,Vector((0.7,0.14,0.2)))])
for k in range(0,12):
    t=13.8+k*0.13; hit.rotation_euler=(0.3*((-1)**k),0,0.6*((-1)**k)); hit.location=(4.6,-1.85+0.12*(k/11),0.0+0.08*((-1)**k)); hit.keyframe_insert('rotation_euler',frame=F(t)); hit.keyframe_insert('location',frame=F(t))
key(spear,'scale',[(13.1,Vector((0.001,)*3)),(13.3,Vector((0.02,0.02,0.7)))])
fish=[]
for i in range(5):
    f=box('fish%d'%i,(0.7,0.14,0.2),(0,0,0),(0.2,0.75,0.35)); fish.append(f)
    for k in range(0,31):
        t=10.0+k*0.25; a=t*0.9+i*1.25
        f.location=(4+2.2*math.cos(a),2.2*math.sin(a),-0.04-0.02*i); f.rotation_euler=(0,0,a+math.pi/2)
        f.keyframe_insert('location',frame=F(t)); f.keyframe_insert('rotation_euler',frame=F(t))
fork=box('fork',(0.02,0.18,0.02),(4.55,-0.75,0.4),(0.85,0.85,0.9),emit=0.5)
key(fork,'scale',[(17.2,Vector((0.001,)*3)),(17.5,Vector((0.02,0.18,0.02)))])
# fishing boat with 2 fishermen, one pointing
fb=bpy.data.objects.new('fishboat',None); sc.collection.objects.link(fb)
box('fb_hull',(5,1.8,0.9),(0,0,0.3),(0.1,0.35,0.7),fb); box('fb_cabin',(1.4,1.4,1.2),(-1,0,1.3),(0.95,0.95,0.95),fb)
box('fisher1',(0.4,0.3,1.4),(1.2,0.3,1.45),(0.95,0.8,0.2),fb); box('fisher2',(0.4,0.3,1.4),(0.6,-0.4,1.45),(0.3,0.6,0.3),fb)
arm=box('point_arm',(0.08,0.08,0.7),(1.3,0.35,2.25),(0.95,0.8,0.2),fb); arm.rotation_euler=(math.radians(-50),0,0)
key(fb,'location',[(22.8,Vector((-30,18,0))),(26.6,Vector((-10,9,0))),(29.6,Vector((0.8,2.8,0)))])
key(fb,'rotation_euler',[(22.8,Vector((0,0,math.radians(-25)))),(29.6,Vector((0,0,math.radians(-28))))])
# birds circling over the raft
for i in range(6):
    b=box('bird%d'%i,(0.5,0.12,0.05),(0,0,0),(1,1,1))
    for k in range(0,29):
        t=22.0+k*0.27; a=t*1.1+i*1.05
        b.location=(4+3.2*math.cos(a),3.2*math.sin(a),8+0.4*math.sin(a*2)); b.rotation_euler=(0,0,a+math.pi/2)
        b.keyframe_insert('location',frame=F(t)); b.keyframe_insert('rotation_euler',frame=F(t))
# camera + target
cam_d=bpy.data.cameras.new('cam'); cam=bpy.data.objects.new('cam',cam_d); sc.collection.objects.link(cam); sc.camera=cam
tgt=bpy.data.objects.new('tgt',None); sc.collection.objects.link(tgt)
c=cam.constraints.new('TRACK_TO'); c.target=tgt; c.track_axis='TRACK_NEGATIVE_Z'; c.up_axis='UP_Y'
cam_d.clip_start=0.05; cam_d.clip_end=1000
def fbpos(t):
    import numpy as np
    pts=[(22.8,(-30,18)),(26.6,(-10,9)),(29.6,(0.8,2.8))]
    for (t0,p0),(t1,p1) in zip(pts,pts[1:]):
        if t0<=t<=t1:
            u=(t-t0)/(t1-t0); return (p0[0]+(p1[0]-p0[0])*u, p0[1]+(p1[1]-p0[1])*u)
    return pts[-1][1]
def FBC(t,dx,dy,z): x,y=fbpos(t); return (x+dx,y+dy,z)
def FBT(t,z): x,y=fbpos(t); return (x,y,z)
K=[ # t (old time), cam, target, lens  -- arrive/creep pairs, fast glides ~0.4 s
(0.0,(2.7,-1.5,1.75),(1.4,0,2.0),22),(0.55,(2.45,-1.2,1.85),(1.4,0,2.0),22),
(1.0,(4.0,-8,3.2),(0.8,0,1.2),26),(1.5,(4.8,-8.6,3.6),(1.1,0,1.3),26),
(1.9,(2.4,-5.0,2.6),(2.35,0,2.4),26),(2.6,(3.4,-4.6,2.4),(3.2,0,2.0),26),
(3.0,(4.8,-2.6,3.0),(4,0,0.5),26),(4.0,(4.55,-2.0,2.4),(4,0,0.6),28),
(4.4,(5.4,1.0,0.9),(4.05,0,1.1),30),(5.4,(5.05,1.5,0.85),(4.05,0,1.15),32),
(5.8,(4.7,1.0,1.15),(4.15,0.25,0.85),30),(6.6,(4.55,0.85,1.1),(4.15,0.25,0.85),32),
(7.0,(5.9,2.2,2.0),(3.9,0.2,0.4),28),(7.6,(6.2,1.6,2.1),(3.9,0.1,0.4),28),
(8.1,(6.2,-1.6,0.95),(5.4,-0.9,0.3),30),(9.3,(5.9,-2.0,0.8),(5.4,-0.95,0.3),30),
(9.7,(5.55,-1.75,0.5),(5.35,-1.0,0.3),38),(10.8,(5.48,-1.6,0.45),(5.35,-1.0,0.28),40),
(11.3,(3.2,0.5,2.6),(4.6,-1.6,0.0),26),(12.6,(3.55,0.15,2.3),(4.6,-1.6,0.0),28),
(13.1,(6.5,-1.7,0.4),(4.6,-1.5,0.2),26),(14.6,(6.25,-2.25,0.45),(4.6,-1.4,0.2),26),
(15.1,(5.7,-2.0,0.45),(4.6,-1.0,0.22),30),(16.8,(5.0,-1.6,0.42),(4.6,-0.95,0.22),36),
(17.3,(5.3,-0.6,1.6),(4.6,-0.9,0.3),32),(18.0,(5.2,0.3,2.1),(4.55,-0.75,0.4),30),(19.4,(5.0,0.5,1.95),(4.55,-0.75,0.42),32),
(20.2,(8,-12,13),(4,0,0),26),(21.6,(1,-19,27),(4,0,0),30),
(22.4,(4.9,-1.4,1.25),(4.0,0,0.95),42),(23.4,(4.7,-1.2,1.2),(4.0,0,0.95),45),
(23.9,(3.2,-4.0,2.2),FBT(23.9,1.5),30),(24.5,(2.6,-4.4,2.3),FBT(24.5,1.6),30),
(24.95,FBC(24.95,5,-6,2.6),FBT(24.95,2.0),30),
(25.5,(1.0,-7.0,4.5),(4,0,8),24),(26.6,(7.5,-4.5,5.0),(4,0,8),24),
(27.1,(8,3,5),(2.8,1.5,0.5),26),(28.2,(6.6,1.2,7.5),(3.2,1.3,0.4),27),(29.6,(4.6,-1.6,11),(3.4,1.2,0.3),28)]
for t,cl,tl,lens in K:
    cam.location=cl; cam.keyframe_insert('location',frame=F(t))
    tgt.location=tl; tgt.keyframe_insert('location',frame=F(t))
    cam_d.lens=lens; cam_d.keyframe_insert('lens',frame=F(t))
# slow roll on the ending
cam.rotation_mode='XYZ'
if ENGINE=='WB':
    sc.render.engine='BLENDER_WORKBENCH'; sh=sc.display.shading; sh.light='STUDIO'; sh.color_type='MATERIAL'
else:
    sc.render.engine='CYCLES'; sc.cycles.samples=1; sc.cycles.use_denoising=True; sc.cycles.max_bounces=2; sc.cycles.device='CPU'
sc.render.use_motion_blur=False
fs=os.environ.get('FRAMES')
if fs:
    a,b=map(int,fs.split('-')); sc.frame_start=a; sc.frame_end=b
bpy.ops.render.render(animation=True)
os._exit(0)
