import sys; sys.argv=['x']
sys.path.insert(0,"/home/user/My-videos/shower_short/scripts")
import film2, bpy, numpy as np, sets
a,b=film2.TAKES['T9']; ctx=film2.take_T9(a,b); s=ctx['scene']; t=ctx['chars'][0][1]
c=bpy.data.objects['Handcuffs']
for f in (1215,1225):
    s.frame_set(f); mn,mx=sets.bounds([c]); print("DBG",f,"cuffs",np.round(mn,2),np.round(mx,2),"hide",c.hide_render,"LH",np.round(film2.bone_world(t,'LeftHand'),2),"RH",np.round(film2.bone_world(t,'RightHand'),2))
