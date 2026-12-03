import sys; sys.path.insert(0,'/home/user/My-videos/iq30_video/scripts68')
import bpy, math
from mathutils import Vector, Matrix
from common import *
import toeprops as T, hand as H
reset()
ha,hm=H.load_hand('Hand',0.19); H.pinch(ha)
bpy.context.view_layer.update()
ti,tt=H.tip(ha,'index'),H.tip(ha,'thumb')
mid=(ti+tt)/2; d=(ti-tt).normalized()
W=0.022
cl=T.clipping(width=W,band=0.0036,thick=0.0007)
hb=ha.matrix_world@ha.pose.bones['hand.L'].head
f=(mid-hb); f=(f-d*f.dot(d)).normalized()     # finger direction, perpendicular to the pinch line
y=d.cross(f)
M=Matrix((f,y,d)).transposed().to_4x4()
# grip the clipping near one end: that end sits between the pads, the crescent sticks out past the fingertips
cl.matrix_world=Matrix.Translation(mid)@M@Matrix.Translation((W*0.42,-0.003,-0.00035))

daylight(1.0, sky_str=0.35)
# backdrop: soft blurred street-ish colour card
bpy.ops.mesh.primitive_plane_add(size=3,location=(0,0.6,0),rotation=(math.radians(90),0,0)); bg=bpy.context.object
bg.data.materials.append(mat('BG',(0.35,0.42,0.5),rough=1))
a,b,c=map(float,sys.argv[-3:])
cam_dir=(d*a+f*b+y*c).normalized()
tgt=mid+f*0.008
camera(tgt+cam_dir*0.135,tgt+f*0.004,lens=50)
area('key',mid+Vector((0.2,-0.25,0.25)),mid,energy=3,size=0.4)
render(OUT+'/s6_clipping_fingers.png',samples=int(sys.argv[-4]))
