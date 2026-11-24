from lib import *
OUT = sys.argv[-1]
scn, cam = setup((800, 800))
sun(3.0)
before=set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath=A+"buildings/building_interior_effect/source/maya2sketchfab.fbx")
new=[o for o in bpy.data.objects if o not in before]
e=bpy.data.objects.new('bld',None); scn.collection.objects.link(e)
for o in new:
    if o.parent is None: o.parent=e
e.scale=(40,40,40); bpy.context.view_layer.update()
mn,mx=bounds(new); print('bounds',mn.round(2),mx.round(2))
for o in new:
    if o.type=='MESH':
        a,b=bounds([o]); print(o.name, o.data.materials[0].name, a.round(2), b.round(2))
c=(mn+mx)/2
look(cam,(c[0],c[1],1.7),(c[0]+3,c[1]-5,1.5),lens=18); render(OUT+'/in1.png')
look(cam,(c[0],c[1],1.7),(c[0]-3,c[1]+5,1.5),lens=18); render(OUT+'/in2.png')
look(cam,(c[0]+2,mn[1]-6,2),(c[0],c[1],2.5),lens=24); render(OUT+'/out1.png')
