import sys, math; sys.path.insert(0,"/home/user/My-videos/shower_short/scripts")
import bpy, rutil, sets
OUT="/home/user/My-videos/shower_short/stills/"
def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=rutil.setup((480,640),24); s.cycles.transparent_max_bounces=16; rutil.sun((55,0,40),3)
def light(loc,w):
    d=bpy.data.lights.new("pl",'POINT'); d.energy=w; d.shadow_soft_size=0.2
    o=bpy.data.objects.new("pl",d); bpy.context.scene.collection.objects.link(o); o.location=loc
def shot(name,loc,tgt,lens):
    c=bpy.context.scene.camera or rutil.cam(loc,tgt,lens)
    c.data.lens=lens; c.data.clip_start=0.05; rutil.look(c,loc,tgt); rutil.render(OUT+name+".png")
def rep(root):
    ms=sets.meshes(root); mn,mx=sets.bounds(ms); print("REPORT",root.name,mn.round(2),mx.round(2))
    for k in root.keys():
        v=root[k]
        if isinstance(v,str) and v in bpy.data.objects and bpy.data.objects[v].type=='MESH':
            a,b=sets.bounds([bpy.data.objects[v]]); print("   ",k,a.round(2),b.round(2))
w=sys.argv[-1]
fresh()
if w=='house':
    r=sets.load_house(); rep(r); rutil.ground(80,(0.25,0.35,0.2))
    print("door",r.get('door'),r.get('door_closed_rz'))
    shot("set_house_front",(17,-7,2.5),(0,0,3.6),28)
    bpy.data.objects[r['door']].rotation_euler.z=r['door_closed_rz']
    shot("set_house_back_side",(-13,-13,2.0),(-1,-1,3.4),28)
    shot("set_house_door_closed",(11,2.5,2.6),(4,0.5,2.6),35)
elif w=='living':
    r=sets.load_living_room(); rep(r)
    for p in ((0,0,2.6),(2.5,-1,2.6)): light(p,200)
    shot("set_living_room_a",(3.6,2.2,1.7),(-0.5,-2.2,0.8),14)
    shot("set_living_room_b",(-1.5,-1.5,1.7),(2.5,1.5,0.8),14)
elif w=='apt':
    r=sets.load_apartment(); rep(r)
    for x in (-2,0.5,3):
        for y in (-1.5,1): light((x,y,2.1),40)
    light((0.8,3.8,2.1),30)
    shot("set_apartment_living",(1.3,-2.2,1.7),(-2.7,1.1,1.0),16)
    shot("set_apartment_hall",(0.2,-1.5,1.6),(0.9,4.5,1.2),16)
elif w=='bath':
    r=sets.load_bathroom(); rep(r)
    bpy.context.scene.world.node_tree.nodes['Background'].inputs[1].default_value=0.3
    for y in (-0.8,0.9): light((0,y,2.0),25)
    shot("set_bathroom_shower",(0.1,-1.25,1.5),(-0.1,1.4,1.05),12)
    shot("set_bathroom_door_sink",(-0.8,0.3,1.5),(0.9,-0.8,1.0),12)
elif w=='car':
    r=sets.load_police_car(); rep(r); rutil.ground(60,(0.3,0.3,0.32))
    shot("set_police_car_front",(4.5,-5.5,1.8),(0,0,0.7),40)
    shot("set_police_car_rear",(-4.5,5.5,1.8),(0,0,0.7),40)
