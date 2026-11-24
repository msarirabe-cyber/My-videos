"""Checkpoint 1 stills"""
import bpy, sys, math
sys.path.insert(0,'/home/user/My-videos/selfie_short/build'); sys.path.insert(0,'/home/user/My-videos/mocap/examples'); sys.path.insert(0,'/home/user/My-videos/mocap')
import scene_utils as su, sets, chars, scene_home as H, scene_station as ST, props as P, anim, mocap
from mathutils import Vector
which = sys.argv[sys.argv.index('--')+1]
OUT='/home/user/My-videos/selfie_short/stills/'
import os; os.makedirs(OUT, exist_ok=True)
su.clear()
scn=bpy.context.scene; scn.render.engine='CYCLES'; scn.cycles.samples=64; scn.cycles.use_denoising=True
scn.view_settings.view_transform='AgX'; scn.view_settings.look='AgX - Medium High Contrast'
scn.render.resolution_x=1080; scn.render.resolution_y=1920
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); scn.collection.objects.link(cam); scn.camera=cam
def shot(loc,tgt,lens,name,frame=None, roll=0):
    if frame: scn.frame_set(frame)
    cam.location=loc; cam.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); cam.data.lens=lens
    cam.data.clip_start=0.02
    scn.render.filepath=OUT+name; bpy.ops.render.render(write_still=True)
def headp(ch):
    bpy.context.view_layer.update(); a=ch['arm']; return a.matrix_world@a.pose.bones['mixamorig:Head_1'].head
def rim(loc, tgt, e=150, col=(0.8,0.9,1.0)):
    L=bpy.data.lights.new('rim','AREA'); L.energy=e; L.size=0.8; L.color=col
    o=bpy.data.objects.new('rim',L); scn.collection.objects.link(o); o.location=loc
    o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()

if which in ('chars','chars2'):
    house=sets.street(); sets.sky()
    D=chars.load_char('donald',at=(9.0,-0.45,-0.06)); C=chars.load_char('cop',at=(9.0,0.45,-0.06)); chars.dress_cop(C)
    for ch,y in ((D,-0.45),(C,0.45)):
        sq=mocap.Sequence(); sq.add('idle_still',start=2,end=5)
        r=mocap.apply(ch['arm'],sq,start_frame=1,at=(9.0,y),heading=90, floor_z=-0.06)
        anim.smooth_motion(r)
        anim.head_look(r,[(1,(14,0,1.55))])
    scn.frame_set(40)
    rim((7.5,0,2.4),(9,0,1.2),300)
    shot((13.2,0,1.1),(9,0,0.92),35,'01_donald_and_cop.png',40)
    if which=='chars2': sys.exit(0)
    hd=headp(D); shot(hd+Vector((0.75,-0.05,0.06)),hd+Vector((0,0,0.06)),70,'02_donald_face.png',40)
    hc=headp(C); shot(hc+Vector((0.75,0.05,0.06)),hc+Vector((0,0,0.08)),70,'03_cop_face.png',40)
    # Donald's expressions
    for nm,v in [('smile',dict(smile=1)),('offended',dict(mouth_open=0.6,brows_up=1.0)),('sad',dict(sad=1.0)),('ugly',dict(mouth_open=0.85,squint=1,brows_frown=0.6,messy=1))]:
        for k in ['smile','mouth_open','squint','brows_up','brows_frown','sad','messy']: chars.face(D,**{k:0})
        chars.face(D,**v)
        scn.render.resolution_x=720; scn.render.resolution_y=720
        shot(hd+Vector((0.6,-0.05,0.05)),hd+Vector((0,0,0.07)),70,f'02b_face_{nm}.png',40)
elif which=='street':
    house=sets.street(); sets.sky()
    car,_=sets.police_car((16.6,-2.5,-0.16),0)
    shot((27,-11,2.2),(6,0,2.6),22,'04_house_street.png')
    shot((19.5,-6.0,1.2),(16.6,-2.5,0.7),28,'05_police_car.png')
elif which=='room':
    house=sets.street(); sets.sky(); H.room_lights()
    D=chars.load_char('donald')
    R=H.build(D, sets.B+'screens/police_page.png')
    anim.smooth_motion(R['res'])
    scn.frame_set(80)
    rim((-1.8,-3.0,2.2),(H.DX,-4.4,1.0),120,(1.0,0.85,0.7))
    shot((0.6,-2.0,1.65),(H.DX,-4.55,0.85),20,'06_room_desk.png',80)
    m=R['monitor']['root'].location
    shot((H.DX+0.55,-4.0,1.05),(H.DX-0.05,-4.75,0.95),30,'07_computer_props.png',80)
elif which=='station':
    house=sets.street(); sets.sky()
    Sd=ST.build()
    C=chars.load_char('cop',at=(ST.X0+2.0,ST.Y0+1.2,0.045)); chars.dress_cop(C)
    sq=mocap.Sequence(); sq.add('point',start=2.0,end=5.0)
    r=mocap.apply(C['arm'],sq,start_frame=1,at=(ST.X0+2.0,ST.Y0+1.2),heading=150, floor_z=ST.FLOOR)
    anim.smooth_motion(r)
    scn.frame_set(40)
    shot((ST.X0+3.9,ST.Y1-0.2,1.7),(ST.X0+2.3,ST.Y0+0.3,1.2),20,'08_station.png',40)
    b=Sd['donald_photo'].matrix_world.translation
    shot(b+Vector((0.15,0.9,0.0)),b,50,'09_mug_board.png',40)
elif which=='props':
    su.stage(res=(1080,1920),samples=64); scn.camera=cam
    scn.view_settings.view_transform='AgX'
    cuffs,_=P.handcuffs('cuffs',(0,0,0.05)); cuffs.rotation_euler=(0,0,0.4)
    cap=P.police_cap('cap'); cap.location=(0.35,0.1,0.0)
    badge=P.chest_badge('badge'); badge.location=(-0.25,0.05,0.04); badge.rotation_euler=(math.radians(-70),0,0)
    wc=P.webcam('webcam',(-0.25,-0.15,0)); 
    ms=P.mouse('mouse',(0.05,-0.25,0),0.4)
    shot((0.05,-1.1,0.75),(0.05,0.0,0.05),40,'10_props_cuffs_cap.png')
