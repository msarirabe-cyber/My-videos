import sys; sys.path.insert(0,'/home/user/My-videos/iq30_video/scripts68')
import bpy, math
from common import *
import richman as R
reset()
arm,mesh,sh=R.build(tile=sys.argv[-1])
daylight(1.0,sky_str=0.5)
area('key',(1.2,-1.8,2.4),(0,0,1.5),energy=150,size=2)
area('rim',(-1.0,1.5,2.2),(0,0,1.5),energy=120,size=1.5)
camera((0.3,-1.0,1.72),(0.0,0,1.67),lens=60)
print('SHADES', sh.matrix_world.translation)
render(OUT+'/s8_richman_face_%s.png'%sys.argv[-1],samples=int(sys.argv[-2]))
camera((0.9,-3.6,1.2),(0,0,0.92),lens=40)
render(OUT+'/s8_richman_full.png',samples=int(sys.argv[-2]))
