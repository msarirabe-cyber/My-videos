import sys; sys.argv=['x']
sys.path.insert(0,"/home/user/My-videos/shower_short/scripts")
import film, sets, bpy, numpy as np, rutil
bpy.ops.wm.read_factory_settings(use_empty=True); rutil.setup((340,604),8)
liv=sets.load_living_room(); bpy.context.view_layer.update()
for o in sets.meshes(liv):
    mn,mx=sets.bounds([o])
    if mx[2]-mn[2]>0.02 and (mx[0]-mn[0])*(mx[1]-mn[1])<6: print("OBJ",o.name[:26].ljust(26),np.round(mn,2),np.round(mx,2))
for x,y in ((1.6,0.3),(1.6,-2.15),(1.0,-2.15),(2.2,-2.15),(-0.4,0),(1.2,0.5),(2.0,0.1)):
    print("SURF",x,y,round(film.surface_z(x,y),3))
mn,mx=sets.bounds(sets.meshes(liv)); print("ALL",np.round(mn,2),np.round(mx,2))
