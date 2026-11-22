import sys; sys.argv=['x']
sys.path.insert(0,"/home/user/My-videos/shower_short/scripts")
import film2, bpy, numpy as np
a,b=film2.TAKES['T6']; ctx=film2.take_T6(a,b); s=ctx['scene']; tim=ctx['chars'][0][1]
k=bpy.data.objects['LockKnob']
for f in (700,712,720,728,734,740,746):
    s.frame_set(f); print("DBG",f,"hand",np.round(film2.bone_world(tim,'RightHand'),2),"knob",np.round(np.array(k.matrix_world.translation),2),"hips",np.round(film2.bone_world(tim,'Hips'),2))
