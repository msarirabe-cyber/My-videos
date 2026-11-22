import sys; sys.argv=['x']
sys.path.insert(0,"/home/user/My-videos/shower_short/scripts")
import film2, bpy, numpy as np
a,b=film2.TAKES['T7']; ctx=film2.take_T7(a,b); s=ctx['scene']; h=ctx['chars'][1][1]; cam=ctx['cam']
for f in range(980,1030,5):
    s.frame_set(f); print("DBG",f,"head",np.round(film2.bone_world(h,'Head'),2),"hips",np.round(film2.bone_world(h,'Hips'),2),"cam",np.round(np.array(cam.matrix_world.translation),2))
