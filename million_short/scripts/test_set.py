import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *; import set_build as SB
reset(); t=time.time()
S = SB.build_all(); print("build", time.time()-t)
out = sys.argv[-1]
setup_render(540, 960, 16)
cam = add_camera((6,-30,6),(0,0,5),24)
for nm,loc,tg,lens in [("ext",(8,-32,4),(0,0,5.5),22),("int",(-3,4,1.7),(1,14,1.4),20),("aerial",(60,-200,120),(0,0,0),30)]:
    cam.location=loc; look_at(cam,tg); cam.data.lens=lens
    t=time.time(); render(out+"_"+nm+".png"); print(nm, time.time()-t)
