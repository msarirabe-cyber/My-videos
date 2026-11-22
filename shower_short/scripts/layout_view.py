import bpy, sys, math, numpy as np
sys.path.insert(0,"/home/user/My-videos/shower_short/scripts")
import rutil, sets
SCR="/tmp/claude-0/-home-user-My-videos/1d02a1a8-13ce-5945-9ce4-caefcf29b7e9/scratchpad/"
bpy.ops.wm.read_factory_settings(use_empty=True)
rutil.setup((640,640),12)
b=sets.load_bathroom(); a=sets.load_apartment(); a.location=(1.2,-3.73,0)
bpy.context.view_layer.update()
print("BATH keys",[k for k in b.keys()]); print("APT keys",[k for k in a.keys()])
def info(root,tag,box):
    for o in sets.meshes(root):
        mn,mx=sets.bounds([o])
        if mx[0]>box[0] and mn[0]<box[1] and mx[1]>box[2] and mn[1]<box[3]:
            print(tag,o.name[:28].ljust(28),np.round(mn,2),np.round(mx,2),[m.name for m in o.data.materials][:2])
info(a,"APT",(0.6,3.2,-2.2,1.8))
info(b,"BATH",(-1.3,1.4,-1.8,1.8))
