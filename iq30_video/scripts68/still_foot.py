import sys; sys.path.insert(0,'/home/user/My-videos/iq30_video/scripts68')
import bpy, math
from common import *
import toeprops as T
reset()
foot=T.make_foot()
nails=[T.make_nail(foot,i) for i in range(5)]
bpy.ops.mesh.primitive_plane_add(size=2); fl=bpy.context.object; fl.data.materials.append(mat('Floor',(0.32,0.22,0.15),rough=0.6))
daylight(1.0, sky_str=0.35)
area('key',(0.25,0.45,0.35),(0.02,0.2,0.03),energy=3,size=0.5)
camera((0.10,0.33,0.085),(0.018,0.215,0.018),lens=50)
render(OUT+'/s6_toenail_foot.png',samples=48)
