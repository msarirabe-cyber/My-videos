import sys; sys.path.insert(0,'/home/user/My-videos/iq30_video/scripts68')
import bpy, math
from common import *
import cast as C
from PIL import Image, ImageDraw, ImageFont
half=int(sys.argv[-1]); S=int(sys.argv[-2])
reset()
ents=C.CAST[half*6:(half+1)*6]
for i,e in enumerate(ents):
    C.make(e,loc=(i*0.9-2.25,0,0),rot_z=math.radians(-12))
bpy.ops.mesh.primitive_plane_add(size=30); bpy.context.object.data.materials.append(mat('Ground',(0.35,0.35,0.36),rough=0.9))
daylight(1.0,sky_str=0.5)
area('rim',(0,3,3),(0,0,1),energy=300,size=4)
camera((0,-7.2,1.25),(0,0,0.92),lens=40)
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
sc=bpy.context.scene; sc.render.resolution_x=1280; sc.render.resolution_y=540
bpy.context.view_layer.update()
XS=[int(world_to_camera_view(sc,sc.camera,Vector((i*0.9-2.25,0,0))).x*1280) for i in range(len(ents))]
p=OUT+'/cast68_%d.png'%half
render(p,res=(1280,540),samples=S)
for f in (p,p.replace('.png','_ps1.png')):
    im=Image.open(f); d=ImageDraw.Draw(im)
    try: fnt=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',16)
    except: fnt=ImageFont.load_default()
    for i,e in enumerate(ents):
        x=XS[i]
        w=d.textlength(e[4],font=fnt); d.text((x-w/2,512),e[4],fill=(255,255,255),font=fnt)
    im.save(f)
