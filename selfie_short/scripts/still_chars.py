import sys; sys.path.insert(0,'/home/user/My-videos/selfie_short/scripts')
from lib import *
reset(); render_setup(1200,900,24)
sky(0.8, sun=3.5)
g=ground_plane('floor',30,pbr_mat('conc',PH+'concrete_floor_02',scale=0.5))
d=donald(at=(-0.8,0,0)); a=officer_a(at=(0,0,0)); b=officer_b(at=(0.8,0,0))
# idle mocap pose
for ch,x in ((d,-0.8),(a,0),(b,0.8)):
    seq=mocap.Sequence(30); seq.add('idle',start=1.0,end=3.0)
    res=mocap.apply(ch['arm'],seq,start_frame=1,at=(x,0),heading=0)
bpy.context.scene.frame_set(20)
area_light('rim',(0,3,2.6),(0,0,1.2),600,3)
cam=camera(lens=45); look(cam,(0.4,-5.2,1.3),(0,0,0.95))
render_to(GEN+'../stills/s01_characters.png')
look(cam,(-0.8+0.1,-0.75,1.66),(-0.8,0,1.62),lens=60)
for n,kw in (('normal',{}),('ugly',dict(squint=1,mouth_open=1,frown=0.6)),('smile',dict(smile=1))):
    set_face(d,squint=0,mouth_open=0,smile=0,frown=0); set_face(d,**kw)
    render_to(f'/tmp/claude-0/look/face_{n}.png')
look(cam,(0.05,-0.8,1.62),(0,0,1.58),lens=60); render_to('/tmp/claude-0/look/face_a.png')
look(cam,(0.85,-0.8,1.62),(0.8,0,1.6),lens=60); render_to('/tmp/claude-0/look/face_b.png')
