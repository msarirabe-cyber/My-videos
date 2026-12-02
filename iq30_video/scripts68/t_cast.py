import sys; sys.path.insert(0,'/home/user/My-videos/iq30_video/scripts68')
import bpy, math
from common import *
reset()
for i,k in enumerate(['man','m02','hs']):
    load_char(k,k,loc=(i*0.8-0.8,0,0),height=1.78)
daylight(1.0,sky_str=0.4)
camera((0,-5,1.2),(0,0,0.95),lens=35)
render(OUT+'/t_cast.png',samples=8,ps1=False)
camera((-0.8,-1.0,1.65),(-0.8,0,1.62),lens=50)
render(OUT+'/t_head.png',samples=8,ps1=False)
