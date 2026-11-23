"""renders GEN/mugshot.png (ugly) and GEN/selfie.png (handsome)"""
import sys; sys.path.insert(0,'/home/user/My-videos/selfie_short/scripts')
from lib import *
from PIL import Image, ImageDraw, ImageFilter
# height-chart wall texture: lines only, no numbers
W,H=1024,2048; im=Image.new('RGB',(W,H),(196,204,210)); d=ImageDraw.Draw(im)
for i in range(0,H,16):
    big=(i//16)%6==0
    d.line([(0,i),(W if big else 220,i)],fill=(70,76,84) if big else (120,126,134),width=5 if big else 2)
im=im.filter(ImageFilter.GaussianBlur(0.6)); im.save(GEN+'height_chart.png')

def face_cam(ch, frame):
    bpy.context.scene.frame_set(frame)
    eyes=[o for o in ch['meshes'] if o.material_slots[0].name.startswith('Bodymat') and len(o.data.vertices)==804][0]
    E=mesh_points(eyes).mean(0)
    arm=ch['arm']; pb=[p for p in arm.pose.bones if p.name.startswith('mixamorig:Head_')][0]
    Hh=np.array(arm.matrix_world@pb.head)
    f=E-Hh; f[2]=0; f/=np.linalg.norm(f)
    return E, f

def shot(kind):
    reset(); render_setup(640,800,64)
    d=donald(at=(0,0,0))
    seq=mocap.Sequence(30); seq.add('idle_still',start=1.0,end=2.0)
    res=mocap.apply(d['arm'],seq,start_frame=1,at=(0,0),heading=0)
    E,f=face_cam(d,15)
    side=np.cross([0,0,1.0],f)
    cam=camera(lens=70)
    if kind=='mug':
        sky(0.15,sun=0)
        set_face(d,squint=0.7,mouth_open=1.0,frown=0.8)
        # messy bed-head hair: lumpy random displacement
        hm=d['hair']; tx=bpy.data.textures.new('lump','CLOUDS'); tx.noise_scale=0.018
        dm=hm.modifiers.new('mess','DISPLACE'); dm.texture=tx; dm.strength=6.0; dm.mid_level=0.45; dm.texture_coords='GLOBAL'
        bpy.ops.object.select_all(action='DESELECT')
        wall=ground_plane('chart',1,img_mat('chart',GEN+'height_chart.png',0.8))
        wall.scale=(1.6,3.2,1); wall.rotation_euler=(math.radians(90),0,math.atan2(f[1],f[0])+math.pi/2)
        wall.location=Vector(E-f*0.55); wall.location.z=1.0
        loc=E+f*1.25+np.array([0,0,-0.02])
        look(cam,loc,E+np.array([0,0,-0.07]),roll=0)
        cam.rotation_euler.rotate_axis('Z',math.radians(-4))   # crooked
        flash=area_light('flash',loc+np.array([0,0,0.12]),E,30,0.12,(1,1,0.97))
        area_light('top',E+np.array([0,0,0.9])+f*0.2,E,10,0.3,(0.9,1.0,0.92))
        out=GEN+'mugshot.png'
    else:
        sky(0.6,sun=0,hdri=PH+'kloofendal_48d_partly_cloudy_puresky_2k.hdr')
        lr=living_room()
        # stand Donald in the bright middle of the room: move the room around him
        g=group(lr,'room',(0.6,1.6,0)); 
        set_face(d,smile=1.4)
        loc=E+f*0.55+side*0.12+np.array([0,0,0.18])
        look(cam,loc,E+np.array([0,0,-0.04]),lens=28)
        cam.data.dof.use_dof=True; cam.data.dof.focus_distance=float(np.linalg.norm(loc-E)); cam.data.dof.aperture_fstop=2.0
        area_light('key',E+f*0.9+side*0.6+np.array([0,0,0.4]),E,18,0.8,(1,0.92,0.82))
        area_light('fill',E+f*0.9-side*0.7,E,6,1.0,(0.9,0.95,1))
        area_light('rim',E-f*0.6+np.array([0,0,0.5]),E,25,0.5,(1,0.95,0.85))
        out=GEN+'selfie.png'
    render_to(out)
shot('mug'); shot('selfie')
