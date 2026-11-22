import sys; sys.path.insert(0,"/home/user/My-videos/shower_short/scripts")
from set_view import *
fresh()
new,mats=sets._import(sets.ASSETS+"/vehicles/police_car_modern/Police_car.usdz","police_car")
for o in new:
    print(o.type,o.name,'<-',o.parent.name if o.parent else None)
root=sets._root(new,"car",0.01)
mn,mx=sets.bounds(new); print("BOUNDS",mn.round(2),mx.round(2))
for m in mats:
    b=sets._bsdf(m); print(m.name,m.blend_method,[(k,b.inputs[k].is_linked, (round(b.inputs[k].default_value,2) if not hasattr(b.inputs[k].default_value,'__len__') else tuple(round(x,2) for x in b.inputs[k].default_value))) for k in ('Base Color','Alpha','Metallic','Roughness','Emission Strength')])
bpy.context.scene.render.resolution_x=640;bpy.context.scene.render.resolution_y=480
rutil.ground(40)
shot("car_0",(6,-6,2.2),(0,0,0.7),40)
shot("car_1",(-6,6,2.2),(0,0,0.7),40)
shot("car_2",(7,0,1.2),(0,0,0.7),40)
shot("car_3",(0,-8,1.4),(0,0,0.7),40)
shot("car_4",(0,8,1.4),(0,0,0.7),40)
shot("car_5",(0,0.3,9),(0,0,0.7),40)
